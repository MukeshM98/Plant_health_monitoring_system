"""Alert and notification services."""
from datetime import datetime
from flask import current_app
from app.models import db, AlertLog


def log_alert(level: str, message: str, zone_id: str = None):
    """Log an alert to database."""
    alert = AlertLog(level=level, message=message, zone_id=zone_id)
    db.session.add(alert)
    db.session.commit()
    
    # Also print to console for demo
    print(f"[ALERT {level.upper()}] {message}" + (f" (Zone: {zone_id})" if zone_id else ""))


def check_disease_alerts(confidence: float, affected_area: float, zone_id: str = None):
    """Check if disease detection triggers alerts."""
    config = current_app.config
    
    if confidence >= config['DISEASE_CONFIDENCE_THRESHOLD']:
        log_alert(
            'critical',
            f"High confidence disease detected: {confidence:.1%} (threshold: {config['DISEASE_CONFIDENCE_THRESHOLD']:.1%})",
            zone_id
        )
    
    if affected_area >= config['AFFECTED_AREA_THRESHOLD']:
        log_alert(
            'critical',
            f"Large affected area detected: {affected_area:.1%} (threshold: {config['AFFECTED_AREA_THRESHOLD']:.1%})",
            zone_id
        )


def check_ndvi_alerts(avg_ndvi: float, stressed_area: float, zone_id: str = None):
    """Check if NDVI analysis triggers alerts."""
    config = current_app.config
    
    if avg_ndvi < config['NDVI_STRESSED_THRESHOLD']:
        log_alert(
            'critical',
            f"Low NDVI detected: {avg_ndvi:.3f} (threshold: {config['NDVI_STRESSED_THRESHOLD']})",
            zone_id
        )
    
    if stressed_area >= config['NDVI_STRESSED_AREA_THRESHOLD']:
        log_alert(
            'warning',
            f"Large stressed area: {stressed_area:.1%} (threshold: {config['NDVI_STRESSED_AREA_THRESHOLD']:.1%})",
            zone_id
        )


def check_iot_alerts(moisture: float, temperature: float, humidity: float, light: float, zone_id: str = None):
    """Check if IoT readings trigger alerts."""
    config = current_app.config
    
    if moisture < config['MOISTURE_OPTIMAL_MIN']:
        log_alert(
            'warning',
            f"Low moisture: {moisture:.1f}% (optimal: {config['MOISTURE_OPTIMAL_MIN']}-{config['MOISTURE_OPTIMAL_MAX']}%)",
            zone_id
        )
    elif moisture > config['MOISTURE_OPTIMAL_MAX']:
        log_alert(
            'info',
            f"High moisture: {moisture:.1f}% (optimal: {config['MOISTURE_OPTIMAL_MIN']}-{config['MOISTURE_OPTIMAL_MAX']}%)",
            zone_id
        )
    
    if temperature < config['TEMPERATURE_OPTIMAL_MIN']:
        log_alert(
            'warning',
            f"Low temperature: {temperature:.1f}°C (optimal: {config['TEMPERATURE_OPTIMAL_MIN']}-{config['TEMPERATURE_OPTIMAL_MAX']}°C)",
            zone_id
        )
    elif temperature > config['TEMPERATURE_OPTIMAL_MAX']:
        log_alert(
            'warning',
            f"High temperature: {temperature:.1f}°C (optimal: {config['TEMPERATURE_OPTIMAL_MIN']}-{config['TEMPERATURE_OPTIMAL_MAX']}°C)",
            zone_id
        )
    
    if humidity < config['HUMIDITY_OPTIMAL_MIN']:
        log_alert(
            'info',
            f"Low humidity: {humidity:.1f}% (optimal: {config['HUMIDITY_OPTIMAL_MIN']}-{config['HUMIDITY_OPTIMAL_MAX']}%)",
            zone_id
        )
    
    if light < config['LIGHT_OPTIMAL_MIN']:
        log_alert(
            'info',
            f"Low light: {light:.1f} lux (optimal: {config['LIGHT_OPTIMAL_MIN']}-{config['LIGHT_OPTIMAL_MAX']} lux)",
            zone_id
        )


def send_email_alert(subject: str, body: str, recipients: list = None):
    """Send email alert (stub for demo)."""
    recipients = recipients or current_app.config.get('ALERT_EMAILS', [])
    if not recipients:
        print(f"[EMAIL STUB] To: {recipients}\nSubject: {subject}\n{body}")
        return
    
    # TODO: Implement actual email sending
    print(f"[EMAIL] Would send to {recipients}: {subject}")


def send_sms_alert(message: str, phone: str = None):
    """Send SMS alert (stub for demo)."""
    phone = phone or current_app.config.get('TWILIO_TO', '')
    if not phone:
        print(f"[SMS STUB] {message}")
        return
    
    # TODO: Implement actual SMS sending
    print(f"[SMS] Would send to {phone}: {message}")

