-- Devices table
CREATE TABLE IF NOT EXISTS devices (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    device_id VARCHAR(100) UNIQUE NOT NULL,
    name VARCHAR(255) NOT NULL,
    ip_address VARCHAR(50) NOT NULL,
    port INTEGER DEFAULT 4370,
    mac_address VARCHAR(50),
    serial_number VARCHAR(100),
    model VARCHAR(100),
    firmware_version VARCHAR(50),
    connected_at DATETIME,
    last_seen DATETIME,
    status VARCHAR(20) DEFAULT 'disconnected',
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

-- Employees table (local cache)
CREATE TABLE IF NOT EXISTS employees (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    employee_id VARCHAR(100) UNIQUE NOT NULL,
    name VARCHAR(255) NOT NULL,
    card_number VARCHAR(100),
    privilege INTEGER DEFAULT 0,
    password VARCHAR(50),
    group_id INTEGER DEFAULT 0,
    user_group VARCHAR(100),
    department VARCHAR(100),
    position VARCHAR(100),
    phone VARCHAR(20),
    email VARCHAR(255),
    address TEXT,
    photo BLOB,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    synced_at DATETIME
);

-- Device-Employee mapping (which employee is on which device)
CREATE TABLE IF NOT EXISTS device_employees (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    device_id VARCHAR(100) NOT NULL,
    employee_id VARCHAR(100) NOT NULL,
    pushed_at DATETIME,
    pushed_status VARCHAR(20),
    FOREIGN KEY (device_id) REFERENCES devices(device_id) ON DELETE CASCADE,
    FOREIGN KEY (employee_id) REFERENCES employees(employee_id) ON DELETE CASCADE,
    UNIQUE(device_id, employee_id)
);

-- Attendance logs
CREATE TABLE IF NOT EXISTS attendance_logs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    device_id VARCHAR(100) NOT NULL,
    employee_id VARCHAR(100) NOT NULL,
    timestamp DATETIME NOT NULL,
    verification_method INTEGER,
    status INTEGER DEFAULT 0,
    work_code VARCHAR(50),
    reserved TEXT,
    raw_data TEXT,
    received_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    synced_at DATETIME,
    FOREIGN KEY (device_id) REFERENCES devices(device_id) ON DELETE CASCADE,
    FOREIGN KEY (employee_id) REFERENCES employees(employee_id) ON DELETE CASCADE
);

-- Create indexes for better query performance
CREATE INDEX IF NOT EXISTS idx_attendance_timestamp ON attendance_logs(timestamp);
CREATE INDEX IF NOT EXISTS idx_attendance_device_employee ON attendance_logs(device_id, employee_id);
CREATE INDEX IF NOT EXISTS idx_device_status ON devices(status);
CREATE INDEX IF NOT EXISTS idx_device_employees_device ON device_employees(device_id);
CREATE INDEX IF NOT EXISTS idx_employees_synced ON employees(synced_at);

-- Cloud sync queue (for offline operations)
CREATE TABLE IF NOT EXISTS sync_queue (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    operation VARCHAR(50) NOT NULL,
    table_name VARCHAR(50) NOT NULL,
    record_id VARCHAR(100) NOT NULL,
    data TEXT,
    retry_count INTEGER DEFAULT 0,
    last_error TEXT,
    status VARCHAR(20) DEFAULT 'pending',
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    attempted_at DATETIME
);

CREATE INDEX IF NOT EXISTS idx_sync_status ON sync_queue(status);
CREATE INDEX IF NOT EXISTS idx_sync_created ON sync_queue(created_at);

-- System log
CREATE TABLE IF NOT EXISTS system_logs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
    level VARCHAR(20) NOT NULL,
    component VARCHAR(50) NOT NULL,
    message TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_logs_timestamp ON system_logs(timestamp);
CREATE INDEX IF NOT EXISTS idx_logs_level ON system_logs(level);

-- Settings table
CREATE TABLE IF NOT EXISTS settings (
    key VARCHAR(100) PRIMARY KEY NOT NULL,
    value TEXT NOT NULL,
    description TEXT,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

-- Backup history table
CREATE TABLE IF NOT EXISTS backup_history (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    backup_file VARCHAR(500) NOT NULL,
    backup_type VARCHAR(50) NOT NULL,
    size_bytes INTEGER NOT NULL,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    restored_at DATETIME,
    status VARCHAR(20) DEFAULT 'success'
);

CREATE INDEX IF NOT EXISTS idx_backup_created ON backup_history(created_at);

-- Insert default settings
INSERT OR IGNORE INTO settings (key, value, description) VALUES
('cloud_endpoint', '', 'Cloud server API endpoint'),
('cloud_api_key', '', 'Cloud server API key'),
('cloud_connected', 'false', 'Cloud connection status'),
('backup_last_run', '', 'Last backup execution time'),
('sync_last_run', '', 'Last sync execution time'),
('server_autostart', 'true', 'Auto-start ADMS server on launch'),
('sync_auto', 'true', 'Enable automatic synchronization');
