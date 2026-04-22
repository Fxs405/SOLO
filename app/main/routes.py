from flask import render_template, redirect, url_for
from flask_login import current_user, login_required
from app.main import main
from app.models import DataUpload, ProcessTask, InferenceTask, SystemLog
from app import db
from datetime import datetime, timedelta

@main.route('/')
@main.route('/index')
@login_required
def index():
    uploads_count = DataUpload.query.filter_by(user_id=current_user.id).count()
    processes_count = ProcessTask.query.filter_by(user_id=current_user.id).count()
    inferences_count = InferenceTask.query.filter_by(user_id=current_user.id).count()
    
    recent_activities = []
    
    recent_uploads = DataUpload.query.filter_by(
        user_id=current_user.id
    ).order_by(DataUpload.upload_time.desc()).limit(3).all()
    
    recent_processes = ProcessTask.query.filter_by(
        user_id=current_user.id
    ).order_by(ProcessTask.created_at.desc()).limit(3).all()
    
    recent_inferences = InferenceTask.query.filter_by(
        user_id=current_user.id
    ).order_by(InferenceTask.created_at.desc()).limit(3).all()
    
    return render_template('main/index.html', 
                          title='仪表盘',
                          uploads_count=uploads_count,
                          processes_count=processes_count,
                          inferences_count=inferences_count,
                          recent_uploads=recent_uploads,
                          recent_processes=recent_processes,
                          recent_inferences=recent_inferences)

@main.route('/dashboard')
@login_required
def dashboard():
    return redirect(url_for('main.index'))
