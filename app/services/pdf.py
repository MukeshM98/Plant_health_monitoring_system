"""PDF report generation service."""
import os
import json
from datetime import datetime
from typing import Dict, Any, List, Optional
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import cm
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Image as RLImage,
    Table, TableStyle, PageBreak
)
from flask import current_app
from app.models import db, Report


def _ensure_dir(path: str):
    """Ensure directory exists."""
    os.makedirs(path, exist_ok=True)


def _make_title(text: str) -> Paragraph:
    """Create title paragraph."""
    styles = getSampleStyleSheet()
    style = ParagraphStyle(
        'TitleDark',
        parent=styles['Title'],
        textColor=colors.HexColor('#00eaff'),
        fontSize=24,
        spaceAfter=12
    )
    return Paragraph(text, style)


def _make_header(text: str) -> Paragraph:
    """Create header paragraph."""
    styles = getSampleStyleSheet()
    style = ParagraphStyle(
        'Header',
        parent=styles['Heading2'],
        textColor=colors.HexColor('#9fbcff'),
        fontSize=16,
        spaceAfter=8
    )
    return Paragraph(text, style)


def _make_body(text: str) -> Paragraph:
    """Create body paragraph."""
    styles = getSampleStyleSheet()
    style = ParagraphStyle(
        'Body',
        parent=styles['BodyText'],
        textColor=colors.HexColor('#cfd0ff'),
        fontSize=11,
        spaceAfter=6
    )
    return Paragraph(text, style)


def _image_if_exists(path: Optional[str], width: float = 12*cm) -> Optional[RLImage]:
    """Create reportlab Image if file exists."""
    if path and os.path.exists(path):
        try:
            img = RLImage(path)
            img._restrictSize(width, width*0.75)
            return img
        except Exception:
            return None
    return None


def generate_disease_report(
    disease_result: Dict[str, Any],
    image_path: str,
    foreign_id: Optional[int] = None
) -> str:
    """Generate PDF report for disease analysis."""
    reports_dir = os.path.join(current_app.static_folder, 'reports')
    _ensure_dir(reports_dir)
    
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    filename = f"disease_{timestamp}.pdf"
    out_path = os.path.join(reports_dir, filename)
    
    doc = SimpleDocTemplate(
        out_path,
        pagesize=A4,
        rightMargin=36,
        leftMargin=36,
        topMargin=36,
        bottomMargin=36
    )
    story = []
    
    # Header
    story.append(_make_title('AI-Powered Campus Plant Health Monitor'))
    story.append(_make_header('Disease Detection Analysis'))
    story.append(_make_body(f'Generated: {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}'))
    story.append(Spacer(1, 12))
    
    # Uploaded image
    thumb = _image_if_exists(image_path, width=14*cm)
    if thumb:
        story.append(_make_header('Uploaded Image'))
        story.append(thumb)
        story.append(Spacer(1, 12))
    
    # Summary
    story.append(_make_header('Summary'))
    story.append(_make_body(f"<b>Prediction:</b> {disease_result.get('prediction', 'Unknown')}"))
    story.append(_make_body(f"<b>Confidence:</b> {disease_result.get('confidence', 0):.1%}"))
    story.append(_make_body(f"<b>Affected Area:</b> {disease_result.get('affected_area_pct', 0):.1%}"))
    story.append(Spacer(1, 12))
    
    # Visual Evidence
    assets = disease_result.get('assets', {})
    if assets.get('overlay_gradcam'):
        story.append(_make_header('Grad-CAM Heatmap'))
        gradcam_path = os.path.join(current_app.static_folder, assets['overlay_gradcam'].lstrip('/static/'))
        img = _image_if_exists(gradcam_path, width=14*cm)
        if img:
            story.append(img)
            story.append(Spacer(1, 8))
    
    if assets.get('overlay_shap'):
        story.append(_make_header('SHAP Explanations'))
        shap_path = os.path.join(current_app.static_folder, assets['overlay_shap'].lstrip('/static/'))
        img = _image_if_exists(shap_path, width=14*cm)
        if img:
            story.append(img)
            story.append(Spacer(1, 8))
    
    # Color & Texture Metrics
    story.append(_make_header('Color & Texture Analysis'))
    color_stats = disease_result.get('color_stats', {})
    texture_metrics = disease_result.get('texture_metrics', {})
    
    table_data = [
        ['Metric', 'Value'],
        ['H Mean', f"{color_stats.get('h_mean', 0):.1f}"],
        ['S Mean', f"{color_stats.get('s_mean', 0):.3f}"],
        ['V Mean', f"{color_stats.get('v_mean', 0):.3f}"],
        ['Green Ratio', f"{color_stats.get('green_ratio', 0):.3f}"],
        ['Brown Ratio', f"{color_stats.get('brown_ratio', 0):.3f}"],
        ['LBP Uniformity', f"{texture_metrics.get('lbp_uniformity', 0):.3f}"],
        ['Edge Density', f"{texture_metrics.get('edge_density', 0):.3f}"],
        ['Spot Count', f"{texture_metrics.get('spot_count', 0)}"],
    ]
    
    table = Table(table_data, colWidths=[6*cm, 4*cm])
    table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#0B0F1A')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.HexColor('#00eaff')),
        ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, 0), 11),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
        ('BACKGROUND', (0, 1), (-1, -1), colors.HexColor('#0F1423')),
        ('TEXTCOLOR', (0, 1), (-1, -1), colors.HexColor('#cfd0ff')),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#1E2A4A')),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.HexColor('#0F1423'), colors.HexColor('#151A2A')]),
    ]))
    story.append(table)
    story.append(Spacer(1, 12))
    
    # Reasoning
    explanations = disease_result.get('explanations', {})
    reasoning = explanations.get('reasoning', 'No reasoning available.')
    story.append(_make_header('Analytical Reasoning'))
    story.append(_make_body(reasoning))
    story.append(Spacer(1, 12))
    
    # Top Alternatives
    top_alt = explanations.get('top_alt_classes', [])
    if top_alt:
        story.append(_make_header('Alternative Classifications'))
        for alt in top_alt[:3]:
            story.append(_make_body(f"• {alt.get('label', 'Unknown')}: {alt.get('prob', 0):.1%}"))
        story.append(Spacer(1, 12))
    
    # Recommendations
    story.append(_make_header('Recommendations'))
    if disease_result.get('confidence', 0) > 0.85:
        story.append(_make_body("High confidence disease detection. Immediate action recommended."))
        story.append(_make_body("• Isolate affected plants if possible"))
        story.append(_make_body("• Apply appropriate treatment based on disease type"))
        story.append(_make_body("• Monitor closely for spread"))
    elif disease_result.get('affected_area_pct', 0) > 0.3:
        story.append(_make_body("Significant affected area detected. Monitoring recommended."))
    else:
        story.append(_make_body("Minor symptoms detected. Continue regular monitoring."))
    
    # Footer
    story.append(Spacer(1, 20))
    story.append(_make_body('Auto-generated by AI-Powered Campus Plant Health Monitor'))
    story.append(_make_body('Batch 03 – Dept. of AI, Guided by Mr. R. Roshan Joshua'))
    
    doc.build(story)
    
    # Save to database
    report = Report(
        module='disease',
        path=f"/static/reports/{filename}",
        foreign_id=foreign_id
    )
    db.session.add(report)
    db.session.commit()
    
    return f"/static/reports/{filename}"


def generate_spectral_report(
    spectral_result: Dict[str, Any],
    image_path: str,
    foreign_id: Optional[int] = None
) -> str:
    """Generate PDF report for spectral NDVI analysis."""
    reports_dir = os.path.join(current_app.static_folder, 'reports')
    _ensure_dir(reports_dir)
    
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    filename = f"spectral_{timestamp}.pdf"
    out_path = os.path.join(reports_dir, filename)
    
    doc = SimpleDocTemplate(
        out_path,
        pagesize=A4,
        rightMargin=36,
        leftMargin=36,
        topMargin=36,
        bottomMargin=36
    )
    story = []
    
    # Header
    story.append(_make_title('AI-Powered Campus Plant Health Monitor'))
    story.append(_make_header('Spectral NDVI Analysis'))
    story.append(_make_body(f'Generated: {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}'))
    story.append(Spacer(1, 12))
    
    # Uploaded image
    thumb = _image_if_exists(image_path, width=14*cm)
    if thumb:
        story.append(_make_header('Uploaded Image'))
        story.append(thumb)
        story.append(Spacer(1, 12))
    
    # Summary
    story.append(_make_header('Summary'))
    story.append(_make_body(f"<b>Average NDVI:</b> {spectral_result.get('avg_ndvi', 0):.3f}"))
    story.append(_make_body(f"<b>Classification:</b> {spectral_result.get('classification', 'Unknown')}"))
    story.append(Spacer(1, 12))
    
    # NDVI Statistics
    ndvi_stats = spectral_result.get('ndvi_stats', {})
    story.append(_make_header('NDVI Statistics'))
    table_data = [
        ['Statistic', 'Value'],
        ['Mean', f"{ndvi_stats.get('mean', 0):.3f}"],
        ['Median', f"{ndvi_stats.get('median', 0):.3f}"],
        ['P10', f"{ndvi_stats.get('p10', 0):.3f}"],
        ['P50', f"{ndvi_stats.get('p50', 0):.3f}"],
        ['P90', f"{ndvi_stats.get('p90', 0):.3f}"],
        ['Std Dev', f"{ndvi_stats.get('std', 0):.3f}"],
    ]
    
    table = Table(table_data, colWidths=[6*cm, 4*cm])
    table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#0B0F1A')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.HexColor('#00eaff')),
        ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, 0), 11),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
        ('BACKGROUND', (0, 1), (-1, -1), colors.HexColor('#0F1423')),
        ('TEXTCOLOR', (0, 1), (-1, -1), colors.HexColor('#cfd0ff')),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#1E2A4A')),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.HexColor('#0F1423'), colors.HexColor('#151A2A')]),
    ]))
    story.append(table)
    story.append(Spacer(1, 12))
    
    # Area Breakdown
    area_breakdown = spectral_result.get('area_breakdown', {})
    story.append(_make_header('Area Breakdown'))
    story.append(_make_body(f"Healthy: {area_breakdown.get('healthy', 0):.1%}"))
    story.append(_make_body(f"Moderate: {area_breakdown.get('moderate', 0):.1%}"))
    story.append(_make_body(f"Stressed: {area_breakdown.get('stressed', 0):.1%}"))
    story.append(Spacer(1, 12))
    
    # Visual Evidence
    assets = spectral_result.get('assets', {})
    if assets.get('ndvi_heatmap'):
        story.append(_make_header('NDVI Heatmap'))
        heatmap_path = os.path.join(current_app.static_folder, assets['ndvi_heatmap'].lstrip('/static/'))
        img = _image_if_exists(heatmap_path, width=14*cm)
        if img:
            story.append(img)
            story.append(Spacer(1, 8))
    
    if assets.get('ndvi_hist'):
        story.append(_make_header('NDVI Histogram'))
        hist_path = os.path.join(current_app.static_folder, assets['ndvi_hist'].lstrip('/static/'))
        img = _image_if_exists(hist_path, width=14*cm)
        if img:
            story.append(img)
            story.append(Spacer(1, 8))
    
    if assets.get('ndvi_pie'):
        story.append(_make_header('Area Distribution'))
        pie_path = os.path.join(current_app.static_folder, assets['ndvi_pie'].lstrip('/static/'))
        img = _image_if_exists(pie_path, width=12*cm)
        if img:
            story.append(img)
            story.append(Spacer(1, 8))
    
    # Reasoning
    explanations = spectral_result.get('explanations', {})
    reasoning = explanations.get('reasoning', 'No reasoning available.')
    story.append(_make_header('Analytical Reasoning'))
    story.append(_make_body(reasoning))
    story.append(Spacer(1, 12))
    
    # Recommendations
    story.append(_make_header('Recommendations'))
    classification = spectral_result.get('classification', '')
    if classification == 'Stressed':
        story.append(_make_body("Significant vegetation stress detected. Immediate intervention recommended."))
        story.append(_make_body("• Check irrigation and water supply"))
        story.append(_make_body("• Assess nutrient levels and apply fertilizer if needed"))
        story.append(_make_body("• Monitor for pest or disease presence"))
    elif classification == 'Moderate':
        story.append(_make_body("Moderate stress levels detected. Enhanced monitoring recommended."))
    else:
        story.append(_make_body("Vegetation appears healthy. Continue regular maintenance."))
    
    # Footer
    story.append(Spacer(1, 20))
    story.append(_make_body('Auto-generated by AI-Powered Campus Plant Health Monitor'))
    story.append(_make_body('Batch 03 – Dept. of AI, Guided by Mr. R. Roshan Joshua'))
    
    doc.build(story)
    
    # Save to database
    report = Report(
        module='spectral',
        path=f"/static/reports/{filename}",
        foreign_id=foreign_id
    )
    db.session.add(report)
    db.session.commit()
    
    return f"/static/reports/{filename}"

