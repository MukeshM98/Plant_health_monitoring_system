"""Multi-factor fusion service for Zone Health Score."""
import numpy as np
from typing import Dict, Any, Optional
from datetime import datetime, timedelta
from flask import current_app
from app.models import db, DiseaseResult, SpectralResult, IoTReading, ZoneScore


def compute_disease_risk_index(confidence: float, affected_area: float) -> float:
    """Compute disease risk index (0-1, higher = worse)."""
    # Weighted combination: confidence * affected_area
    risk = confidence * (0.5 + 0.5 * affected_area)
    return min(risk, 1.0)


def compute_ndvi_stress_index(avg_ndvi: float, area_breakdown: Dict[str, float]) -> float:
    """Compute NDVI stress index (0-1, higher = worse)."""
    # Weighted: stressed area + moderate area * 0.5, adjusted by average NDVI
    stressed_weight = area_breakdown.get('stressed', 0.0)
    moderate_weight = area_breakdown.get('moderate', 0.0) * 0.5
    
    # Also factor in average NDVI (lower = worse)
    ndvi_factor = max(0, (0.3 - avg_ndvi) / 0.3) if avg_ndvi < 0.3 else 0
    
    stress_index = stressed_weight + moderate_weight + ndvi_factor * 0.3
    return min(stress_index, 1.0)


def compute_env_deviation_index(
    moisture: float,
    temperature: float,
    humidity: float,
    light: float
) -> float:
    """Compute environment deviation index (0-1, higher = worse)."""
    config = current_app.config
    
    # Z-score based deviations
    def z_score(value, optimal_min, optimal_max):
        optimal_mean = (optimal_min + optimal_max) / 2
        optimal_std = (optimal_max - optimal_min) / 4  # Approximate
        deviation = abs(value - optimal_mean) / (optimal_std + 1e-6)
        return min(deviation / 2.0, 1.0)  # Normalize to [0, 1]
    
    moisture_dev = z_score(moisture, config['MOISTURE_OPTIMAL_MIN'], config['MOISTURE_OPTIMAL_MAX'])
    temp_dev = z_score(temperature, config['TEMPERATURE_OPTIMAL_MIN'], config['TEMPERATURE_OPTIMAL_MAX'])
    humidity_dev = z_score(humidity, config['HUMIDITY_OPTIMAL_MIN'], config['HUMIDITY_OPTIMAL_MAX'])
    light_dev = z_score(light, config['LIGHT_OPTIMAL_MIN'], config['LIGHT_OPTIMAL_MAX'])
    
    # Average deviation
    env_index = (moisture_dev + temp_dev + humidity_dev + light_dev) / 4.0
    return env_index


def compute_zone_health_score(
    disease_risk: Optional[float] = None,
    ndvi_stress: Optional[float] = None,
    env_deviation: Optional[float] = None,
    weights: Optional[Dict[str, float]] = None
) -> Dict[str, Any]:
    """
    Compute Zone Health Score (0-100).
    
    Args:
        disease_risk: Disease risk index (0-1)
        ndvi_stress: NDVI stress index (0-1)
        env_deviation: Environment deviation index (0-1)
        weights: Custom weights (default from config)
    
    Returns:
        Dict with score, category, and breakdown
    """
    config = current_app.config
    
    w1 = weights.get('w1', config['FUSION_W1']) if weights else config['FUSION_W1']
    w2 = weights.get('w2', config['FUSION_W2']) if weights else config['FUSION_W2']
    w3 = weights.get('w3', config['FUSION_W3']) if weights else config['FUSION_W3']
    
    # Default to 0 if not provided (no penalty)
    disease_risk = disease_risk or 0.0
    ndvi_stress = ndvi_stress or 0.0
    env_deviation = env_deviation or 0.0
    
    # Compute score: 100 - (weighted penalties)
    score = 100.0 - (
        w1 * disease_risk * 100 +
        w2 * ndvi_stress * 100 +
        w3 * env_deviation * 100
    )
    
    score = max(0, min(100, score))  # Clamp to [0, 100]
    
    # Categorize
    if score >= 85:
        category = "Excellent"
    elif score >= 70:
        category = "Good"
    elif score >= 55:
        category = "Watch"
    else:
        category = "Critical"
    
    breakdown = {
        'disease_risk': disease_risk,
        'ndvi_stress': ndvi_stress,
        'env_deviation': env_deviation,
        'weights': {'w1': w1, 'w2': w2, 'w3': w3}
    }
    
    return {
        'score': float(score),
        'category': category,
        'breakdown': breakdown
    }


def get_latest_zone_data(zone_id: str, hours: int = 24) -> Dict[str, Any]:
    """
    Get latest zone data (disease, NDVI, IoT) within time window.
    Returns dict with latest values or None if not found.
    """
    cutoff = datetime.utcnow() - timedelta(hours=hours)
    
    # Latest disease result
    disease = DiseaseResult.query.filter(
        DiseaseResult.zone_id == zone_id,
        DiseaseResult.created_at >= cutoff
    ).order_by(DiseaseResult.created_at.desc()).first()
    
    # Latest spectral result
    spectral = SpectralResult.query.filter(
        SpectralResult.zone_id == zone_id,
        SpectralResult.created_at >= cutoff
    ).order_by(SpectralResult.created_at.desc()).first()
    
    # Latest IoT reading
    iot = IoTReading.query.filter(
        IoTReading.zone_id == zone_id,
        IoTReading.created_at >= cutoff
    ).order_by(IoTReading.created_at.desc()).first()
    
    return {
        'disease': disease,
        'spectral': spectral,
        'iot': iot
    }


def compute_zone_score(zone_id: str) -> Dict[str, Any]:
    """
    Compute Zone Health Score for a zone from latest data.
    """
    data = get_latest_zone_data(zone_id)
    
    # Extract values
    disease_risk = None
    if data['disease']:
        disease_risk = compute_disease_risk_index(
            data['disease'].prob,
            data['disease'].affected_area
        )
    
    ndvi_stress = None
    if data['spectral']:
        import json
        breakdown = json.loads(data['spectral'].breakdown_json) if data['spectral'].breakdown_json else {}
        ndvi_stress = compute_ndvi_stress_index(
            data['spectral'].avg_ndvi,
            breakdown
        )
    
    env_deviation = None
    if data['iot']:
        env_deviation = compute_env_deviation_index(
            data['iot'].moisture,
            data['iot'].temperature,
            data['iot'].humidity,
            data['iot'].light
        )
    
    # Compute score
    result = compute_zone_health_score(disease_risk, ndvi_stress, env_deviation)
    
    # Store in database
    import json
    zone_score = ZoneScore(
        zone_id=zone_id,
        score=result['score'],
        breakdown_json=json.dumps(result['breakdown']),
        category=result['category']
    )
    db.session.add(zone_score)
    db.session.commit()
    
    return result


def apply_analysis_to_zone(zone_id: str, analysis_type: str, analysis_id: int) -> bool:
    """
    Attach analysis result to a zone.
    
    Args:
        zone_id: Zone identifier
        analysis_type: 'disease' or 'spectral'
        analysis_id: ID of DiseaseResult or SpectralResult
    """
    try:
        if analysis_type == 'disease':
            result = DiseaseResult.query.get(analysis_id)
            if result:
                result.zone_id = zone_id
                db.session.commit()
                return True
        elif analysis_type == 'spectral':
            result = SpectralResult.query.get(analysis_id)
            if result:
                result.zone_id = zone_id
                db.session.commit()
                return True
        return False
    except Exception as e:
        print(f"Error applying analysis to zone: {e}")
        return False

