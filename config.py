import os

class Config:
    SECRET_KEY = os.environ.get('SECRET_KEY', 'ckd_healthcare_ai_secure_token_9833_2026')
    
    # MySQL Database Configuration
    DB_HOST = os.environ.get('DB_HOST', 'localhost')
    DB_PORT = int(os.environ.get('DB_PORT', 3306))
    DB_USER = os.environ.get('DB_USER', 'root')
    DB_PASSWORD = os.environ.get('DB_PASSWORD', '')  # Set your MySQL root password here or in environment variable
    DB_NAME = os.environ.get('DB_NAME', 'ckd_prediction_db')
    
    # SQLite fallback file (supports SQLITE_DB_PATH env var for cloud disks)
    SQLITE_DB_PATH = os.environ.get(
        'SQLITE_DB_PATH',
        os.path.join(os.path.dirname(__file__), 'ckd_app.db')
    )
