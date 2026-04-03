import requests
import json
from typing import Dict, Any, Optional
from datetime import datetime


class APIClient:
    """REST API client for cloud synchronization"""

    def __init__(self, base_url: str, api_key: str, timeout: int = 30):
        self.base_url = base_url.rstrip('/')
        self.api_key = api_key
        self.timeout = timeout
        self.session = requests.Session()
        self.session.headers.update({
            'Authorization': f'Bearer {api_key}',
            'Content-Type': 'application/json',
            'X-Client': 'ZKTeco-ADMS-Manager/1.0'
        })

    def set_api_key(self, api_key: str):
        """Update API key"""
        self.api_key = api_key
        self.session.headers.update({'Authorization': f'Bearer {api_key}'})

    def test_connection(self) -> tuple[bool, str]:
        """Test connection to server"""
        try:
            response = self.session.get(
                f'{self.base_url}/health',
                timeout=self.timeout
            )
            if response.status_code == 200:
                return True, "Connection successful"
            else:
                return False, f"HTTP {response.status_code}: {response.text}"
        except requests.exceptions.Timeout:
            return False, "Connection timeout"
        except requests.exceptions.ConnectionError:
            return False, "Cannot connect to server"
        except Exception as e:
            return False, str(e)

    def upload_attendance(self, logs: list) -> tuple[bool, Dict[str, Any]]:
        """Upload attendance logs to server"""
        try:
            data = {
                'logs': logs,
                'timestamp': datetime.now().isoformat()
            }
            response = self.session.post(
                f'{self.base_url}/attendance/bulk',
                json=data,
                timeout=self.timeout
            )

            if response.status_code in (200, 201):
                result = response.json()
                return True, result
            else:
                return False, {'error': f'HTTP {response.status_code}', 'response': response.text}
        except Exception as e:
            return False, {'error': str(e)}

    def upload_employees(self, employees: list) -> tuple[bool, Dict[str, Any]]:
        """Upload employees to server"""
        try:
            data = {
                'employees': employees,
                'timestamp': datetime.now().isoformat()
            }
            response = self.session.post(
                f'{self.base_url}/employees/bulk',
                json=data,
                timeout=self.timeout
            )

            if response.status_code in (200, 201):
                result = response.json()
                return True, result
            else:
                return False, {'error': f'HTTP {response.status_code}', 'response': response.text}
        except Exception as e:
            return False, {'error': str(e)}

    def upload_device_info(self, device_data: Dict[str, Any]) -> tuple[bool, Dict[str, Any]]:
        """Upload device information to server"""
        try:
            data = {
                'device': device_data,
                'timestamp': datetime.now().isoformat()
            }
            response = self.session.post(
                f'{self.base_url}/devices/sync',
                json=data,
                timeout=self.timeout
            )

            if response.status_code in (200, 201):
                result = response.json()
                return True, result
            else:
                return False, {'error': f'HTTP {response.status_code}', 'response': response.text}
        except Exception as e:
            return False, {'error': str(e)}

    def download_updates(self, last_sync: Optional[datetime] = None) -> tuple[bool, Dict[str, Any]]:
        """Download updates from server (new/updated employees, corrections)"""
        try:
            params = {}
            if last_sync:
                params['since'] = last_sync.isoformat()

            response = self.session.get(
                f'{self.base_url}/updates',
                params=params,
                timeout=self.timeout
            )

            if response.status_code == 200:
                result = response.json()
                return True, result
            else:
                return False, {'error': f'HTTP {response.status_code}', 'response': response.text}
        except Exception as e:
            return False, {'error': str(e)}

    def fetch_employees(self, device_id: str = None) -> tuple[bool, Dict[str, Any]]:
        """Fetch employees from server (to push to devices)"""
        try:
            params = {}
            if device_id:
                params['device_id'] = device_id

            response = self.session.get(
                f'{self.base_url}/employees',
                params=params,
                timeout=self.timeout
            )

            if response.status_code == 200:
                result = response.json()
                return True, result
            else:
                return False, {'error': f'HTTP {response.status_code}', 'response': response.text}
        except Exception as e:
            return False, {'error': str(e)}

    def sync(self, data: Dict[str, Any]) -> tuple[bool, Dict[str, Any]]:
        """General sync endpoint"""
        try:
            response = self.session.post(
                f'{self.base_url}/sync',
                json=data,
                timeout=self.timeout
            )

            if response.status_code in (200, 201):
                result = response.json()
                return True, result
            else:
                return False, {'error': f'HTTP {response.status_code}', 'response': response.text}
        except Exception as e:
            return False, {'error': str(e)}

    def get_server_info(self) -> tuple[bool, Dict[str, Any]]:
        """Get server information"""
        try:
            response = self.session.get(
                f'{self.base_url}/info',
                timeout=self.timeout
            )

            if response.status_code == 200:
                return True, response.json()
            else:
                return False, {'error': f'HTTP {response.status_code}'}
        except Exception as e:
            return False, {'error': str(e)}
