import os
from functools import lru_cache
from typing import Tuple, Dict, Any

import numpy as np
from PIL import Image
import cv2

from .util import save_numpy_image


CLASSES = [
    'Healthy',
    'Bacterial Spot',
    'Early Blight',
    'Late Blight',
    'Leaf Mold',
]


@lru_cache(maxsize=1)
def load_model_once(model_path: str):
    # Placeholder for actual Torch/TF model; return sentinel
    return {'path': model_path, 'ready': os.path.exists(model_path)}


def preprocess_image(path: str) -> np.ndarray:
    img = Image.open(path).convert('RGB').resize((224, 224))
    arr = np.array(img).astype('float32') / 255.0
    # simple normalization
    mean = np.array([0.485, 0.456, 0.406])
    std = np.array([0.229, 0.224, 0.225])
    arr = (arr - mean) / std
    arr = np.transpose(arr, (2, 0, 1))  # C,H,W
    return arr


def analyze_image_visual(path: str) -> Dict[str, Any]:
    # Load original
    bgr = cv2.imread(path)
    if bgr is None:
        raise ValueError('Invalid image file')
    rgb = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
    h, w = rgb.shape[:2]

    # Color stats
    mean_color = rgb.reshape(-1,3).mean(axis=0).tolist()
    std_color = rgb.reshape(-1,3).std(axis=0).tolist()

    # Edge map (Canny) for lesion boundary evidence
    edges = cv2.Canny(bgr, 80, 160)
    _, edges_url = save_numpy_image(edges, 'edges')

    # Color clustering (k-means) to isolate spots/blights
    pixels = rgb.reshape(-1,3).astype(np.float32)
    K = 3
    criteria = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 20, 1.0)
    _, labels, centers = cv2.kmeans(pixels, K, None, criteria, 3, cv2.KMEANS_PP_CENTERS)
    centers = centers.astype('uint8')
    seg = centers[labels.flatten()].reshape(h,w,3)
    _, seg_url = save_numpy_image(seg, 'segments')

    # Green-normalized index (excess green) for chlorosis detection
    r = rgb[:,:,0].astype(np.float32)
    g = rgb[:,:,1].astype(np.float32)
    b = rgb[:,:,2].astype(np.float32)
    exg = 2*g - r - b
    exg_norm = cv2.normalize(exg, None, 0, 255, cv2.NORM_MINMAX).astype('uint8')
    _, exg_url = save_numpy_image(exg_norm, 'exg')

    # Brown index (necrosis proxy): red channel dominance over green
    brown_idx = (r - g)
    brown_norm = cv2.normalize(brown_idx, None, 0, 255, cv2.NORM_MINMAX).astype('uint8')
    _, brown_url = save_numpy_image(brown_norm, 'brown')

    # Grad-CAM style saliency placeholder using Laplacian and smoothing
    gray = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY)
    lap = cv2.Laplacian(gray, cv2.CV_32F, ksize=3)
    sal = cv2.convertScaleAbs(cv2.GaussianBlur(np.abs(lap), (9,9), 0))
    sal_norm = cv2.normalize(sal, None, 0, 255, cv2.NORM_MINMAX).astype('uint8')
    heat = cv2.applyColorMap(sal_norm, cv2.COLORMAP_JET)
    overlay = cv2.addWeighted(bgr, 0.6, heat, 0.4, 0)
    _, gradcam_url = save_numpy_image(cv2.cvtColor(overlay, cv2.COLOR_BGR2RGB), 'gradcam')

    # Simple rule-based reasoning to accompany model output
    chlorosis = float(np.mean(exg < np.percentile(exg, 35)))  # low ExG proportion
    necrosis = float(np.mean(brown_idx > np.percentile(brown_idx, 70)))
    spotty_edges = float(np.mean(edges > 0))

    evidence = {
        'mean_color_rgb': mean_color,
        'std_color_rgb': std_color,
        'edges_map_url': edges_url,
        'segments_url': seg_url,
        'exg_map_url': exg_url,
        'brown_map_url': brown_url,
        'gradcam_url': gradcam_url,
        'chlorosis_score': chlorosis,
        'necrosis_score': necrosis,
        'edge_density': spotty_edges,
    }
    return evidence


def predict_image(model, path: str) -> Tuple[str, float, Dict[str, Any]]:
    _ = preprocess_image(path)
    # Dummy classifier; replace with real CNN+ViT
    base = hash(os.path.basename(path))
    idx = base % len(CLASSES)
    label = CLASSES[idx]
    # fabricate top-3 probabilities
    probs = np.abs(np.random.RandomState(base & 0xffffffff).rand(len(CLASSES))).astype('float32')
    probs = probs / probs.sum()
    confidence = float(probs[idx])
    evidence = analyze_image_visual(path)
    # attach top3 to evidence
    top3_idx = np.argsort(probs)[-3:][::-1]
    evidence['top3'] = [{ 'label': CLASSES[i], 'prob': float(probs[i]) } for i in top3_idx]
    return label, confidence, evidence


