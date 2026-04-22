from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager
from config import Config
import os

db = SQLAlchemy()
login_manager = LoginManager()

def create_app(config_class=Config):
    app = Flask(__name__)
    app.config.from_object(config_class)
    
    db.init_app(app)
    login_manager.init_app(app)
    login_manager.login_view = 'auth.login'
    login_manager.login_message = '请先登录以访问此页面'
    
    os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
    os.makedirs(app.config['RESULTS_FOLDER'], exist_ok=True)
    os.makedirs(app.config['LOGS_FOLDER'], exist_ok=True)
    
    from app.auth.routes import auth
    from app.main.routes import main
    from app.data_inflow.routes import data_inflow
    from app.data_processing.routes import data_processing
    from app.model_inference.routes import model_inference
    from app.result_explanation.routes import result_explanation
    from app.result_display.routes import result_display
    from app.admin.routes import admin
    
    app.register_blueprint(auth, url_prefix='/auth')
    app.register_blueprint(main)
    app.register_blueprint(data_inflow, url_prefix='/data')
    app.register_blueprint(data_processing, url_prefix='/process')
    app.register_blueprint(model_inference, url_prefix='/inference')
    app.register_blueprint(result_explanation, url_prefix='/explain')
    app.register_blueprint(result_display, url_prefix='/results')
    app.register_blueprint(admin, url_prefix='/admin')
    
    from app.models import User
    
    @login_manager.user_loader
    def load_user(user_id):
        return User.query.get(int(user_id))
    
    return app
