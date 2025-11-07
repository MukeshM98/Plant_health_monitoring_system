"""Seed demo data for testing."""
import os
import sys
import json
from datetime import datetime, timedelta
from pathlib import Path
import random

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from app import create_app
from app.models import db, IoTReading, DiseaseResult, SpectralResult, ZoneScore, AlertLog


def seed_demo_data():
    """Seed database with demo data."""
    app = create_app()
    
    with app.app_context():
        # Clear existing data (optional)
        # db.drop_all()
        # db.create_all()
        
        # Seed IoT readings
        zones = ['A-1', 'A-2', 'B-1', 'B-2', 'C-1', 'C-2']
        for zone_id in zones:
            for i in range(10):
                reading = IoTReading(
                    zone_id=zone_id,
                    moisture=random.uniform(30, 80),
                    temperature=random.uniform(18, 32),
                    humidity=random.uniform(45, 85),
                    light=random.uniform(150, 900),
                    created_at=datetime.utcnow() - timedelta(hours=i)
                )
                db.session.add(reading)
        
        # Seed zone scores
        for zone_id in zones:
            score = random.uniform(40, 95)
            category = 'Excellent' if score >= 85 else 'Good' if score >= 70 else 'Watch' if score >= 55 else 'Critical'
            
            zone_score = ZoneScore(
                zone_id=zone_id,
                score=score,
                breakdown_json=json.dumps({
                    'disease_risk': random.uniform(0, 0.5),
                    'ndvi_stress': random.uniform(0, 0.4),
                    'env_deviation': random.uniform(0, 0.3)
                }),
                category=category,
                created_at=datetime.utcnow() - timedelta(hours=random.randint(0, 24))
            )
            db.session.add(zone_score)
        
        # Seed alerts
        alerts = [
            ('critical', 'High disease confidence detected in Zone A-1'),
            ('warning', 'Low moisture detected in Zone B-2'),
            ('info', 'Scheduled irrigation completed for Zone C-1'),
            ('warning', 'NDVI stress detected in Zone A-2'),
        ]
        
        for level, message in alerts:
            alert = AlertLog(
                level=level,
                message=message,
                zone_id=random.choice(zones),
                created_at=datetime.utcnow() - timedelta(hours=random.randint(1, 48))
            )
            db.session.add(alert)
        
        db.session.commit()
        print("Demo data seeded successfully!")
        print(f"Created IoT readings for {len(zones)} zones")
        print(f"Created zone scores for {len(zones)} zones")
        print(f"Created {len(alerts)} alerts")


if __name__ == '__main__':
    seed_demo_data()

