"""ML training service (wrapper for training script)."""
# This module provides programmatic access to training functionality
# The actual training is done via scripts/train_model.py
# This is a placeholder for future programmatic training API

from pathlib import Path


def train_model_from_path(data_dir: str, model_path: str, labelmap_path: str, **kwargs):
    """
    Train model programmatically.
    This is a wrapper that calls the training script.
    """
    import subprocess
    import sys
    
    script_path = Path(__file__).parent.parent.parent / 'scripts' / 'train_model.py'
    
    cmd = [
        sys.executable,
        str(script_path),
        '--data-dir', data_dir,
        '--model-path', model_path,
        '--labelmap-path', labelmap_path
    ]
    
    for key, value in kwargs.items():
        cmd.extend([f'--{key.replace("_", "-")}', str(value)])
    
    result = subprocess.run(cmd, capture_output=True, text=True)
    return result.returncode == 0

