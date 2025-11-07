"""Spectral NDVI analysis service."""
import numpy as np
import cv2
from PIL import Image
from typing import Tuple, Dict, Any
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

from app.services.storage import save_analysis_asset


def compute_ndvi(image_path: str, has_nir: bool = False) -> Tuple[np.ndarray, Dict[str, Any]]:
    """
    Compute NDVI map from image.
    If has_nir=False, uses pseudo-NIR estimation (green channel as proxy).
    """
    img = Image.open(image_path).convert('RGB')
    arr = np.array(img).astype(np.float32)
    
    if has_nir and arr.shape[2] >= 4:
        # True NIR band available
        red = arr[:, :, 0]
        nir = arr[:, :, 3]  # Assuming NIR is 4th channel
    else:
        # Pseudo-NIR: use green channel as NIR proxy
        red = arr[:, :, 0]
        nir = arr[:, :, 1]  # Green as NIR proxy
    
    # Compute NDVI: (NIR - RED) / (NIR + RED)
    denominator = nir + red
    denominator[denominator == 0] = 1e-6
    ndvi = (nir - red) / denominator
    
    # Clamp to valid range [-1, 1]
    ndvi = np.clip(ndvi, -1.0, 1.0)
    
    # Statistics
    ndvi_flat = ndvi.flatten()
    ndvi_flat = ndvi_flat[~np.isnan(ndvi_flat)]
    
    stats = {
        'p10': float(np.percentile(ndvi_flat, 10)),
        'p50': float(np.percentile(ndvi_flat, 50)),
        'p90': float(np.percentile(ndvi_flat, 90)),
        'mean': float(np.nanmean(ndvi)),
        'median': float(np.nanmedian(ndvi)),
        'std': float(np.nanstd(ndvi)),
        'min': float(np.nanmin(ndvi)),
        'max': float(np.nanmax(ndvi))
    }
    
    return ndvi, stats


def classify_ndvi(avg_ndvi: float) -> str:
    """Classify NDVI value."""
    if avg_ndvi >= 0.6:
        return "Healthy"
    elif avg_ndvi >= 0.3:
        return "Moderate"
    else:
        return "Stressed"


def compute_area_breakdown(ndvi: np.ndarray) -> Dict[str, float]:
    """Compute area breakdown by health category."""
    total_pixels = ndvi.size
    healthy = np.sum(ndvi >= 0.6)
    moderate = np.sum((ndvi >= 0.3) & (ndvi < 0.6))
    stressed = np.sum(ndvi < 0.3)
    
    return {
        'healthy': float(healthy / total_pixels),
        'moderate': float(moderate / total_pixels),
        'stressed': float(stressed / total_pixels)
    }


def create_ndvi_heatmap(ndvi: np.ndarray) -> Tuple[str, str]:
    """Create NDVI heatmap visualization."""
    # Normalize to [0, 255]
    ndvi_norm = ((ndvi + 1.0) / 2.0 * 255.0).clip(0, 255).astype(np.uint8)
    
    # Apply colormap (red=stressed, yellow=moderate, green=healthy)
    heatmap = cv2.applyColorMap(ndvi_norm, cv2.COLORMAP_TURBO)
    heatmap_rgb = cv2.cvtColor(heatmap, cv2.COLOR_BGR2RGB)
    
    filepath, url_path = save_analysis_asset(heatmap_rgb, 'ndvi_heatmap')
    return filepath, url_path


def create_ndvi_histogram(ndvi: np.ndarray, stats: Dict[str, Any]) -> Tuple[str, str]:
    """Create NDVI histogram visualization."""
    ndvi_flat = ndvi.flatten()
    ndvi_flat = ndvi_flat[~np.isnan(ndvi_flat)]
    
    plt.figure(figsize=(10, 6))
    plt.hist(ndvi_flat, bins=50, range=(-1, 1), color='#00eaff', alpha=0.7, edgecolor='#9fbcff')
    plt.axvline(stats['mean'], color='#ff6b6b', linestyle='--', linewidth=2, label=f"Mean: {stats['mean']:.3f}")
    plt.axvline(stats['median'], color='#4ecdc4', linestyle='--', linewidth=2, label=f"Median: {stats['median']:.3f}")
    plt.axvline(0.6, color='#51cf66', linestyle=':', linewidth=1, label='Healthy threshold (0.6)')
    plt.axvline(0.3, color='#ffd93d', linestyle=':', linewidth=1, label='Moderate threshold (0.3)')
    
    plt.xlabel('NDVI Value', color='#00eaff', fontsize=12)
    plt.ylabel('Frequency', color='#00eaff', fontsize=12)
    plt.title('NDVI Distribution', color='#00eaff', fontsize=14)
    plt.legend(loc='upper right', facecolor='#0a0f1f', edgecolor='#00eaff', labelcolor='#00eaff')
    plt.gca().set_facecolor('#0a0f1f')
    plt.gca().tick_params(colors='#00eaff')
    for spine in plt.gca().spines.values():
        spine.set_color('#00eaff')
    
    plt.tight_layout()
    
    # Save
    from io import BytesIO
    buf = BytesIO()
    plt.savefig(buf, format='png', facecolor='#0a0f1f', dpi=100)
    buf.seek(0)
    img = Image.open(buf)
    plt.close()
    
    filepath, url_path = save_analysis_asset(img, 'ndvi_hist')
    return filepath, url_path


def create_ndvi_pie(area_breakdown: Dict[str, float]) -> Tuple[str, str]:
    """Create NDVI pie chart visualization."""
    labels = ['Healthy', 'Moderate', 'Stressed']
    sizes = [
        area_breakdown['healthy'],
        area_breakdown['moderate'],
        area_breakdown['stressed']
    ]
    colors = ['#51cf66', '#ffd93d', '#ff6b6b']
    
    plt.figure(figsize=(8, 8))
    plt.pie(sizes, labels=labels, colors=colors, autopct='%1.1f%%', startangle=90,
            textprops={'color': '#00eaff', 'fontsize': 12})
    plt.title('NDVI Area Breakdown', color='#00eaff', fontsize=14, pad=20)
    plt.gca().set_facecolor('#0a0f1f')
    
    plt.tight_layout()
    
    # Save
    from io import BytesIO
    buf = BytesIO()
    plt.savefig(buf, format='png', facecolor='#0a0f1f', dpi=100)
    buf.seek(0)
    img = Image.open(buf)
    plt.close()
    
    filepath, url_path = save_analysis_asset(img, 'ndvi_pie')
    return filepath, url_path


def generate_ndvi_reasoning(avg_ndvi: float, area_breakdown: Dict[str, float], classification: str) -> str:
    """Generate reasoning caption for NDVI analysis."""
    parts = []
    
    if classification == "Healthy":
        parts.append(f"High NDVI ({avg_ndvi:.3f}) indicates healthy vegetation with strong chlorophyll activity.")
        parts.append("High NIR reflectance and low red absorption suggest vigorous photosynthetic activity.")
    elif classification == "Moderate":
        parts.append(f"Moderate NDVI ({avg_ndvi:.3f}) suggests some vegetation stress.")
        parts.append("Reduced NIR reflectance may indicate water stress or nutrient limitations.")
    else:
        parts.append(f"Low NDVI ({avg_ndvi:.3f}) indicates significant vegetation stress.")
        parts.append("Low NIR reflectance and high red absorption suggest poor health or senescence.")
    
    # Area breakdown insights
    if area_breakdown['healthy'] > 0.6:
        parts.append(f"Majority of area ({area_breakdown['healthy']:.1%}) shows healthy vegetation.")
    elif area_breakdown['stressed'] > 0.25:
        parts.append(f"Significant area ({area_breakdown['stressed']:.1%}) requires immediate attention.")
    
    return " ".join(parts)


def analyze_spectral_image(image_path: str, has_nir: bool = False) -> Dict[str, Any]:
    """
    Complete NDVI analysis pipeline.
    Returns full analysis result.
    """
    # Compute NDVI
    ndvi, stats = compute_ndvi(image_path, has_nir)
    avg_ndvi = stats['mean']
    
    # Classify
    classification = classify_ndvi(avg_ndvi)
    
    # Area breakdown
    area_breakdown = compute_area_breakdown(ndvi)
    
    # Create visualizations
    heatmap_path, heatmap_url = create_ndvi_heatmap(ndvi)
    hist_path, hist_url = create_ndvi_histogram(ndvi, stats)
    pie_path, pie_url = create_ndvi_pie(area_breakdown)
    
    # Generate reasoning
    reasoning = generate_ndvi_reasoning(avg_ndvi, area_breakdown, classification)
    
    return {
        'avg_ndvi': avg_ndvi,
        'ndvi_stats': {
            'p10': stats['p10'],
            'p50': stats['p50'],
            'p90': stats['p90'],
            'mean': stats['mean'],
            'median': stats['median'],
            'std': stats['std']
        },
        'area_breakdown': area_breakdown,
        'classification': classification,
        'explanations': {
            'reasoning': reasoning,
            'thresholds': {
                'healthy': '>0.6',
                'moderate': '0.3-0.6',
                'stressed': '<0.3'
            }
        },
        'assets': {
            'ndvi_heatmap': heatmap_url,
            'ndvi_hist': hist_url,
            'ndvi_pie': pie_url
        }
    }

