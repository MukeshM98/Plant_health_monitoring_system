import os


class Config:
    SECRET_KEY = os.getenv('SECRET_KEY', 'dev-secret')
    SQLALCHEMY_DATABASE_URI = os.getenv('DATABASE_URL', 'sqlite:///db/app.db')
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    UPLOAD_FOLDER = os.getenv('UPLOAD_FOLDER', os.path.join(os.getcwd(), 'uploads'))
    SENSOR_MOISTURE_THRESHOLD = float(os.getenv('SENSOR_MOISTURE_THRESHOLD', '30'))
    IRRIGATION_DURATION_SECONDS = int(os.getenv('IRRIGATION_DURATION_SECONDS', '30'))
    ALERT_EMAILS = os.getenv('ALERT_EMAILS', '')
    SMTP_SERVER = os.getenv('SMTP_SERVER', '')
    SMTP_PORT = int(os.getenv('SMTP_PORT', '587'))
    SMTP_USER = os.getenv('SMTP_USER', '')
    SMTP_PASS = os.getenv('SMTP_PASS', '')
    TWILIO_SID = os.getenv('TWILIO_SID', '')
    TWILIO_TOKEN = os.getenv('TWILIO_TOKEN', '')
    TWILIO_FROM = os.getenv('TWILIO_FROM', '')
    TWILIO_TO = os.getenv('TWILIO_TO', '')
    MODEL_PATH = os.getenv('MODEL_PATH', os.path.join(os.getcwd(), 'models', 'plant_hybrid.pt'))


