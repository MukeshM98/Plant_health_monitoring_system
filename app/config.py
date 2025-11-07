"""Application configuration."""
import os
from pathlib import Path


class Config:
    """Base configuration."""
    SECRET_KEY = os.getenv('SECRET_KEY', 'dev-secret-key-change-in-production')
    SQLALCHEMY_DATABASE_URI = os.getenv(
        'DATABASE_URL',
        f'sqlite:///{Path(__file__).parent.parent / "db" / "app.db"}'
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    
    # Paths
    BASE_DIR = Path(__file__).parent.parent
    UPLOAD_FOLDER = os.getenv('UPLOAD_FOLDER', str(BASE_DIR / 'static' / 'img' / 'uploads'))
    MODEL_PATH = os.getenv('MODEL_PATH', str(BASE_DIR / 'models' / 'plant_model.pt'))
    LABELMAP_PATH = os.getenv('LABELMAP_PATH', str(BASE_DIR / 'models' / 'labelmap.json'))
    
    # ML Settings
    IMAGE_SIZE = (224, 224)
    BATCH_SIZE = 32
    NUM_WORKERS = 4
    
    # IoT Thresholds
    MOISTURE_OPTIMAL_MIN = 40.0
    MOISTURE_OPTIMAL_MAX = 70.0
    TEMPERATURE_OPTIMAL_MIN = 20.0
    TEMPERATURE_OPTIMAL_MAX = 30.0
    HUMIDITY_OPTIMAL_MIN = 50.0
    HUMIDITY_OPTIMAL_MAX = 80.0
    LIGHT_OPTIMAL_MIN = 200.0
    LIGHT_OPTIMAL_MAX = 800.0
    
    # Fusion Weights
    FUSION_W1 = 0.5  # Disease risk weight
    FUSION_W2 = 0.3  # NDVI stress weight
    FUSION_W3 = 0.2  # Environment deviation weight
    
    # Alert Thresholds
    DISEASE_CONFIDENCE_THRESHOLD = 0.85
    AFFECTED_AREA_THRESHOLD = 0.35
    NDVI_STRESSED_THRESHOLD = 0.3
    NDVI_STRESSED_AREA_THRESHOLD = 0.25
    
    # File Upload
    MAX_CONTENT_LENGTH = 16 * 1024 * 1024  # 16MB
    ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif', 'tiff', 'bmp'}
    
    # Email/SMS (stub)
    SMTP_SERVER = os.getenv('SMTP_SERVER', '')
    SMTP_PORT = int(os.getenv('SMTP_PORT', '587'))
    SMTP_USER = os.getenv('SMTP_USER', '')
    SMTP_PASS = os.getenv('SMTP_PASS', '')
    ALERT_EMAILS = os.getenv('ALERT_EMAILS', '').split(',') if os.getenv('ALERT_EMAILS') else []
    
    # Celery (optional)
    CELERY_BROKER_URL = os.getenv('CELERY_BROKER_URL', 'redis://localhost:6379/0')
    CELERY_RESULT_BACKEND = os.getenv('CELERY_RESULT_BACKEND', 'redis://localhost:6379/0')

