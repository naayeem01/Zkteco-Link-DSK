import configparser
import os
from typing import Dict, Any, Optional


class ConfigManager:
    """Configuration manager for reading/writing INI config files"""

    def __init__(self, config_path: str = 'config.ini'):
        self.config_path = config_path
        self.config = configparser.ConfigParser()
        self._load()

    def _load(self):
        """Load configuration from file"""
        if os.path.exists(self.config_path):
            self.config.read(self.config_path, encoding='utf-8')
        else:
            # Create default config
            self._create_default()

    def _create_default(self):
        """Create default configuration"""
        self.config['application'] = {
            'name': 'ZKTeco ADMS Manager',
            'version': '1.0.0',
            'theme': 'dark',
            'language': 'en',
            'window_geometry': '1200,800',
            'start_minimized': 'false'
        }

        self.config['server'] = {
            'host': '0.0.0.0',
            'port': '4370',
            'max_connections': '50',
            'autostart': 'true'
        }

        self.config['cloud'] = {
            'name': 'Default Server',
            'api_endpoint': '',
            'api_key': '',
            'timeout_seconds': '30',
            'retry_attempts': '3',
            'auto_connect': 'false'
        }

        self.config['database'] = {
            'path': 'data/zkteco.db',
            'backup_enabled': 'true',
            'backup_interval_hours': '24',
            'vacuum_on_startup': 'false'
        }

        self.config['backup'] = {
            'enabled': 'true',
            'auto_backup': 'true',
            'backup_dir': 'backups/',
            'backup_interval_hours': '24',
            'retention_days': '30',
            'backup_on_sync': 'true',
            'compress_backups': 'true',
            'include_logs': 'true'
        }

        self.config['sync'] = {
            'enabled': 'true',
            'auto_sync': 'true',
            'sync_interval_minutes': '30',
            'sync_attendance': 'true',
            'sync_employees': 'true',
            'sync_device_info': 'true',
            'conflict_resolution': 'server_wins',
            'backup_before_sync': 'true'
        }

        self.config['logging'] = {
            'level': 'INFO',
            'file_logs': 'true',
            'log_path': 'logs/',
            'max_log_files': '10',
            'max_log_size_mb': '10',
            'console_logging': 'true'
        }

        self.config['monitoring'] = {
            'show_alerts': 'true',
            'alert_sound_enabled': 'false',
            'alert_sound_file': '',
            'auto_scroll': 'true',
            'max_log_lines': '1000',
            'highlight_events': 'checkin,checkout,alarm'
        }

        self.config['features'] = {
            'enable_photo': 'true',
            'max_photo_size_kb': '100',
            'enable_excel_export': 'true',
            'enable_csv_export': 'true',
            'date_format': 'YYYY-MM-DD',
            'time_format': '24h'
        }

        self.save()

    def save(self):
        """Save configuration to file"""
        os.makedirs(os.path.dirname(self.config_path) or '.', exist_ok=True)
        with open(self.config_path, 'w', encoding='utf-8') as f:
            self.config.write(f)

    def get(self, section: str, key: str, fallback: Any = None) -> str:
        """Get config value"""
        return self.config.get(section, key, fallback=fallback)

    def get_int(self, section: str, key: str, fallback: int = 0) -> int:
        """Get config value as integer"""
        try:
            return self.config.getint(section, key, fallback=fallback)
        except:
            return fallback

    def get_boolean(self, section: str, key: str, fallback: bool = False) -> bool:
        """Get config value as boolean"""
        try:
            return self.config.getboolean(section, key, fallback=fallback)
        except:
            return fallback

    def get_float(self, section: str, key: str, fallback: float = 0.0) -> float:
        """Get config value as float"""
        try:
            return self.config.getfloat(section, key, fallback=fallback)
        except:
            return fallback

    def set(self, section: str, key: str, value: Any):
        """Set config value"""
        if not self.config.has_section(section):
            self.config.add_section(section)
        self.config.set(section, key, str(value))

    def remove(self, section: str, key: str = None):
        """Remove config key or section"""
        if key:
            if self.config.has_section(section):
                self.config.remove_option(section, key)
        else:
            if self.config.has_section(section):
                self.config.remove_section(section)

    def get_section(self, section: str) -> Dict[str, str]:
        """Get entire section as dict"""
        if self.config.has_section(section):
            return dict(self.config[section])
        return {}

    def has_section(self, section: str) -> bool:
        """Check if section exists"""
        return self.config.has_section(section)

    def get_all_sections(self) -> list:
        """Get list of all section names"""
        return list(self.config.sections())
