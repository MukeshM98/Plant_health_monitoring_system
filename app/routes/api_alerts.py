"""Alerts API routes."""
from flask import Blueprint, jsonify, request
from app.models import AlertLog

api_alerts_bp = Blueprint('api_alerts', __name__)


@api_alerts_bp.route('/alerts', methods=['GET'])
def get_alerts():
    """Get recent alerts."""
    try:
        limit = int(request.args.get('limit', 100))
        level = request.args.get('level')
        
        query = AlertLog.query
        if level:
            query = query.filter_by(level=level)
        
        alerts = query.order_by(AlertLog.created_at.desc()).limit(limit).all()
        
        return jsonify({
            'alerts': [a.to_dict() for a in alerts]
        }), 200
    except Exception as e:
        return jsonify({'error': f'Failed to retrieve alerts: {str(e)}'}), 500

