from PyQt5.QtCore import QThread, pyqtSignal, QTimer
from typing import Dict, Any
from datetime import datetime

from server.adms_server import ADMSServer
from database.manager import DatabaseManager
from utils.logger import get_logger


class MonitorWorker(QThread):
    """
    Background worker for live monitoring of device events.
    Runs continuously and emits signals for new data.
    """
    event_detected = pyqtSignal(dict)  # event data
    device_status_changed = pyqtSignal(str, str)  # device_id, status
    log_received = pyqtSignal(dict)  # log entry

    def __init__(self, db_manager: DatabaseManager = None):
        super().__init__()
        self.db = db_manager
        self.logger = get_logger()
        self.running = False
        self.server = None

        # Event history for filtering
        self.event_buffer = []
        self.max_events = 1000

    def set_server(self, server: ADMSServer):
        """Set reference to ADMS server"""
        self.server = server

    def run(self):
        """Main monitoring loop"""
        self.running = True
        self.logger.info("Monitor worker started")

        # This is a simple monitor that relies on server callbacks
        # In a full implementation, would also poll for missed events

        while self.running:
            self.msleep(1000)  # Sleep to prevent CPU hog

        self.logger.info("Monitor worker stopped")

    def stop(self):
        """Stop monitoring"""
        self.running = False

    def add_event(self, device_id: str, event_type: str, data: Dict[str, Any]):
        """Add event to monitoring buffer"""
        event = {
            'timestamp': datetime.now().isoformat(),
            'device_id': device_id,
            'event_type': event_type,
            'data': data
        }

        self.event_buffer.append(event)

        # Trim buffer
        if len(self.event_buffer) > self.max_events:
            self.event_buffer = self.event_buffer[-self.max_events:]

        # Emit signals
        self.event_detected.emit(event)

        # If it's a log, emit separately
        if event_type == 'attendance':
            log_entry = {
                'device_id': device_id,
                'employee_id': data.get('uid', 'unknown'),
                'timestamp': data.get('timestamp'),
                'received_at': datetime.now().isoformat()
            }
            self.log_received.emit(log_entry)

    def get_recent_events(self, count: int = 100) -> list:
        """Get recent events from buffer"""
        return self.event_buffer[-count:]

    def get_events_by_type(self, event_type: str) -> list:
        """Get events filtered by type"""
        return [e for e in self.event_buffer if e['event_type'] == event_type]

    def clear_events(self):
        """Clear event buffer"""
        self.event_buffer.clear()
