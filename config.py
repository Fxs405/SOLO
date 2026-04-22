import os
from datetime import timedelta

class Config:
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'mult-omics-cancer-diagnosis-secret-key'
    
    SQLALCHEMY_DATABASE_URI = os.environ.get('DATABASE_URL') or \
        'sqlite:///site.db'
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    
    UPLOAD_FOLDER = os.path.join(os.path.dirname(__file__), 'uploads')
    MAX_CONTENT_LENGTH = 100 * 1024 * 1024  
    ALLOWED_EXTENSIONS = {'csv', 'txt', 'tsv', 'vcf', 'bed'}
    
    SESSION_TYPE = 'filesystem'
    PERMANENT_SESSION_LIFETIME = timedelta(hours=24)
    
    RESULTS_FOLDER = os.path.join(os.path.dirname(__file__), 'results')
    LOGS_FOLDER = os.path.join(os.path.dirname(__file__), 'logs')
    
    RETRY_MAX_ATTEMPTS = 3
    RETRY_DELAY = 2
