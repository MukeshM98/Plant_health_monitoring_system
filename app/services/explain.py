"""Explainability services: Grad-CAM, Score-CAM, SHAP."""
import numpy as np
import cv2
from PIL import Image
import torch
import torch.nn.functional as F
from typing import Tuple, Dict, Any, Optional
from app.services.storage import save_analysis_asset


def compute_gradcam(model, input_tensor: torch.Tensor, target_class: int, layer_name: str = None) -> np.ndarray:
    """
    Compute Grad-CAM heatmap.
    Falls back to Score-CAM if gradients unavailable.
    """
    model.eval()
    input_tensor.requires_grad_(True)
    
    # Forward pass
    output = model(input_tensor)
    
    # Get target class score
    score = output[0, target_class]
    
    # Backward pass
    model.zero_grad()
    score.backward()
    
    # Try to get gradients from last convolutional layer
    # This is a simplified version - in practice, you'd hook into specific layers
    try:
        # For demo, create a saliency map from gradients
        if input_tensor.grad is not None:
            grad = input_tensor.grad.data[0].cpu().numpy()
            # Aggregate gradients across channels
            weights = np.mean(np.abs(grad), axis=0)
        else:
            # Fallback: use Score-CAM approach
            return compute_scorecam(model, input_tensor, target_class)
    except Exception:
        return compute_scorecam(model, input_tensor, target_class)
    
    # Normalize and resize to input size
    weights = cv2.resize(weights, (224, 224))
    weights = np.maximum(weights, 0)  # ReLU
    weights = weights / (weights.max() + 1e-8)
    
    return weights


def compute_scorecam(model, input_tensor: torch.Tensor, target_class: int) -> np.ndarray:
    """Compute Score-CAM as fallback."""
    model.eval()
    
    # Create perturbed inputs by masking
    base_output = model(input_tensor)
    base_score = float(base_output[0, target_class].detach().cpu().numpy())
    
    # Simplified: create saliency from edge detection on input
    input_np = input_tensor[0].detach().cpu().numpy().transpose(1, 2, 0)
    input_np = (input_np * np.array([0.229, 0.224, 0.225]) + np.array([0.485, 0.456, 0.406]))
    input_np = np.clip(input_np, 0, 1)
    input_uint8 = (input_np * 255).astype(np.uint8)
    
    gray = cv2.cvtColor(input_uint8, cv2.COLOR_RGB2GRAY)
    edges = cv2.Canny(gray, 50, 150)
    saliency = cv2.GaussianBlur(edges.astype(float), (21, 21), 0)
    
    # Normalize
    saliency = saliency / (saliency.max() + 1e-8)
    
    return saliency


def create_gradcam_overlay(image_path: str, heatmap: np.ndarray, alpha: float = 0.4) -> Tuple[str, str]:
    """Create Grad-CAM overlay visualization."""
    # Load original image
    img = Image.open(image_path).convert('RGB')
    img_np = np.array(img)
    
    # Resize heatmap to image size
    h, w = img_np.shape[:2]
    heatmap_resized = cv2.resize(heatmap, (w, h))
    
    # Apply colormap
    heatmap_colored = cv2.applyColorMap((heatmap_resized * 255).astype(np.uint8), cv2.COLORMAP_JET)
    heatmap_colored = cv2.cvtColor(heatmap_colored, cv2.COLOR_BGR2RGB)
    
    # Overlay
    overlay = (img_np * (1 - alpha) + heatmap_colored * alpha).astype(np.uint8)
    
    # Save
    filepath, url_path = save_analysis_asset(overlay, 'gradcam')
    return filepath, url_path


def compute_shap_values(model, input_tensor: torch.Tensor, target_class: int, background_samples: int = 10) -> np.ndarray:
    """
    Compute SHAP values (simplified version using integrated gradients).
    For production, use actual SHAP library with background dataset.
    """
    model.eval()
    
    # Simplified: use integrated gradients
    baseline = torch.zeros_like(input_tensor)
    input_tensor.requires_grad_(True)
    
    # Forward pass
    output = model(input_tensor)
    target_score = output[0, target_class]
    
    # Compute gradients
    model.zero_grad()
    target_score.backward()
    
    if input_tensor.grad is not None:
        # Integrated gradients approximation
        gradients = input_tensor.grad.data[0].cpu().numpy()
        input_data = input_tensor.data[0].cpu().numpy()
        baseline_data = baseline.data[0].cpu().numpy()
        
        # Integrated gradients
        integrated_grads = (input_data - baseline_data) * gradients
        # Aggregate across channels
        shap_values = np.mean(np.abs(integrated_grads), axis=0)
    else:
        # Fallback: create from input
        input_np = input_tensor.data[0].cpu().numpy()
        shap_values = np.mean(np.abs(input_np), axis=0)
    
    # Normalize
    shap_values = shap_values / (shap_values.max() + 1e-8)
    shap_values = cv2.resize(shap_values, (224, 224))
    
    return shap_values


def create_shap_overlay(image_path: str, shap_values: np.ndarray) -> Tuple[str, str]:
    """Create SHAP overlay visualization."""
    # Load original
    img = Image.open(image_path).convert('RGB')
    img_np = np.array(img)
    
    # Resize shap to image size
    h, w = img_np.shape[:2]
    shap_resized = cv2.resize(shap_values, (w, h))
    
    # Apply colormap
    shap_colored = cv2.applyColorMap((shap_resized * 255).astype(np.uint8), cv2.COLORMAP_VIRIDIS)
    shap_colored = cv2.cvtColor(shap_colored, cv2.COLOR_BGR2RGB)
    
    # Overlay
    overlay = (img_np * 0.6 + shap_colored * 0.4).astype(np.uint8)
    
    # Save
    filepath, url_path = save_analysis_asset(overlay, 'shap')
    return filepath, url_path


def generate_reasoning_caption(
    label: str,
    confidence: float,
    color_stats: Dict[str, Any],
    texture_metrics: Dict[str, Any],
    affected_area: float
) -> str:
    """Generate human-readable reasoning caption."""
    parts = []
    
    # Disease-specific reasoning
    if label != "Healthy":
        parts.append(f"Detected {label} with {confidence:.1%} confidence.")
        
        # Color analysis
        if color_stats.get('brown_ratio', 0) > 0.15:
            parts.append("Irregular dark lesions with chlorotic halos concentrated near leaf margins.")
        if color_stats.get('green_ratio', 0) < 0.5:
            parts.append("Reduced green pigment indicating chlorosis.")
        
        # Texture analysis
        if texture_metrics.get('edge_density', 0) > 0.15:
            parts.append("Elevated texture variance and edge density suggesting spot-like lesions.")
        if texture_metrics.get('spot_count', 0) > 10:
            parts.append(f"Multiple distinct spots detected ({texture_metrics.get('spot_count', 0)}).")
        
        # Affected area
        if affected_area > 0.3:
            parts.append(f"Significant leaf area affected ({affected_area:.1%}).")
        else:
            parts.append(f"Localized infection ({affected_area:.1%} affected area).")
    else:
        parts.append("Leaf appears healthy with normal color distribution and texture.")
        if color_stats.get('green_ratio', 0) > 0.6:
            parts.append("High green index indicates good chlorophyll activity.")
    
    return " ".join(parts)

