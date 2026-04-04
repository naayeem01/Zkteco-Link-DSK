from PyQt5.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QTableWidget,
                             QTableWidgetItem, QHeaderView, QPushButton,
                             QDialog, QFormLayout, QLineEdit, QSpinBox,
                             QMessageBox, QGroupBox, QTextEdit, QFileDialog,
                             QLabel, QDialogButtonBox)
from PyQt5.QtCore import Qt, QTimer
from PyQt5.QtGui import QPixmap, QImage
import io
import base64

from database.manager import DatabaseManager
from workers.device_worker import DeviceWorker
from utils.validators import validate_employee_id, validate_name, validate_card_number
from utils.logger import get_logger


class EmployeeWidget(QWidget):
    """Employee management widget"""

    def __init__(self, db_manager: DatabaseManager):
        super().__init__()
        self.db = db_manager
        self.device_worker = None  # Optional, for push/pull
        self.logger = get_logger()

        self.setup_ui()
        self.refresh()

    def set_device_worker(self, worker: DeviceWorker):
        """Set device worker for push/pull operations"""
        self.device_worker = worker

    def setup_ui(self):
        layout = QVBoxLayout(self)

        # Toolbar
        toolbar = QHBoxLayout()
        self.btn_add = QPushButton("Add Employee")
        self.btn_edit = QPushButton("Edit")
        self.btn_remove = QPushButton("Remove")
        self.btn_export = QPushButton("Export CSV")
        self.btn_refresh = QPushButton("Refresh")
        self.btn_pull = QPushButton("Pull from Device")

        toolbar.addWidget(self.btn_add)
        toolbar.addWidget(self.btn_edit)
        toolbar.addWidget(self.btn_remove)
        toolbar.addWidget(self.btn_export)
        toolbar.addWidget(self.btn_refresh)
        toolbar.addWidget(self.btn_pull)
        toolbar.addStretch()

        layout.addLayout(toolbar)

        # Filter
        filter_layout = QHBoxLayout()
        filter_layout.addWidget(QLabel("Search:"))
        self.search_edit = QLineEdit()
        self.search_edit.setPlaceholderText("Search by name or employee ID...")
        self.search_edit.textChanged.connect(self.filter_employees)
        filter_layout.addWidget(self.search_edit)
        filter_layout.addStretch()
        layout.addLayout(filter_layout)

        # Employee table
        self.table = QTableWidget()
        self.table.setColumnCount(8)
        self.table.setHorizontalHeaderLabels([
            "Employee ID", "Name", "Card Number", "Department",
            "Position", "Phone", "Email", "Synced"
        ])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.table.verticalHeader().setVisible(False)
        self.table.setSelectionBehavior(QTableWidget.SelectRows)
        self.table.setEditTriggers(QTableWidget.NoEditTriggers)

        layout.addWidget(self.table)

        # Connect signals
        self.btn_add.clicked.connect(self.add_employee)
        self.btn_edit.clicked.connect(self.edit_employee)
        self.btn_remove.clicked.connect(self.remove_employee)
        self.btn_export.clicked.connect(self.export_csv)
        self.btn_refresh.clicked.connect(self.refresh)
        self.btn_pull.clicked.connect(self.pull_from_device)

    def refresh(self):
        """Refresh employee list"""
        try:
            employees = self.db.get_all_employees()
            self.display_employees(employees)
        except Exception as e:
            self.logger.error(f"Refresh employees failed: {e}")

    def display_employees(self, employees):
        """Display employees in table"""
        self.table.setRowCount(len(employees))

        for row, emp in enumerate(employees):
            # Employee ID
            self.table.setItem(row, 0, QTableWidgetItem(emp['employee_id']))

            # Name
            self.table.setItem(row, 1, QTableWidgetItem(emp['name']))

            # Card Number
            self.table.setItem(row, 2, QTableWidgetItem(str(emp.get('card_number', ''))))

            # Department
            self.table.setItem(row, 3, QTableWidgetItem(emp.get('department', '')))

            # Position
            self.table.setItem(row, 4, QTableWidgetItem(emp.get('position', '')))

            # Phone
            self.table.setItem(row, 5, QTableWidgetItem(emp.get('phone', '')))

            # Email
            self.table.setItem(row, 6, QTableWidgetItem(emp.get('email', '')))

            # Sync status
            synced = "Yes" if emp.get('synced_at') else "No"
            sync_item = QTableWidgetItem(synced)
            if emp.get('synced_at'):
                sync_item.setForeground(Qt.green)
            else:
                sync_item.setForeground(Qt.yellow)
            self.table.setItem(row, 7, sync_item)

        self.table.resizeRowsToContents()

    def filter_employees(self):
        """Filter employees by search text"""
        search = self.search_edit.text().lower()
        if not search:
            self.refresh()
            return

        try:
            all_employees = self.db.get_all_employees()
            filtered = [
                emp for emp in all_employees
                if search in emp['employee_id'].lower() or
                   search in emp['name'].lower() or
                   search in (emp.get('card_number', '') or '').lower()
            ]
            self.display_employees(filtered)
        except Exception as e:
            self.logger.error(f"Filter failed: {e}")

    def add_employee(self):
        """Add new employee"""
        dialog = EmployeeDialog(self)
        if dialog.exec_():
            emp_data = dialog.get_data()
            self.db.add_employee(emp_data)
            self.refresh()
            self.logger.info(f"Added employee: {emp_data['employee_id']}")

    def edit_employee(self):
        """Edit selected employee"""
        row = self.table.currentRow()
        if row < 0:
            QMessageBox.warning(self, "Select Employee", "Please select an employee to edit.")
            return

        employee_id = self.table.item(row, 0).text()
        employee = self.db.get_employee(employee_id)
        if not employee:
            return

        dialog = EmployeeDialog(self, employee)
        if dialog.exec_():
            emp_data = dialog.get_data()
            self.db.add_employee(emp_data)
            self.refresh()
            self.logger.info(f"Updated employee: {emp_data['employee_id']}")

    def remove_employee(self):
        """Remove selected employee"""
        row = self.table.currentRow()
        if row < 0:
            QMessageBox.warning(self, "Select Employee", "Please select an employee to remove.")
            return

        employee_id = self.table.item(row, 0).text()
        reply = QMessageBox.question(self, "Confirm Delete",
                                     f"Delete employee '{employee_id}'?",
                                     QMessageBox.Yes | QMessageBox.No)
        if reply == QMessageBox.Yes:
            success = self.db.delete_employee(employee_id)
            if success:
                self.refresh()
                self.logger.info(f"Removed employee: {employee_id}")
            else:
                QMessageBox.critical(self, "Error", "Failed to remove employee.")

    def export_csv(self):
        """Export employees to CSV"""
        from utils.helpers import safe_filename
        import csv
        from pathlib import Path

        try:
            employees = self.db.get_all_employees()
            if not employees:
                QMessageBox.information(self, "Export", "No employees to export.")
                return

            filepath = QFileDialog.getSaveFileName(
                self, "Save CSV", "employees.csv",
                "CSV Files (*.csv);;All Files (*)"
            )[0]

            if filepath:
                with open(filepath, 'w', newline='', encoding='utf-8') as f:
                    writer = csv.DictWriter(f, fieldnames=[
                        'employee_id', 'name', 'card_number', 'privilege',
                        'department', 'position', 'phone', 'email'
                    ])
                    writer.writeheader()
                    for emp in employees:
                        writer.writerow({
                            'employee_id': emp['employee_id'],
                            'name': emp['name'],
                            'card_number': emp.get('card_number', ''),
                            'privilege': emp.get('privilege', 0),
                            'department': emp.get('department', ''),
                            'position': emp.get('position', ''),
                            'phone': emp.get('phone', ''),
                            'email': emp.get('email', '')
                        })

                QMessageBox.information(self, "Export", f"Exported {len(employees)} employees to {filepath}")
                self.logger.info(f"Exported employees to {filepath}")

        except Exception as e:
            QMessageBox.critical(self, "Export Error", str(e))
            self.logger.error(f"CSV export failed: {e}")

    def pull_from_device(self):
        """Pull employees from connected device"""
        if not self.device_worker or not self.device_worker.server:
            QMessageBox.warning(self, "No Server", "ADMS server must be running.")
            return

        connected = self.device_worker.get_connected_devices()
        if not connected:
            QMessageBox.warning(self, "No Devices", "No devices connected.")
            return

        # For simplicity, pull from first connected device
        device_id = list(connected.keys())[0]
        success = self.device_worker.request_employees(device_id)
        if success:
            QMessageBox.information(self, "Pull", f"Request sent to device {device_id}. Employees will be added automatically.")
            self.logger.info(f"Requested employees from device {device_id}")
        else:
            QMessageBox.warning(self, "Error", "Failed to send request to device.")


class EmployeeDialog(QDialog):
    """Dialog for adding/editing employee"""

    def __init__(self, parent=None, employee_data: dict = None):
        super().__init__(parent)
        self.employee_data = employee_data
        self.photo_data = None
        self.setWindowTitle("Add Employee" if not employee_data else "Edit Employee")
        self.setup_ui()

    def setup_ui(self):
        from PyQt5.QtWidgets import QTextEdit, QPushButton, QHBoxLayout, QCheckBox
        layout = QFormLayout(self)

        self.emp_id_edit = QLineEdit()
        self.name_edit = QLineEdit()
        self.card_edit = QLineEdit()
        self.password_edit = QLineEdit()
        self.password_edit.setEchoMode(QLineEdit.Password)
        self.privilege_spin = QSpinBox()
        self.privilege_spin.setRange(0, 14)
        self.group_spin = QSpinBox()
        self.group_spin.setRange(0, 255)
        self.department_edit = QLineEdit()
        self.position_edit = QLineEdit()
        self.phone_edit = QLineEdit()
        self.email_edit = QLineEdit()
        self.address_edit = QTextEdit()
        self.address_edit.setMaximumHeight(80)

        # Photo
        photo_layout = QHBoxLayout()
        self.photo_label = QLabel("No Photo")
        self.photo_label.setAlignment(Qt.AlignCenter)
        self.photo_label.setFixedSize(120, 120)
        self.photo_label.setStyleSheet("border: 1px solid #ccc; background: #eee;")
        self.btn_load_photo = QPushButton("Load Photo")
        self.btn_clear_photo = QPushButton("Clear")
        photo_btns = QVBoxLayout()
        photo_btns.addWidget(self.btn_load_photo)
        photo_btns.addWidget(self.btn_clear_photo)
        photo_layout.addWidget(self.photo_label)
        photo_layout.addLayout(photo_btns)

        self.btn_load_photo.clicked.connect(self.load_photo)
        self.btn_clear_photo.clicked.connect(self.clear_photo)

        layout.addRow("Employee ID*:", self.emp_id_edit)
        layout.addRow("Name*:", self.name_edit)
        layout.addRow("Card Number:", self.card_edit)
        layout.addRow("Password:", self.password_edit)
        layout.addRow("Privilege:", self.privilege_spin)
        layout.addRow("Group:", self.group_spin)
        layout.addRow("Department:", self.department_edit)
        layout.addRow("Position:", self.position_edit)
        layout.addRow("Phone:", self.phone_edit)
        layout.addRow("Email:", self.email_edit)
        layout.addRow("Address:", self.address_edit)
        layout.addRow("Photo:", photo_layout)

        if self.employee_data:
            self.emp_id_edit.setText(self.employee_data['employee_id'])
            self.name_edit.setText(self.employee_data['name'])
            self.card_edit.setText(self.employee_data.get('card_number', ''))
            self.department_edit.setText(self.employee_data.get('department', ''))
            self.position_edit.setText(self.employee_data.get('position', ''))
            self.phone_edit.setText(self.employee_data.get('phone', ''))
            self.email_edit.setText(self.employee_data.get('email', ''))
            self.address_edit.setText(self.employee_data.get('address', ''))
            if self.employee_data.get('photo'):
                self.load_photo_from_data(self.employee_data['photo'])
            # Employee ID readonly when editing
            self.emp_id_edit.setReadOnly(True)

        buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        buttons.accepted.connect(self.validate_and_accept)
        buttons.rejected.connect(self.reject)
        layout.addRow(buttons)

    def load_photo(self):
        filepath, _ = QFileDialog.getOpenFileName(
            self, "Select Photo", "",
            "Images (*.png *.jpg *.jpeg *.bmp *.gif);;All Files (*)"
        )
        if filepath:
            try:
                with open(filepath, 'rb') as f:
                    self.photo_data = f.read()
                self.display_photo(self.photo_data)
            except Exception as e:
                QMessageBox.warning(self, "Error", f"Failed to load photo: {str(e)}")

    def load_photo_from_data(self, data: bytes):
        """Load photo from binary data"""
        self.photo_data = data
        self.display_photo(data)

    def display_photo(self, data: bytes):
        """Display photo in label"""
        try:
            pixmap = QPixmap()
            pixmap.loadFromData(data)
            scaled = pixmap.scaled(120, 120, Qt.KeepAspectRatio, Qt.SmoothTransformation)
            self.photo_label.setPixmap(scaled)
        except:
            self.photo_label.setText("Invalid Photo")

    def clear_photo(self):
        """Clear photo"""
        self.photo_data = None
        self.photo_label.setText("No Photo")
        self.photo_label.setPixmap(QPixmap())

    def validate_and_accept(self):
        emp_id = self.emp_id_edit.text().strip()
        name = self.name_edit.text().strip()

        valid_id, id_error = validate_employee_id(emp_id)
        valid_name, name_error = validate_name(name)

        errors = []
        if not valid_id:
            errors.append(id_error)
        if not valid_name:
            errors.append(name_error)

        if errors:
            QMessageBox.warning(self, "Validation Errors", "\n".join(errors))
            return

        self.accept()

    def get_data(self) -> dict:
        return {
            'employee_id': self.emp_id_edit.text().strip(),
            'name': self.name_edit.text().strip(),
            'card_number': self.card_edit.text().strip(),
            'password': self.password_edit.text().strip(),
            'privilege': self.privilege_spin.value(),
            'group_id': self.group_spin.value(),
            'department': self.department_edit.text().strip(),
            'position': self.position_edit.text().strip(),
            'phone': self.phone_edit.text().strip(),
            'email': self.email_edit.text().strip(),
            'address': self.address_edit.toPlainText().strip(),
            'photo': self.photo_data
        }
