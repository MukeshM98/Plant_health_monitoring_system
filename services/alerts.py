import smtplib
from email.mime.text import MIMEText
from typing import Optional

from flask import current_app

from models import db, AlertLog


def log_alert(level: str, message: str):
    db.session.add(AlertLog(level=level, message=message))
    db.session.commit()


def send_email(subject: str, body: str):
    server = current_app.config.get('SMTP_SERVER')
    user = current_app.config.get('SMTP_USER')
    password = current_app.config.get('SMTP_PASS')
    to_list = [x.strip() for x in current_app.config.get('ALERT_EMAILS', '').split(',') if x.strip()]
    if not (server and user and password and to_list):
        return False
    msg = MIMEText(body)
    msg['Subject'] = subject
    msg['From'] = user
    msg['To'] = ', '.join(to_list)
    try:
        with smtplib.SMTP(server, current_app.config.get('SMTP_PORT', 587)) as smtp:
            smtp.starttls()
            smtp.login(user, password)
            smtp.sendmail(user, to_list, msg.as_string())
        return True
    except Exception:
        return False


def maybe_send_alert(level: str, message: str):
    log_alert(level, message)
    send_email(subject=f"Plant Monitor Alert: {level}", body=message)


