import socket
import threading
import time
import ipaddress
from typing import List, Dict, Any, Optional
from concurrent.futures import ThreadPoolExecutor, as_completed
from .packet import ZKPacket, CMD_PING, CMD_DEVICE_INFO
from utils.logger import get_logger


class NetworkScanner:
    """Scans local network for ZKTeco devices"""

    def __init__(self, port: int = 4370, timeout: float = 1.0, max_workers: int = 100):
        self.port = port
        self.timeout = timeout
        self.max_workers = max_workers
        self.logger = get_logger()
        self._stop_scan = False

    def scan_network(self, network_range: str, progress_callback=None, device_callback=None) -> List[Dict[str, Any]]:
        """
        Scan a network range for ZKTeco devices

        Args:
            network_range: Network in CIDR notation (e.g., '192.168.1.0/24')
                          or a single IP address
            progress_callback: Optional callback(current, total) for progress updates
            device_callback: Optional callback(device_info) called for each device found

        Returns:
            List of discovered devices with their information
        """
        try:
            network = ipaddress.ip_network(network_range, strict=False)
        except ValueError as e:
            self.logger.error(f"Invalid network range: {e}")
            return []

        # Get all host IPs to scan (exclude network and broadcast)
        hosts = [str(ip) for ip in network.hosts()]
        total_hosts = len(hosts)
        discovered = []

        self.logger.info(f"Starting network scan on {network_range} ({total_hosts} hosts)")

        # Use thread pool for parallel scanning
        with ThreadPoolExecutor(max_workers=self.max_workers) as executor:
            # Submit all scan tasks
            future_to_ip = {}
            for i, ip in enumerate(hosts):
                if self._stop_scan:
                    break
                future = executor.submit(self._probe_device, ip)
                future_to_ip[future] = (ip, i)

            # Process results as they complete
            for future in as_completed(future_to_ip):
                if self._stop_scan:
                    break

                ip, index = future_to_ip[future]
                try:
                    device_info = future.result()
                    if device_info:
                        discovered.append(device_info)
                        self.logger.info(f"Found ZKTeco device at {ip}")
                        # Call device callback if provided
                        if device_callback:
                            device_callback(device_info)
                except Exception as e:
                    # Log debugging info for some failures if needed
                    pass

                # Call progress callback
                if progress_callback:
                    completed = len([f for f in future_to_ip if f.done()])
                    progress_callback(completed, total_hosts)

        self.logger.info(f"Scan completed. Found {len(discovered)} devices")
        return discovered

    def _probe_device(self, ip_address: str) -> Optional[Dict[str, Any]]:
        """
        Probe a single IP address for ZKTeco device

        Returns device info dict if device is found, None otherwise
        """
        try:
            # Try to connect to the device
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.settimeout(self.timeout)
            result = sock.connect_ex((ip_address, self.port))

            if result != 0:
                return None

            # Connected! Now try to get device info
            # Send a simple ping to verify it's a ZKTeco device
            session_id = int(time.time()) & 0xFFFFFFFF
            ping_packet = ZKPacket(session_id, CMD_PING)
            ping_data = ping_packet.build()

            sock.sendall(ping_data)

            # Wait for response with timeout
            sock.settimeout(2.0)
            try:
                response = sock.recv(1024)
                if response and response[:8] == b'ZKAccess':
                    # It's a ZKTeco device! Parse device info
                    device_info = self._extract_device_info_from_ip(ip_address, response)
                    sock.close()
                    return device_info
            except socket.timeout:
                pass
            except Exception:
                pass

            sock.close()
            return None

        except Exception:
            return None

    def _extract_device_info_from_ip(self, ip_address: str, response: bytes) -> Dict[str, Any]:
        """
        Extract device information from response packet
        Returns basic info; we'll need to connect properly to get full details
        """
        try:
            # Try to parse the response packet
            packet = ZKPacket.parse(response)
            if packet:
                info = {
                    'ip_address': ip_address,
                    'port': self.port,
                    'device_id': f"ZK-{ip_address.replace('.', '-')}",
                    'name': f"ZKTeco Device ({ip_address})",
                    'status': 'discovered',
                    'discovered_at': time.strftime('%Y-%m-%d %H:%M:%S')
                }

                # If it's a device info response, extract more details
                if packet.command == CMD_DEVICE_INFO or packet.command == 0x0001:
                    # Parse device info payload if available
                    from .packet import parse_device_info_payload
                    device_data = parse_device_info_payload(packet.payload)
                    if device_data:
                        info.update(device_data)
                        # Use actual device_id from device if available
                        if device_data.get('device_id'):
                            info['device_id'] = device_data['device_id']
                        if device_data.get('serial_number'):
                            info['serial_number'] = device_data['serial_number']
                        if device_data.get('firmware_version'):
                            info['firmware_version'] = device_data['firmware_version']

                return info
        except Exception as e:
            self.logger.debug(f"Error parsing response from {ip_address}: {e}")

        # Fallback: basic info
        return {
            'ip_address': ip_address,
            'port': self.port,
            'device_id': f"ZK-{ip_address.replace('.', '-')}",
            'name': f"ZKTeco Device ({ip_address})",
            'status': 'discovered',
            'discovered_at': time.strftime('%Y-%m-%d %H:%M:%S')
        }

    def stop(self):
        """Stop ongoing scan"""
        self._stop_scan = True


def get_local_network_interface() -> Optional[str]:
    """
    Try to detect the local network interface IP and subnet
    Returns network in CIDR notation or None if detection fails
    """
    try:
        # Create a socket to get the local IP
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        # Try to connect to a public DNS (doesn't actually send data)
        sock.connect(("8.8.8.8", 80))
        local_ip = sock.getsockname()[0]
        sock.close()

        # Guess common subnet masks
        ip_parts = list(map(int, local_ip.split('.')))
        if ip_parts[0] == 192 and ip_parts[1] == 168:
            # Likely 192.168.x.x/24
            return f"{local_ip.rsplit('.', 1)[0]}.0/24"
        elif ip_parts[0] == 10:
            # Could be 10.x.x.x/16 or /24
            return f"{local_ip.rsplit('.', 1)[0]}.0/24"
        elif ip_parts[0] == 172 and 16 <= ip_parts[1] <= 31:
            # 172.16-31.x.x/20 or /24
            return f"{local_ip.rsplit('.', 1)[0]}.0/24"
        else:
            # Default to /24
            return f"{local_ip.rsplit('.', 1)[0]}.0/24"
    except Exception as e:
        get_logger().error(f"Failed to detect local network: {e}")
        return None
