# AI-Powered Campus Plant Health Monitor

A production-ready Flask web application for monitoring and analyzing plant health using AI, computer vision, spectral analysis, and IoT sensors.

## Features

- **Disease Detection**: AI-powered classification of plant diseases from leaf images with explainability (Grad-CAM, SHAP)
- **Spectral NDVI Analysis**: Vegetation stress detection from drone/satellite imagery
- **IoT Integration**: Real-time sensor data (moisture, temperature, humidity, light)
- **Zone Health Scoring**: Multi-factor fusion combining disease risk, NDVI stress, and environmental deviations
- **Automated Reports**: PDF generation with visualizations and recommendations
- **Stunning UI**: Neon-themed, glassmorphism design with real-time charts and maps

## Tech Stack

- **Backend**: Flask, SQLAlchemy, Flask-RESTful
- **ML**: PyTorch, OpenCV, scikit-image, SHAP
- **Frontend**: TailwindCSS, Plotly.js, Leaflet.js
- **Reports**: ReportLab
- **Database**: SQLite (dev) / MySQL/PostgreSQL (prod)

## Quick Start

### 1. Install Dependencies

```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -r requirements.txt
```

### 2. Setup Environment

Create a `.env` file:

```env
SECRET_KEY=your-secret-key
DATABASE_URL=sqlite:///db/app.db
UPLOAD_FOLDER=static/img/uploads
MODEL_PATH=models/plant_model.pt
LABELMAP_PATH=models/labelmap.json
```

### 3. Initialize Database

```bash
python -c "from app import create_app; app = create_app(); app.app_context().push()"
```

### 4. (Optional) Train Model

```bash
python scripts/train_model.py --data-dir data/raw --epochs 20
```

### 5. Seed Demo Data

```bash
python scripts/seed_demo_data.py
```

### 6. Run Application

```bash
python app.py
```

Or with Gunicorn:

```bash
gunicorn --bind 0.0.0.0:5000 --workers 4 "app:create_app()"
```

The application will be available at `http://localhost:5000`

## Docker Deployment

```bash
docker-compose up -d
```

## API Endpoints

### Disease Detection
- `POST /api/predict` - Upload leaf image for disease analysis

### Spectral Analysis
- `POST /api/spectral/analyze` - Upload image for NDVI analysis

### IoT Data
- `POST /api/iot/update` - Update IoT sensor readings
- `GET /api/iot/latest?zone_id=...` - Get latest reading for zone

### Zone Health
- `GET /api/fusion/zone_score?zone_id=...` - Get zone health score
- `POST /api/fusion/apply_to_zone` - Attach analysis to zone

### Reports
- `GET /api/reports/list` - List all generated reports

### Alerts
- `GET /api/alerts` - Get recent alerts

## Project Structure

```
app/
  __init__.py          # Flask app factory
  config.py            # Configuration
  models/              # Database models
  routes/              # API and UI routes
  services/            # Business logic (ML, NDVI, fusion, PDF, etc.)
models/                # Trained models and labelmap
static/                # Static assets (CSS, JS, images, reports)
templates/             # Jinja2 templates
scripts/                # Training and utility scripts
data/                  # Dataset directories
tests/                 # Test files
```

## Testing

```bash
pytest tests/ --cov=app
```

## Development

Format code:
```bash
black app/
isort app/
flake8 app/
```

## License

© 2025 Batch 03 – Dept. of AI, Guided by Mr. R. Roshan Joshua
