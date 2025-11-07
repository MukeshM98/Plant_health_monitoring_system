"""Main application entry point."""
import os
from datetime import datetime
from flask import jsonify, send_from_directory

# Try new app structure first, fallback to old
try:
    from app import create_app
except ImportError:
    # Fallback to old structure
    from dotenv import load_dotenv
    from flask import Flask, render_template
    from flask_migrate import Migrate
    from models import db
    
    load_dotenv()
    
    def create_app():
        app = Flask(__name__, template_folder="templates", static_folder="static")
        app.config.from_object('config.Config')
        db.init_app(app)
        with app.app_context():
            db.create_all()
        Migrate(app, db)
        return app


if __name__ == '__main__':
    app = create_app()
    
    # Health check
    @app.route('/healthz')
    def healthz():
        return jsonify(status='ok', time=datetime.utcnow().isoformat())
    
    # Serve static files
    @app.route('/static/<path:filename>')
    def static_files(filename):
        return send_from_directory(app.static_folder, filename)
    
    app.run(host='0.0.0.0', port=int(os.getenv('PORT', '5000')), debug=True)


