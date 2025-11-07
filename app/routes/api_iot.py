"""IoT sensor data API routes."""
from datetime import datetime
from flask import Blueprint, request, jsonify, current_app
from app.models import db, IoTReading
from app.services.validators import validate_iot_data, validate_zone_id
from app.services.alerts import check_iot_alerts

api_iot_bp = Blueprint('api_iot', __name__)


@api_iot_bp.route('/update', methods=['POST'])
def update():
    """Update IoT sensor readings."""
    data = request.get_json(silent=True)
    
    if not data:
        return jsonify({'error': 'No JSON data provided'}), 400
    
    # Validate zone_id
    zone_id = data.get('zone_id')
    if not zone_id or not validate_zone_id(zone_id):
        return jsonify({'error': 'Invalid or missing zone_id'}), 400
    
    # Validate IoT data
    is_valid, error_msg = validate_iot_data(data)
    if not is_valid:
        return jsonify({'error': error_msg}), 400
    
    try:
        # Create reading
        reading = IoTReading(
            zone_id=zone_id,
            moisture=float(data['moisture']),
            temperature=float(data['temperature']),
            humidity=float(data['humidity']),
            light=float(data['light'])
        )
        db.session.add(reading)
        db.session.commit()
        
        # Check alerts
        check_iot_alerts(
            reading.moisture,
            reading.temperature,
            reading.humidity,
            reading.light,
            zone_id
        )
        
        return jsonify({
            'success': True,
            'id': reading.id,
            'timestamp': reading.created_at.isoformat()
        }), 200
        
    except Exception as e:
        return jsonify({'error': f'Failed to save reading: {str(e)}'}), 500


@api_iot_bp.route('/latest', methods=['GET'])
def latest():
    """Get latest IoT reading for a zone."""
    zone_id = request.args.get('zone_id')
    
    if not zone_id or not validate_zone_id(zone_id):
        return jsonify({'error': 'Invalid or missing zone_id'}), 400
    
    try:
        reading = IoTReading.query.filter_by(zone_id=zone_id)\
            .order_by(IoTReading.created_at.desc()).first()
        
        if not reading:
            return jsonify({'error': 'No readings found for zone'}), 404
        
        return jsonify(reading.to_dict()), 200
        
    except Exception as e:
        return jsonify({'error': f'Failed to retrieve reading: {str(e)}'}), 500
