"""File storage utilities."""
import os
import uuid
from pathlib import Path
from flask import current_app
from werkzeug.utils import secure_filename


def save_uploaded_file(file, subfolder: str = 'uploads') -> tuple[str, str]:
    """
    Save uploaded file with UUID filename.
    Returns: (saved_path, url_path)
    """
    # Generate UUID filename
    ext = file.filename.rsplit('.', 1)[1].lower() if '.' in file.filename else 'jpg'
    unique_filename = f"{uuid.uuid4().hex}.{ext}"
    
    # Create subfolder in uploads
    upload_dir = os.path.join(current_app.config['UPLOAD_FOLDER'], subfolder)
    os.makedirs(upload_dir, exist_ok=True)
    
    # Save file
    filepath = os.path.join(upload_dir, unique_filename)
    file.save(filepath)
    
    # Generate URL path
    url_path = f"/static/img/{subfolder}/{unique_filename}"
    
    return filepath, url_path


def save_analysis_asset(image_array, prefix: str = 'analysis', subfolder: str = 'reports') -> tuple[str, str]:
    """
    Save analysis visualization (numpy array or PIL Image).
    Returns: (saved_path, url_path)
    """
    from PIL import Image
    import numpy as np
    
    # Convert to PIL if numpy
    if isinstance(image_array, np.ndarray):
        if image_array.dtype != np.uint8:
            image_array = (image_array * 255).astype(np.uint8)
        if len(image_array.shape) == 3 and image_array.shape[2] == 3:
            img = Image.fromarray(image_array, 'RGB')
        else:
            img = Image.fromarray(image_array)
    else:
        img = image_array
    
    # Generate filename
    unique_filename = f"{prefix}_{uuid.uuid4().hex[:16]}.png"
    
    # Save
    save_dir = os.path.join(current_app.static_folder, subfolder)
    os.makedirs(save_dir, exist_ok=True)
    
    filepath = os.path.join(save_dir, unique_filename)
    img.save(filepath)
    
    # Generate URL
    url_path = f"/static/{subfolder}/{unique_filename}"
    
    return filepath, url_path


def get_file_url(filepath: str) -> str:
    """Convert absolute filepath to URL path."""
    static_folder = current_app.static_folder
    if filepath.startswith(static_folder):
        rel_path = os.path.relpath(filepath, static_folder)
        return f"/static/{rel_path.replace(os.sep, '/')}"
    return ""

