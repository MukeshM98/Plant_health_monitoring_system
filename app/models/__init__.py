"""Database models."""
from datetime import datetime
from flask_sqlalchemy import SQLAlchemy
import json

db = SQLAlchemy()


class DiseaseResult(db.Model):
    """Disease detection results."""
    __tablename__ = 'disease_results'
    
    id = db.Column(db.Integer, primary_key=True)
    path = db.Column(db.String(512), nullable=False)
    label = db.Column(db.String(128), nullable=False)
    prob = db.Column(db.Float, nullable=False)
    affected_area = db.Column(db.Float, nullable=False)
    color_json = db.Column(db.Text)  # JSON string
    texture_json = db.Column(db.Text)  # JSON string
    overlays_json = db.Column(db.Text)  # JSON string with asset URLs
    zone_id = db.Column(db.String(64), nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    
    def to_dict(self):
        """Convert to dictionary."""
        return {
            'id': self.id,
            'path': self.path,
            'label': self.label,
            'prob': self.prob,
            'affected_area': self.affected_area,
            'color_stats': json.loads(self.color_json) if self.color_json else {},
            'texture_metrics': json.loads(self.texture_json) if self.texture_json else {},
            'overlays': json.loads(self.overlays_json) if self.overlays_json else {},
            'zone_id': self.zone_id,
            'created_at': self.created_at.isoformat()
        }


class SpectralResult(db.Model):
    """Spectral NDVI analysis results."""
    __tablename__ = 'spectral_results'
    
    id = db.Column(db.Integer, primary_key=True)
    path = db.Column(db.String(512), nullable=False)
    avg_ndvi = db.Column(db.Float, nullable=False)
    breakdown_json = db.Column(db.Text)  # JSON with healthy/moderate/stressed areas
    classification = db.Column(db.String(64), nullable=False)
    overlays_json = db.Column(db.Text)  # JSON with asset URLs
    zone_id = db.Column(db.String(64), nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    
    def to_dict(self):
        """Convert to dictionary."""
        return {
            'id': self.id,
            'path': self.path,
            'avg_ndvi': self.avg_ndvi,
            'area_breakdown': json.loads(self.breakdown_json) if self.breakdown_json else {},
            'classification': self.classification,
            'overlays': json.loads(self.overlays_json) if self.overlays_json else {},
            'zone_id': self.zone_id,
            'created_at': self.created_at.isoformat()
        }


class IoTReading(db.Model):
    """IoT sensor readings."""
    __tablename__ = 'iot_readings'
    
    id = db.Column(db.Integer, primary_key=True)
    zone_id = db.Column(db.String(64), nullable=False)
    moisture = db.Column(db.Float, nullable=False)
    temperature = db.Column(db.Float, nullable=False)
    humidity = db.Column(db.Float, nullable=False)
    light = db.Column(db.Float, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    
    def to_dict(self):
        """Convert to dictionary."""
        return {
            'id': self.id,
            'zone_id': self.zone_id,
            'moisture': self.moisture,
            'temperature': self.temperature,
            'humidity': self.humidity,
            'light': self.light,
            'created_at': self.created_at.isoformat()
        }


class ZoneScore(db.Model):
    """Zone health scores from fusion."""
    __tablename__ = 'zone_scores'
    
    id = db.Column(db.Integer, primary_key=True)
    zone_id = db.Column(db.String(64), nullable=False)
    score = db.Column(db.Float, nullable=False)
    breakdown_json = db.Column(db.Text)  # JSON with component scores
    category = db.Column(db.String(32), nullable=False)  # Excellent/Good/Watch/Critical
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    
    def to_dict(self):
        """Convert to dictionary."""
        return {
            'id': self.id,
            'zone_id': self.zone_id,
            'score': self.score,
            'breakdown': json.loads(self.breakdown_json) if self.breakdown_json else {},
            'category': self.category,
            'created_at': self.created_at.isoformat()
        }


class Report(db.Model):
    """Generated PDF reports."""
    __tablename__ = 'reports'
    
    id = db.Column(db.Integer, primary_key=True)
    module = db.Column(db.String(64), nullable=False)  # 'disease' or 'spectral'
    path = db.Column(db.String(512), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    foreign_id = db.Column(db.Integer, nullable=True)  # ID of disease_result or spectral_result
    
    def to_dict(self):
        """Convert to dictionary."""
        return {
            'id': self.id,
            'module': self.module,
            'path': self.path,
            'created_at': self.created_at.isoformat(),
            'foreign_id': self.foreign_id
        }


class AlertLog(db.Model):
    """Alert logs."""
    __tablename__ = 'alerts'
    
    id = db.Column(db.Integer, primary_key=True)
    level = db.Column(db.String(32), nullable=False)  # info/warn/critical
    message = db.Column(db.String(512), nullable=False)
    zone_id = db.Column(db.String(64), nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    
    def to_dict(self):
        """Convert to dictionary."""
        return {
            'id': self.id,
            'level': self.level,
            'message': self.message,
            'zone_id': self.zone_id,
            'created_at': self.created_at.isoformat()
        }

