"""Tests for API endpoints."""
import pytest
from app import create_app


@pytest.fixture
def client():
    """Create test client."""
    app = create_app()
    app.config['TESTING'] = True
    app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///:memory:'
    
    with app.test_client() as client:
        with app.app_context():
            from app.models import db
            db.create_all()
        yield client


def test_health_check(client):
    """Test health check endpoint."""
    response = client.get('/healthz')
    assert response.status_code == 200
    data = response.get_json()
    assert data['status'] == 'ok'


def test_iot_update(client):
    """Test IoT update endpoint."""
    response = client.post('/api/iot/update', json={
        'zone_id': 'A-1',
        'moisture': 50,
        'temperature': 25,
        'humidity': 60,
        'light': 400
    })
    assert response.status_code == 200
    data = response.get_json()
    assert data['success'] is True


def test_iot_latest(client):
    """Test IoT latest endpoint."""
    # First create a reading
    client.post('/api/iot/update', json={
        'zone_id': 'A-1',
        'moisture': 50,
        'temperature': 25,
        'humidity': 60,
        'light': 400
    })
    
    # Then retrieve it
    response = client.get('/api/iot/latest?zone_id=A-1')
    assert response.status_code == 200
    data = response.get_json()
    assert data['zone_id'] == 'A-1'

