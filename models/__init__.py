from datetime import datetime

from flask_sqlalchemy import SQLAlchemy


db = SQLAlchemy()


class SensorReading(db.Model):
    __tablename__ = 'sensors'

    id = db.Column(db.Integer, primary_key=True)
    moisture = db.Column(db.Float, nullable=False)
    temp = db.Column(db.Float, nullable=False)
    humidity = db.Column(db.Float, nullable=False)
    light = db.Column(db.Float, nullable=False)
    timestamp = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)


class ImagePrediction(db.Model):
    __tablename__ = 'images'

    id = db.Column(db.Integer, primary_key=True)
    file_path = db.Column(db.String(512), nullable=False)
    prediction = db.Column(db.String(128), nullable=False)
    confidence = db.Column(db.Float, nullable=False)
    timestamp = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)


class SpectralRecord(db.Model):
    __tablename__ = 'spectral'

    id = db.Column(db.Integer, primary_key=True)
    ndvi_score = db.Column(db.Float, nullable=False)
    image_path = db.Column(db.String(512), nullable=False)
    timestamp = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)


class IrrigationLog(db.Model):
    __tablename__ = 'irrigation'

    id = db.Column(db.Integer, primary_key=True)
    triggered_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    duration = db.Column(db.Integer, nullable=False)
    reason = db.Column(db.String(256), nullable=False)


class AlertLog(db.Model):
    __tablename__ = 'alerts'

    id = db.Column(db.Integer, primary_key=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    level = db.Column(db.String(32), nullable=False)  # info/warn/critical
    message = db.Column(db.String(512), nullable=False)


