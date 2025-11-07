"""Reports API routes."""
import os
from flask import Blueprint, jsonify, current_app
from app.models import Report

api_reports_bp = Blueprint('api_reports', __name__)


@api_reports_bp.route('/list', methods=['GET'])
def list_reports():
    """List all generated reports."""
    try:
        reports = Report.query.order_by(Report.created_at.desc()).limit(100).all()
        return jsonify({
            'reports': [r.to_dict() for r in reports]
        }), 200
    except Exception as e:
        return jsonify({'error': f'Failed to list reports: {str(e)}'}), 500
