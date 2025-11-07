"""Spectral NDVI analysis API routes."""
import os
import json
from datetime import datetime
from flask import Blueprint, request, jsonify, current_app
from app.models import db, SpectralResult
from app.services.validators import validate_image_file, strip_exif
from app.services.storage import save_uploaded_file
from app.services.ndvi import analyze_spectral_image
from app.services.alerts import check_ndvi_alerts
from app.services.pdf import generate_spectral_report

api_spectral_bp = Blueprint('api_spectral', __name__)


@api_spectral_bp.route('/analyze', methods=['POST'])
def analyze():
    """NDVI analysis endpoint."""
    if 'image' not in request.files:
        return jsonify({'error': 'No image file provided'}), 400
    
    file = request.files['image']
    zone_id = request.form.get('zone_id', None)
    has_nir = request.form.get('has_nir', 'false').lower() == 'true'
    
    # Validate file
    is_valid, error_msg = validate_image_file(file)
    if not is_valid:
        return jsonify({'error': error_msg}), 400
    
    try:
        # Save uploaded file
        filepath, url_path = save_uploaded_file(file, 'uploads')
        
        # Strip EXIF
        strip_exif(filepath)
        
        # Run NDVI analysis
        result = analyze_spectral_image(filepath, has_nir=has_nir)
        
        # Store in database
        spectral_result = SpectralResult(
            path=filepath,
            avg_ndvi=result['avg_ndvi'],
            breakdown_json=json.dumps(result['area_breakdown']),
            classification=result['classification'],
            overlays_json=json.dumps(result['assets']),
            zone_id=zone_id
        )
        db.session.add(spectral_result)
        db.session.commit()
        
        # Check alerts
        check_ndvi_alerts(
            result['avg_ndvi'],
            result['area_breakdown']['stressed'],
            zone_id
        )
        
        # Generate PDF report
        report_url = generate_spectral_report(result, filepath, spectral_result.id)
        
        # Prepare response
        response = {
            'avg_ndvi': result['avg_ndvi'],
            'ndvi_stats': result['ndvi_stats'],
            'area_breakdown': result['area_breakdown'],
            'classification': result['classification'],
            'explanations': result['explanations'],
            'assets': result['assets'],
            'timestamp': datetime.utcnow().isoformat(),
            'report_pdf': report_url,
            'id': spectral_result.id
        }
        
        return jsonify(response), 200
        
    except Exception as e:
        return jsonify({'error': f'NDVI analysis failed: {str(e)}'}), 500

