import os
import uuid
from typing import Tuple

import numpy as np
from PIL import Image
import cv2
from .util import save_numpy_image
from flask import current_app


def compute_ndvi_map(image_path: str) -> Tuple[str, float, dict]:
    img = Image.open(image_path).convert('RGB')
    arr = np.array(img).astype('float32')
    # Heuristic: Use G channel as NIR proxy if true NIR band missing; R as RED
    red = arr[:, :, 0]
    nir = arr[:, :, 1]
    denom = (nir + red)
    denom[denom == 0] = 1e-6
    ndvi = (nir - red) / denom

    # Normalize 0..255 and colorize heatmap (red->yellow->green)
    ndvi_norm = ((ndvi + 1.0) / 2.0 * 255.0).clip(0, 255).astype('uint8')
    colored = cv2.applyColorMap(ndvi_norm, cv2.COLORMAP_TURBO)
    colored_rgb = cv2.cvtColor(colored, cv2.COLOR_BGR2RGB)
    _, ndvi_url = save_numpy_image(colored_rgb, prefix='ndvi')

    ndvi_score = float(np.nanmean(ndvi))
    # Histogram for evidence
    hist, bin_edges = np.histogram(ndvi.flatten(), bins=20, range=(-1,1), density=True)
    # proportions for classes
    healthy = float(np.mean(ndvi >= 0.6))
    moderate = float(np.mean((ndvi >= 0.3) & (ndvi < 0.6)))
    stressed = float(np.mean(ndvi < 0.3))
    stats = {
        'min': float(np.nanmin(ndvi)),
        'max': float(np.nanmax(ndvi)),
        'mean': ndvi_score,
        'median': float(np.nanmedian(ndvi)),
        'std': float(np.nanstd(ndvi)),
        'hist': hist.tolist(),
        'bins': bin_edges.tolist(),
        'proportions': {
            'healthy': healthy,
            'moderate': moderate,
            'stressed': stressed
        }
    }
    return ndvi_url, ndvi_score, stats


def summarize_ndvi(ndvi_path: str, ndvi_score: float) -> str:
    if ndvi_score >= 0.6:
        status = 'Healthy canopy'
    elif ndvi_score >= 0.4:
        status = 'Moderate health'
    else:
        status = 'Stressed vegetation'
    return f"NDVI {ndvi_score:.2f} - {status}"


