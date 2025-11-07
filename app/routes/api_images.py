"""Image disease detection API routes."""
import os
import json
from datetime import datetime
from flask import Blueprint, request, jsonify, current_app
from app.models import db, DiseaseResult
from app.services.validators import validate_image_file, strip_exif
from app.services.storage import save_uploaded_file
from app.services.ml_infer import predict_disease
from app.services.alerts import check_disease_alerts
from app.services.pdf import generate_disease_report

api_images_bp = Blueprint('api_images', __name__)


@api_images_bp.route('/predict', methods=['POST'])
def predict():
    """Disease prediction endpoint."""
    if 'image' not in request.files:
        return jsonify({'error': 'No image file provided'}), 400
    
    file = request.files['image']
    zone_id = request.form.get('zone_id', None)
    
    # Validate file
    is_valid, error_msg = validate_image_file(file)
    if not is_valid:
        return jsonify({'error': error_msg}), 400
    
    try:
        # Save uploaded file
        filepath, url_path = save_uploaded_file(file, 'uploads')
        
        # Strip EXIF
        strip_exif(filepath)
        
        # Run prediction
        config = current_app.config
        result = predict_disease(
            filepath,
            config['MODEL_PATH'],
            config['LABELMAP_PATH'],
            device='cpu'
        )
        
        # Store in database
        disease_result = DiseaseResult(
            path=filepath,
            label=result['prediction'],
            prob=result['confidence'],
            affected_area=result['affected_area_pct'],
            color_json=json.dumps(result['color_stats']),
            texture_json=json.dumps(result['texture_metrics']),
            overlays_json=json.dumps(result['assets']),
            zone_id=zone_id
        )
        db.session.add(disease_result)
        db.session.commit()
        
        # Check alerts
        check_disease_alerts(result['confidence'], result['affected_area_pct'], zone_id)
        
        # Generate PDF report
        report_url = generate_disease_report(result, filepath, disease_result.id)
        
        # Prepare response
        response = {
            'prediction': result['prediction'],
            'confidence': result['confidence'],
            'affected_area_pct': result['affected_area_pct'],
            'color_stats': result['color_stats'],
            'texture_metrics': result['texture_metrics'],
            'explanations': result['explanations'],
            'assets': result['assets'],
            'timestamp': datetime.utcnow().isoformat(),
            'report_pdf': report_url,
            'id': disease_result.id
        }
        
        return jsonify(response), 200
        
    except Exception as e:
        return jsonify({'error': f'Prediction failed: {str(e)}'}), 500
