from datetime import datetime, timedelta
from threading import Thread, Event
import time

from flask import current_app

from models import db, SensorReading, IrrigationLog
from services.alerts import maybe_send_alert


class RepeatingThread(Thread):
    def __init__(self, interval_seconds: int, target):
        super().__init__(daemon=True)
        self.interval_seconds = interval_seconds
        self.target = target
        self._stop_event = Event()

    def run(self):
        while not self._stop_event.is_set():
            try:
                self.target()
            except Exception:
                # Avoid crashing background thread
                pass
            self._stop_event.wait(self.interval_seconds)

    def stop(self):
        self._stop_event.set()


_threads = []


def irrigation_check_job():
    with current_app.app_context():
        threshold = float(current_app.config['SENSOR_MOISTURE_THRESHOLD'])
        last = SensorReading.query.order_by(SensorReading.timestamp.desc()).first()
        if not last:
            return
        if last.moisture < threshold:
            log = IrrigationLog(duration=int(current_app.config['IRRIGATION_DURATION_SECONDS']), reason=f'Auto job: {last.moisture} < {threshold}')
            db.session.add(log)
            db.session.commit()
            maybe_send_alert(level='critical', message=f'Auto irrigation: low moisture {last.moisture}')


def init_scheduler(app):
    # Run simple in-process repeating job every 60s
    t = RepeatingThread(60, irrigation_check_job)
    t.start()
    _threads.append(t)


