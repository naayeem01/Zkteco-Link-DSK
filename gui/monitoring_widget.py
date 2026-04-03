from PyQt5.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QTextEdit,
                             QPushButton, QComboBox, QLabel, QCheckBox)
from PyQt5.QtCore import Qt, QTimer
from PyQt5.QtGui import QColor, QTextCharFormat

from workers.monitor_worker import MonitorWorker
from utils.logger import get_logger


class MonitoringWidget(QWidget):
    """Live monitoring of device events"""

    def __init__(self):
        super().__init__()
        self.logger = get_logger()
        self.monitor_worker = None

        self.setup_ui()

        # Auto-scroll timer
        self.scroll_timer = QTimer()
        self.scroll_timer.timeout.connect(self._check_scroll)
        self.auto_scroll = True

    def set_monitor_worker(self, worker: MonitorWorker):
        """Set monitor worker reference"""
        self.monitor_worker = worker
        if worker:
            worker.event_detected.connect(self.add_event)
            worker.log_received.connect(self.add_log)
            worker.start()

    def setup_ui(self):
        layout = QVBoxLayout(self)

        # Controls
        ctrl_layout = QHBoxLayout()

        self.btn_pause = QPushButton("Pause")
        self.btn_clear = QPushButton("Clear")
        self.cb_autoscroll = QCheckBox("Auto-scroll")
        self.cb_autoscroll.setChecked(True)

        self.cb_filter = QComboBox()
        self.cb_filter.addItems(["All Events", "Attendance", "Employee", "Heartbeat", "Error"])
        self.cb_filter.setCurrentText("All Events")

        ctrl_layout.addWidget(self.btn_pause)
        ctrl_layout.addWidget(self.btn_clear)
        ctrl_layout.addWidget(self.cb_autoscroll)
        ctrl_layout.addWidget(QLabel("Filter:"))
        ctrl_layout.addWidget(self.cb_filter)
        ctrl_layout.addStretch()

        layout.addLayout(ctrl_layout)

        # Event display
        self.event_display = QTextEdit()
        self.event_display.setReadOnly(True)
        self.event_display.setLineWrapMode(QTextEdit.NoWrap)
        layout.addWidget(self.event_display)

        # Connect signals
        self.btn_pause.clicked.connect(self.toggle_pause)
        self.btn_clear.clicked.connect(self.clear_events)
        self.cb_autoscroll.toggled.connect(self.set_auto_scroll)
        self.cb_filter.currentTextChanged.connect(self.apply_filter)

        self.is_paused = False
        self.events = []

    def add_event(self, event: dict):
        """Add event to display"""
        if self.is_paused:
            return

        event_type = event.get('event_type', 'unknown')
        filter_type = self.cb_filter.currentText()
        if filter_type != "All Events" and filter_type != event_type:
            return

        self.events.append(event)
        self._render_event(event)

    def add_log(self, log: dict):
        """Add log entry (alias for add_event)"""
        pass  # Handled via add_event

    def _render_event(self, event: dict):
        """Render event to text display"""
        timestamp = event.get('timestamp', '')
        device_id = event.get('device_id', 'unknown')
        event_type = event.get('event_type', 'unknown')
        data = event.get('data', {})

        # Color coding
        color_map = {
            'attendance': '#4CAF50',
            'employee': '#2196F3',
            'heartbeat': '#FF9800',
            'error': '#F44336',
            'unknown': '#9E9E9E'
        }
        color = color_map.get(event_type, '#9E9E9E')

        # Format line
        if event_type == 'attendance':
            uid = data.get('uid', 'unknown')
            timestamp_str = str(data.get('timestamp', ''))
            line = f"[{timestamp}] Device: {device_id} | ATTENDANCE | UID: {uid} | Time: {timestamp_str}\n"
        elif event_type == 'employee':
            uid = data.get('uid', 'unknown')
            name = data.get('name', '')
            line = f"[{timestamp}] Device: {device_id} | EMPLOYEE | UID: {uid} | Name: {name}\n"
        elif event_type == 'heartbeat':
            line = f"[{timestamp}] Device: {device_id} | HEARTBEAT | Device info received\n"
        else:
            line = f"[{timestamp}] Device: {device_id} | {event_type.upper()} | Data: {data}\n"

        # Append with color
        cursor = self.event_display.textCursor()
        cursor.movePosition(cursor.End)

        format = QTextCharFormat()
        format.setForeground(QColor(color))
        cursor.insertText(line, format)

        # Limit lines
        max_lines = 10000
        if self.event_display.document().lineCount() > max_lines:
            cursor.select(cursor.Document)
            cursor.deleteChar()

    def toggle_pause(self):
        """Pause/resume event display"""
        self.is_paused = not self.is_paused
        self.btn_pause.setText("Resume" if self.is_paused else "Pause")

    def clear_events(self):
        """Clear all events"""
        self.event_display.clear()
        self.events.clear()

    def set_auto_scroll(self, enabled: bool):
        """Set auto-scroll"""
        self.auto_scroll = enabled

    def _check_scroll(self):
        """Check if should auto-scroll"""
        if self.auto_scroll:
            scrollbar = self.event_display.verticalScrollBar()
            scrollbar.setValue(scrollbar.maximum())

    def apply_filter(self):
        """Apply filter to event display"""
        pass  # Would need to rebuild display based on filter
        # For now, just affects new events

from PyQt5.QtWidgets import QLabel
