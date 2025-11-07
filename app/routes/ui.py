"""UI page routes."""
from flask import Blueprint, render_template

ui_bp = Blueprint('ui', __name__)


@ui_bp.route('/')
def dashboard():
    """Dashboard page."""
    return render_template('dashboard.html')


@ui_bp.route('/disease')
def disease():
    """Disease analysis page."""
    return render_template('disease.html')


@ui_bp.route('/spectral')
def spectral():
    """Spectral analysis page."""
    return render_template('spectral.html')


@ui_bp.route('/zones')
def zones():
    """Zone map page."""
    return render_template('zone_map.html')


@ui_bp.route('/reports')
def reports():
    """Reports page."""
    return render_template('reports.html')


@ui_bp.route('/about')
def about():
    """About page."""
    return render_template('about.html')

