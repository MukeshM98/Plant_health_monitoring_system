"""ML inference service."""
import os
import json
import numpy as np
import torch
import torch.nn as nn
from torchvision import transforms
from PIL import Image
import cv2
from typing import Tuple, Dict, Any, Optional
from functools import lru_cache

from app.services.explain import (
    compute_gradcam, compute_shap_values,
    create_gradcam_overlay, create_shap_overlay,
    generate_reasoning_caption
)
from app.services.storage import save_analysis_asset


# Load labelmap
def load_labelmap(labelmap_path: str) -> Dict[str, int]:
    """Load class label mapping."""
    if os.path.exists(labelmap_path):
        with open(labelmap_path, 'r') as f:
            data = json.load(f)
            return {v: k for k, v in data.items()} if isinstance(data, dict) else data
    # Default classes
    return {
        0: "Healthy",
        1: "Bacterial Spot",
        2: "Early Blight",
        3: "Late Blight",
        4: "Leaf Mold",
        5: "Septoria Leaf Spot",
        6: "Spider Mites",
        7: "Target Spot",
        8: "Yellow Leaf Curl Virus",
        9: "Mosaic Virus"
    }


class SimplePlantModel(nn.Module):
    """Simple CNN model for plant disease classification."""
    def __init__(self, num_classes: int = 10):
        super().__init__()
        # Use ResNet-18 backbone
        from torchvision.models import resnet18
        self.backbone = resnet18(pretrained=True)
        self.backbone.fc = nn.Linear(self.backbone.fc.in_features, num_classes)
    
    def forward(self, x):
        return self.backbone(x)


@lru_cache(maxsize=1)
def load_model(model_path: str, labelmap_path: str, device: str = 'cpu'):
    """Load trained model (cached)."""
    labelmap = load_labelmap(labelmap_path)
    num_classes = len(labelmap)
    
    model = SimplePlantModel(num_classes=num_classes)
    
    if os.path.exists(model_path):
        try:
            checkpoint = torch.load(model_path, map_location=device)
            if isinstance(checkpoint, dict) and 'model_state_dict' in checkpoint:
                model.load_state_dict(checkpoint['model_state_dict'])
            else:
                model.load_state_dict(checkpoint)
            print(f"Loaded model from {model_path}")
        except Exception as e:
            print(f"Error loading model: {e}. Using untrained model.")
    else:
        print(f"Model not found at {model_path}. Using untrained model.")
    
    model.eval()
    model.to(device)
    return model, labelmap


def preprocess_image(image_path: str, size: Tuple[int, int] = (224, 224)) -> torch.Tensor:
    """Preprocess image for inference."""
    transform = transforms.Compose([
        transforms.Resize(size),
        transforms.ToTensor(),
        transforms.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225])
    ])
    
    img = Image.open(image_path).convert('RGB')
    tensor = transform(img).unsqueeze(0)
    return tensor


def analyze_color_features(image_path: str) -> Dict[str, float]:
    """Extract color statistics."""
    img = cv2.imread(image_path)
    if img is None:
        return {}
    
    img_rgb = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
    img_hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
    
    # RGB stats
    r, g, b = img_rgb[:, :, 0], img_rgb[:, :, 1], img_rgb[:, :, 2]
    h, s, v = img_hsv[:, :, 0], img_hsv[:, :, 1], img_hsv[:, :, 2]
    
    # Color ratios
    total = r + g + b
    total[total == 0] = 1
    green_ratio = float(np.mean(g / total))
    brown_ratio = float(np.mean((r > g) & (r > b).astype(float)))
    
    return {
        'h_mean': float(np.mean(h)),
        's_mean': float(np.mean(s) / 255.0),
        'v_mean': float(np.mean(v) / 255.0),
        'green_ratio': green_ratio,
        'brown_ratio': brown_ratio
    }


def analyze_texture_features(image_path: str) -> Dict[str, float]:
    """Extract texture features."""
    from skimage.feature import local_binary_pattern
    from skimage.feature import blob_log
    
    img = cv2.imread(image_path, cv2.IMREAD_GRAYSCALE)
    if img is None:
        return {}
    
    # LBP (Local Binary Pattern)
    radius = 3
    n_points = 8 * radius
    lbp = local_binary_pattern(img, n_points, radius, method='uniform')
    lbp_hist, _ = np.histogram(lbp.ravel(), bins=n_points + 2, range=(0, n_points + 2))
    lbp_hist = lbp_hist.astype(float)
    lbp_hist /= (lbp_hist.sum() + 1e-8)
    lbp_uniformity = float(np.max(lbp_hist))
    
    # Edge density
    edges = cv2.Canny(img, 50, 150)
    edge_density = float(np.mean(edges > 0))
    
    # Spot count (blob detection)
    blobs = blob_log(img, max_sigma=30, num_sigma=10, threshold=0.1)
    spot_count = len(blobs)
    
    return {
        'lbp_uniformity': lbp_uniformity,
        'edge_density': edge_density,
        'spot_count': spot_count
    }


def compute_affected_area(gradcam_heatmap: np.ndarray, threshold: float = 0.5) -> float:
    """Compute affected area percentage from Grad-CAM heatmap."""
    affected_pixels = np.sum(gradcam_heatmap > threshold)
    total_pixels = gradcam_heatmap.size
    return float(affected_pixels / total_pixels)


def predict_disease(
    image_path: str,
    model_path: str,
    labelmap_path: str,
    device: str = 'cpu'
) -> Dict[str, Any]:
    """
    Complete disease prediction pipeline with explainability.
    """
    # Load model
    model, labelmap = load_model(model_path, labelmap_path, device)
    
    # Preprocess
    input_tensor = preprocess_image(image_path)
    input_tensor = input_tensor.to(device)
    
    # Inference
    with torch.no_grad():
        output = model(input_tensor)
        probs = torch.softmax(output, dim=1)[0]
    
    # Get prediction
    pred_idx = int(torch.argmax(probs))
    prediction = labelmap.get(pred_idx, f"Class_{pred_idx}")
    confidence = float(probs[pred_idx].cpu().numpy())
    
    # Get top alternatives
    top3_idx = torch.topk(probs, min(3, len(labelmap)))[1].cpu().numpy()
    top_alt_classes = [
        {"label": labelmap.get(int(idx), f"Class_{idx}"), "prob": float(probs[idx].cpu().numpy())}
        for idx in top3_idx
    ]
    
    # Explainability
    try:
        gradcam_heatmap = compute_gradcam(model, input_tensor, pred_idx)
        gradcam_path, gradcam_url = create_gradcam_overlay(image_path, gradcam_heatmap)
        
        shap_values = compute_shap_values(model, input_tensor, pred_idx)
        shap_path, shap_url = create_shap_overlay(image_path, shap_values)
        
        affected_area = compute_affected_area(gradcam_heatmap)
    except Exception as e:
        print(f"Explainability error: {e}")
        # Fallback: create simple saliency
        img = cv2.imread(image_path)
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        saliency = cv2.GaussianBlur(gray.astype(float), (21, 21), 0)
        saliency = saliency / (saliency.max() + 1e-8)
        gradcam_path, gradcam_url = create_gradcam_overlay(image_path, saliency)
        shap_path, shap_url = gradcam_path, gradcam_url
        affected_area = 0.1
    
    # Color and texture analysis
    color_stats = analyze_color_features(image_path)
    texture_metrics = analyze_texture_features(image_path)
    
    # Generate reasoning
    reasoning = generate_reasoning_caption(
        prediction, confidence, color_stats, texture_metrics, affected_area
    )
    
    # Create probability bar chart
    prob_bar_path, prob_bar_url = create_probability_chart(top_alt_classes)
    
    return {
        'prediction': prediction,
        'confidence': confidence,
        'affected_area_pct': affected_area,
        'color_stats': color_stats,
        'texture_metrics': texture_metrics,
        'explanations': {
            'reasoning': reasoning,
            'top_alt_classes': top_alt_classes
        },
        'assets': {
            'overlay_gradcam': gradcam_url,
            'overlay_shap': shap_url,
            'prob_bar': prob_bar_url
        }
    }


def create_probability_chart(top_classes: list) -> Tuple[str, str]:
    """Create probability bar chart visualization."""
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    
    labels = [c['label'] for c in top_classes]
    probs = [c['prob'] for c in top_classes]
    
    plt.figure(figsize=(8, 4))
    bars = plt.barh(labels, probs, color=['#00eaff', '#9fbcff', '#cfd0ff'])
    plt.xlabel('Probability', color='#00eaff')
    plt.ylabel('Class', color='#00eaff')
    plt.title('Top Class Probabilities', color='#00eaff')
    plt.xlim(0, 1)
    plt.gca().set_facecolor('#0a0f1f')
    plt.gca().tick_params(colors='#00eaff')
    plt.gca().spines['bottom'].set_color('#00eaff')
    plt.gca().spines['top'].set_color('#00eaff')
    plt.gca().spines['right'].set_color('#00eaff')
    plt.gca().spines['left'].set_color('#00eaff')
    
    # Add value labels
    for i, (bar, prob) in enumerate(zip(bars, probs)):
        plt.text(prob + 0.01, i, f'{prob:.2%}', va='center', color='#00eaff')
    
    plt.tight_layout()
    
    # Save
    from io import BytesIO
    buf = BytesIO()
    plt.savefig(buf, format='png', facecolor='#0a0f1f', dpi=100)
    buf.seek(0)
    img = Image.open(buf)
    plt.close()
    
    filepath, url_path = save_analysis_asset(img, 'prob_bar')
    return filepath, url_path

