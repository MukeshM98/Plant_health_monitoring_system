"""Fusion and zone health API routes."""
from flask import Blueprint, request, jsonify
from app.services.fusion import compute_zone_score, apply_analysis_to_zone
from app.models import ZoneScore

api_fusion_bp = Blueprint('api_fusion', __name__)


@api_fusion_bp.route('/zone_score', methods=['GET'])
def zone_score():
    """Get zone health score."""
    zone_id = request.args.get('zone_id')
    
    if not zone_id:
        return jsonify({'error': 'Missing zone_id parameter'}), 400
    
    try:
        result = compute_zone_score(zone_id)
        return jsonify(result), 200
    except Exception as e:
        return jsonify({'error': f'Failed to compute zone score: {str(e)}'}), 500


@api_fusion_bp.route('/apply_to_zone', methods=['POST'])
def apply_to_zone():
    """Attach analysis result to a zone."""
    data = request.get_json(silent=True)
    
    if not data:
        return jsonify({'error': 'No JSON data provided'}), 400
    
    zone_id = data.get('zone_id')
    analysis_type = data.get('analysis_type')  # 'disease' or 'spectral'
    analysis_id = data.get('analysis_id')
    
    if not all([zone_id, analysis_type, analysis_id]):
        return jsonify({'error': 'Missing required fields: zone_id, analysis_type, analysis_id'}), 400
    
    if analysis_type not in ['disease', 'spectral']:
        return jsonify({'error': 'Invalid analysis_type. Must be "disease" or "spectral"'}), 400
    
    try:
        success = apply_analysis_to_zone(zone_id, analysis_type, analysis_id)
        if success:
            return jsonify({'success': True}), 200
        else:
            return jsonify({'error': 'Failed to apply analysis to zone'}), 400
    except Exception as e:
        return jsonify({'error': f'Failed: {str(e)}'}), 500
