from datetime import datetime
from werkzeug.security import generate_password_hash, check_password_hash
from flask_login import UserMixin
from app import db

class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(64), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(128))
    role = db.Column(db.String(20), default='user')
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    last_login = db.Column(db.DateTime)
    
    uploads = db.relationship('DataUpload', backref='uploader', lazy='dynamic')
    processes = db.relationship('ProcessTask', backref='operator', lazy='dynamic')
    inferences = db.relationship('InferenceTask', backref='operator', lazy='dynamic')
    
    def set_password(self, password):
        self.password_hash = generate_password_hash(password)
    
    def check_password(self, password):
        return check_password_hash(self.password_hash, password)
    
    def is_admin(self):
        return self.role == 'admin'
    
    def __repr__(self):
        return f'<User {self.username}>'

class DataUpload(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    data_type = db.Column(db.String(50), nullable=False)
    filename = db.Column(db.String(255), nullable=False)
    file_path = db.Column(db.String(500), nullable=False)
    file_size = db.Column(db.BigInteger)
    upload_time = db.Column(db.DateTime, default=datetime.utcnow)
    status = db.Column(db.String(20), default='uploaded')
    description = db.Column(db.Text)
    
    process_tasks = db.relationship('ProcessTask', backref='data_upload', lazy='dynamic')
    
    def __repr__(self):
        return f'<DataUpload {self.filename}>'

class ProcessTask(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    data_upload_id = db.Column(db.Integer, db.ForeignKey('data_upload.id'), nullable=False)
    task_name = db.Column(db.String(200))
    process_type = db.Column(db.String(50))
    status = db.Column(db.String(20), default='pending')
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    started_at = db.Column(db.DateTime)
    completed_at = db.Column(db.DateTime)
    output_path = db.Column(db.String(500))
    log_message = db.Column(db.Text)
    retry_count = db.Column(db.Integer, default=0)
    error_message = db.Column(db.Text)
    
    inference_tasks = db.relationship('InferenceTask', backref='process_task', lazy='dynamic')
    
    def __repr__(self):
        return f'<ProcessTask {self.id}>'

class InferenceTask(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    process_task_id = db.Column(db.Integer, db.ForeignKey('process_task.id'), nullable=False)
    model_name = db.Column(db.String(100))
    status = db.Column(db.String(20), default='pending')
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    started_at = db.Column(db.DateTime)
    completed_at = db.Column(db.DateTime)
    result_path = db.Column(db.String(500))
    log_message = db.Column(db.Text)
    retry_count = db.Column(db.Integer, default=0)
    error_message = db.Column(db.Text)
    
    explanations = db.relationship('Explanation', backref='inference_task', lazy='dynamic')
    
    def __repr__(self):
        return f'<InferenceTask {self.id}>'

class Explanation(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    inference_task_id = db.Column(db.Integer, db.ForeignKey('inference_task.id'), nullable=False)
    explanation_type = db.Column(db.String(50))
    content = db.Column(db.Text)
    chart_path = db.Column(db.String(500))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    status = db.Column(db.String(20), default='pending')
    
    def __repr__(self):
        return f'<Explanation {self.id}>'

class SystemLog(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)
    level = db.Column(db.String(20))
    module = db.Column(db.String(50))
    message = db.Column(db.Text)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'))
    task_id = db.Column(db.String(100))
    
    def __repr__(self):
        return f'<SystemLog {self.id}>'

class SystemSetting(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    key = db.Column(db.String(100), unique=True, nullable=False)
    value = db.Column(db.Text)
    description = db.Column(db.String(255))
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    updated_by = db.Column(db.Integer, db.ForeignKey('user.id'))
    
    def __repr__(self):
        return f'<SystemSetting {self.key}>'
