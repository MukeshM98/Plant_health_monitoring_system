"""Flask application factory."""
import os
from flask import Flask
from dotenv import load_dotenv

load_dotenv()


def create_app(config_name: str = 'default') -> Flask:
    """Create and configure Flask app."""
    app = Flask(__name__, template_folder='../templates', static_folder='../static')
    
    # Load configuration
    from app.config import Config
    app.config.from_object(Config)
    
    # Initialize extensions
    from app.models import db
    db.init_app(app)
    
    from flask_migrate import Migrate
    migrate = Migrate(app, db)
    
    # Ensure directories exist
    os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
    os.makedirs(os.path.join(app.static_folder, 'reports'), exist_ok=True)
    os.makedirs(os.path.join(app.static_folder, 'img', 'uploads'), exist_ok=True)
    
    # Register blueprints
    from app.routes.ui import ui_bp
    from app.routes.api_images import api_images_bp
    from app.routes.api_spectral import api_spectral_bp
    from app.routes.api_iot import api_iot_bp
    from app.routes.api_reports import api_reports_bp
    from app.routes.api_fusion import api_fusion_bp
    from app.routes.api_alerts import api_alerts_bp
    
    app.register_blueprint(ui_bp)
    app.register_blueprint(api_images_bp, url_prefix='/api')
    app.register_blueprint(api_spectral_bp, url_prefix='/api/spectral')
    app.register_blueprint(api_iot_bp, url_prefix='/api/iot')
    app.register_blueprint(api_reports_bp, url_prefix='/api/reports')
    app.register_blueprint(api_fusion_bp, url_prefix='/api/fusion')
    app.register_blueprint(api_alerts_bp, url_prefix='/api')
    
    # Create tables
    with app.app_context():
        db.create_all()
    
    return app

