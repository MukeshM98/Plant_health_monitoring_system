"""Input validation utilities."""
import os
from werkzeug.utils import secure_filename
from flask import current_app
from PIL import Image
import piexif


def allowed_file(filename: str) -> bool:
    """Check if file extension is allowed."""
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in current_app.config['ALLOWED_EXTENSIONS']


def validate_image_file(file) -> tuple[bool, str]:
    """Validate uploaded image file."""
    if not file or file.filename == '':
        return False, "No file selected"
    
    if not allowed_file(file.filename):
        return False, f"Invalid file type. Allowed: {', '.join(current_app.config['ALLOWED_EXTENSIONS'])}"
    
    # Check file size
    file.seek(0, os.SEEK_END)
    size = file.tell()
    file.seek(0)
    
    if size > current_app.config['MAX_CONTENT_LENGTH']:
        return False, f"File too large. Max size: {current_app.config['MAX_CONTENT_LENGTH'] / 1024 / 1024}MB"
    
    # Validate it's actually an image
    try:
        img = Image.open(file)
        img.verify()
        file.seek(0)
    except Exception as e:
        return False, f"Invalid image file: {str(e)}"
    
    return True, ""


def strip_exif(image_path: str) -> str:
    """Remove EXIF data from image."""
    try:
        img = Image.open(image_path)
        # Remove EXIF
        data = list(img.getdata())
        image_without_exif = Image.new(img.mode, img.size)
        image_without_exif.putdata(data)
        image_without_exif.save(image_path)
        return image_path
    except Exception:
        return image_path  # Return original if stripping fails


def validate_zone_id(zone_id: str) -> bool:
    """Validate zone ID format."""
    if not zone_id or len(zone_id) > 64:
        return False
    # Allow alphanumeric, dash, underscore
    return all(c.isalnum() or c in '-_' for c in zone_id)


def validate_iot_data(data: dict) -> tuple[bool, str]:
    """Validate IoT sensor data."""
    required = ['moisture', 'temperature', 'humidity', 'light']
    for key in required:
        if key not in data:
            return False, f"Missing required field: {key}"
        try:
            value = float(data[key])
            if value < 0 or value > 1000:
                return False, f"Invalid {key} value: {value}"
        except (ValueError, TypeError):
            return False, f"Invalid {key} value: {data[key]}"
    return True, ""

