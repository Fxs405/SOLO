import os
import logging
from logging.handlers import RotatingFileHandler
from flask import Flask, jsonify
from flask_cors import CORS
from flask_jwt_extended import JWTManager
from datetime import datetime

from backend.config import Config
from backend.models import db
from backend.routes import auth_bp, task_bp, admin_bp

def create_app(config_class=Config):
    app = Flask(__name__)
    app.config.from_object(config_class)
    
    for folder in [
        app.config['UPLOAD_FOLDER'],
        app.config['LOG_FOLDER'],
        app.config['MODEL_FOLDER'],
        app.config['RESULT_FOLDER']
    ]:
        os.makedirs(folder, exist_ok=True)
    
    setup_logging(app)
    
    CORS(app, supports_credentials=True, resources={
        r"/api/*": {"origins": "*"}
    })
    
    db.init_app(app)
    JWTManager(app)
    
    app.register_blueprint(auth_bp, url_prefix='/api/auth')
    app.register_blueprint(task_bp, url_prefix='/api')
    app.register_blueprint(admin_bp, url_prefix='/api/admin')
    
    @app.route('/')
    def index():
        return jsonify({
            'name': 'SOLO - Multi-Omics Diagnosis System',
            'version': '1.0.0',
            'status': 'running',
            'timestamp': datetime.utcnow().isoformat()
        })
    
    @app.route('/health')
    def health():
        return jsonify({'status': 'healthy', 'timestamp': datetime.utcnow().isoformat()})
    
    @app.errorhandler(404)
    def not_found_error(error):
        return jsonify({'error': '资源不存在'}), 404
    
    @app.errorhandler(500)
    def internal_error(error):
        app.logger.error(f'Server Error: {error}')
        return jsonify({'error': '服务器内部错误'}), 500
    
    @app.errorhandler(Exception)
    def handle_exception(e):
        app.logger.error(f'Unhandled Exception: {str(e)}')
        return jsonify({'error': '服务器错误'}), 500
    
    with app.app_context():
        db.create_all()
        app.logger.info('数据库初始化完成')
    
    return app

def setup_logging(app):
    log_level = logging.INFO
    
    formatter = logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    console_handler = logging.StreamHandler()
    console_handler.setLevel(log_level)
    console_handler.setFormatter(formatter)
    
    log_file = os.path.join(app.config['LOG_FOLDER'], 'app.log')
    file_handler = RotatingFileHandler(
        log_file,
        maxBytes=10 * 1024 * 1024,
        backupCount=5,
        encoding='utf-8'
    )
    file_handler.setLevel(log_level)
    file_handler.setFormatter(formatter)
    
    root_logger = logging.getLogger()
    root_logger.setLevel(log_level)
    root_logger.addHandler(console_handler)
    root_logger.addHandler(file_handler)
    
    app.logger.info('日志系统初始化完成')
    app.logger.info(f'日志文件: {log_file}')

app = create_app()

if __name__ == '__main__':
    app.logger.info('启动 SOLO 多组学诊断系统...')
    app.logger.info(f'服务地址: http://localhost:5000')
    app.logger.info(f'API 文档: http://localhost:5000/')
    app.run(debug=True, host='0.0.0.0', port=5000)
