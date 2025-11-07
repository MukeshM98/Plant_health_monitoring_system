import os
import uuid
from typing import Tuple

import numpy as np
from PIL import Image
from flask import current_app


def unique_filename(prefix: str, ext: str = 'png') -> str:
    return f"{prefix}_{uuid.uuid4().hex}.{ext}"


def save_numpy_image(img: np.ndarray, prefix: str = 'img') -> Tuple[str, str]:
    # img can be HxW (L) or HxWx3 (RGB), uint8
    if img.dtype != np.uint8:
        img = np.clip(img, 0, 255).astype('uint8')
    pil_mode = 'L' if img.ndim == 2 else 'RGB'
    im = Image.fromarray(img, mode=pil_mode)
    upload_dir = current_app.config['UPLOAD_FOLDER']
    os.makedirs(upload_dir, exist_ok=True)
    fname = unique_filename(prefix)
    path = os.path.join(upload_dir, fname)
    im.save(path)
    return path, f"/uploads/{fname}"


