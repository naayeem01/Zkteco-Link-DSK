from PyQt5.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QTableWidget,
                             QTableWidgetItem, QHeaderView, QPushButton,
                             QDateEdit, QComboBox, QMessageBox, QGroupBox,
                             QLabel, QLineEdit)
from PyQt5.QtCore import Qt, QDate, QTimer
from datetime import datetime, timedelta

from database.manager import DatabaseManager
from utils.logger import get_logger


class AttendanceWidget(QWidget):
    """Attendance logs viewer and export"""

    def __init__(self, db_manager: DatabaseManager):
        super().__init__()
        self.db = db_manager
        self.logger = get_logger()

        self.setup_ui()
        self.refresh()

        # Auto refresh when active
        self.timer = QTimer()
        self.timer.timeout.connect(self.refresh)

    def setup_ui(self):
        layout = QVBoxLayout(self)

        # Filters
        filter_group = QGroupBox("Filters")
        filter_layout = QHBoxLayout(filter_group)

        filter_layout.addWidget(QLabel("From:"))
        self.date_from = QDateEdit()
        self.date_from.setDate(QDate.currentDate().addDays(-7))
        self.date_from.setCalendarPopup(True)
        filter_layout.addWidget(self.date_from)

        filter_layout.addWidget(QLabel("To:"))
        self.date_to = QDateEdit()
        self.date_to.setDate(QDate.currentDate())
        self.date_to.setCalendarPopup(True)
        filter_layout.addWidget(self.date_to)

        self.device_filter = QComboBox()
        self.device_filter.addItem("All Devices")
        filter_layout.addWidget(QLabel("Device:"))
        filter_layout.addWidget(self.device_filter)

        self.employee_filter = QLineEdit()
        self.employee_filter.setPlaceholderText("Employee ID...")
        filter_layout.addWidget(QLabel("Employee:"))
        filter_layout.addWidget(self.employee_filter)

        self.btn_apply = QPushButton("Apply")
        self.btn_export = QPushButton("Export CSV")
        self.btn_export_excel = QPushButton("Export Excel")

        self.btn_apply.clicked.connect(self.refresh)
        self.btn_export.clicked.connect(self.export_csv)
        self.btn_export_excel.clicked.connect(self.export_excel)

        filter_layout.addSpacing(20)
        filter_layout.addWidget(self.btn_apply)
        filter_layout.addWidget(self.btn_export)
        filter_layout.addWidget(self.btn_export_excel)
        filter_layout.addStretch()

        layout.addWidget(filter_group)

        # Logs table
        self.table = QTableWidget()
        self.table.setColumnCount(7)
        self.table.setHorizontalHeaderLabels([
            "Date/Time", "Device", "Employee ID", "Employee Name",
            "Method", "Status", "Work Code"
        ])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.table.verticalHeader().setVisible(False)
        self.table.setSelectionBehavior(QTableWidget.SelectRows)
        self.table.setEditTriggers(QTableWidget.NoEditTriggers)

        layout.addWidget(self.table)

        # Stats
        stats_layout = QHBoxLayout()
        self.lbl_total = QLabel("Total: 0")
        self.lbl_filtered = QLabel("Showing: 0")
        stats_layout.addWidget(self.lbl_total)
        stats_layout.addWidget(self.lbl_filtered)
        stats_layout.addStretch()
        layout.addLayout(stats_layout)

    def refresh(self):
        """Refresh attendance logs"""
        try:
            # Get filters
            date_from = self.date_from.date().toPyDate()
            date_to = self.date_to.date().toPyDate()
            # Convert to datetime
            from_dt = datetime.combine(date_from, datetime.min.time())
            to_dt = datetime.combine(date_to, datetime.max.time())

            # Read all logs first for total count
            all_logs = self.db.execute_query(
                "SELECT COUNT(*) as count FROM attendance_logs",
                fetch_one=True
            )
            total = all_logs['count'] if all_logs else 0

            # Get filtered logs
            logs = self.db.get_attendance_logs(
                start_date=from_dt,
                end_date=to_dt,
                limit=10000  # reasonable limit
            )

            self.table.setRowCount(len(logs))
            for row, log in enumerate(logs):
                # Date/Time
                dt = log['timestamp']
                if isinstance(dt, str):
                    dt = datetime.fromisoformat(dt.replace('Z', '+00:00'))
                time_str = dt.strftime('%Y-%m-%d %H:%M:%S')
                self.table.setItem(row, 0, QTableWidgetItem(time_str))

                # Device
                self.table.setItem(row, 1, QTableWidgetItem(log.get('device_name', log['device_id'])))

                # Employee ID
                self.table.setItem(row, 2, QTableWidgetItem(log['employee_id']))

                # Employee Name
                self.table.setItem(row, 3, QTableWidgetItem(log.get('employee_name', '')))

                # Method
                method = log.get('verification_method', 0)
                method_names = {0: 'FP', 1: 'Card', 2: 'Password', 3: 'Face'}
                method_str = method_names.get(method, str(method))
                self.table.setItem(row, 4, QTableWidgetItem(method_str))

                # Status
                status = log.get('status', 0)
                status_names = {0: 'Normal', 1: 'Check-in', 2: 'Check-out', 3: 'Break-out', 4: 'Break-in'}
                status_str = status_names.get(status, str(status))
                self.table.setItem(row, 5, QTableWidgetItem(status_str))

                # Work Code
                self.table.setItem(row, 6, QTableWidgetItem(str(log.get('work_code', ''))))

            self.table.resizeRowsToContents()

            # Update stats
            self.lbl_total.setText(f"Total logs: {total:,}")
            self.lbl_filtered.setText(f"Showing: {len(logs):,}")

        except Exception as e:
            self.logger.error(f"Refresh attendance failed: {e}")
            QMessageBox.warning(self, "Error", f"Failed to load attendance: {str(e)}")

    def export_csv(self):
        """Export filtered logs to CSV"""
        import csv
        from PyQt5.QtWidgets import QFileDialog

        try:
            filepath = QFileDialog.getSaveFileName(
                self, "Save CSV", "attendance.csv",
                "CSV Files (*.csv);;All Files (*)"
            )[0]

            if not filepath:
                return

            # Get data
            date_from = self.date_from.date().toPyDate()
            date_to = self.date_to.date().toPyDate()
            from_dt = datetime.combine(date_from, datetime.min.time())
            to_dt = datetime.combine(date_to, datetime.max.time())

            logs = self.db.get_attendance_logs(
                start_date=from_dt,
                end_date=to_dt,
                limit=50000  # Allow larger export
            )

            with open(filepath, 'w', newline='', encoding='utf-8') as f:
                writer = csv.writer(f)
                writer.writerow(['Date/Time', 'Device', 'Employee ID', 'Employee Name',
                                'Verification Method', 'Status', 'Work Code'])
                for log in logs:
                    dt = log['timestamp']
                    if isinstance(dt, str):
                        dt = datetime.fromisoformat(dt.replace('Z', '+00:00'))
                    writer.writerow([
                        dt.strftime('%Y-%m-%d %H:%M:%S'),
                        log.get('device_name', log['device_id']),
                        log['employee_id'],
                        log.get('employee_name', ''),
                        log.get('verification_method', 0),
                        log.get('status', 0),
                        log.get('work_code', '')
                    ])

            QMessageBox.information(self, "Export", f"Exported {len(logs)} records to {filepath}")
            self.logger.info(f"Exported attendance to {filepath}")

        except Exception as e:
            QMessageBox.critical(self, "Export Error", str(e))
            self.logger.error(f"CSV export failed: {e}")

    def export_excel(self):
        """Export to Excel"""
        try:
            import pandas as pd
            from PyQt5.QtWidgets import QFileDialog

            filepath = QFileDialog.getSaveFileName(
                self, "Save Excel", "attendance.xlsx",
                "Excel Files (*.xlsx);;All Files (*)"
            )[0]

            if not filepath:
                return

            date_from = self.date_from.date().toPyDate()
            date_to = self.date_to.date().toPyDate()
            from_dt = datetime.combine(date_from, datetime.min.time())
            to_dt = datetime.combine(date_to, datetime.max.time())

            logs = self.db.get_attendance_logs(
                start_date=from_dt,
                end_date=to_dt,
                limit=50000
            )

            data = []
            for log in logs:
                dt = log['timestamp']
                if isinstance(dt, str):
                    dt = datetime.fromisoformat(dt.replace('Z', '+00:00'))
                data.append({
                    'Date/Time': dt,
                    'Device': log.get('device_name', log['device_id']),
                    'Employee ID': log['employee_id'],
                    'Employee Name': log.get('employee_name', ''),
                    'Verification Method': log.get('verification_method', 0),
                    'Status': log.get('status', 0),
                    'Work Code': log.get('work_code', '')
                })

            df = pd.DataFrame(data)
            df.to_excel(filepath, index=False)

            QMessageBox.information(self, "Export", f"Exported {len(data)} records to {filepath}")
            self.logger.info(f"Exported attendance to Excel: {filepath}")

        except ImportError:
            QMessageBox.warning(self, "Missing Dependency",
                              "pandas and openpyxl required for Excel export.\nInstall: pip install pandas openpyxl")
        except Exception as e:
            QMessageBox.critical(self, "Export Error", str(e))
            self.logger.error(f"Excel export failed: {e}")
