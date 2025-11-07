"""Tests for core services."""
import pytest
import numpy as np
from app.services.fusion import compute_zone_health_score, compute_disease_risk_index
from app.services.ndvi import classify_ndvi, compute_area_breakdown


def test_compute_disease_risk_index():
    """Test disease risk index computation."""
    risk = compute_disease_risk_index(0.9, 0.4)
    assert 0 <= risk <= 1
    assert risk > 0.5  # High confidence and area should give high risk


def test_classify_ndvi():
    """Test NDVI classification."""
    assert classify_ndvi(0.7) == "Healthy"
    assert classify_ndvi(0.5) == "Moderate"
    assert classify_ndvi(0.2) == "Stressed"


def test_compute_area_breakdown():
    """Test NDVI area breakdown computation."""
    ndvi = np.array([0.7, 0.5, 0.2, 0.8, 0.3, 0.1])
    breakdown = compute_area_breakdown(ndvi)
    
    assert 'healthy' in breakdown
    assert 'moderate' in breakdown
    assert 'stressed' in breakdown
    assert abs(sum(breakdown.values()) - 1.0) < 0.01


def test_zone_health_score():
    """Test zone health score computation."""
    result = compute_zone_health_score(
        disease_risk=0.3,
        ndvi_stress=0.2,
        env_deviation=0.1
    )
    
    assert 'score' in result
    assert 'category' in result
    assert 'breakdown' in result
    assert 0 <= result['score'] <= 100
    assert result['category'] in ['Excellent', 'Good', 'Watch', 'Critical']

