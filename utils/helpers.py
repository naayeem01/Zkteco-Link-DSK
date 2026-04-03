import os
import json
import pickle
import gzip
import shutil
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional
from pathlib import Path


def ensure_dir(path: str) -> bool:
    """Ensure directory exists, create if not"""
    try:
        os.makedirs(path, exist_ok=True)
        return True
    except Exception as e:
        print(f"Failed to create directory {path}: {e}")
        return False


def get_app_dir(app_name: str = "ZKTeco") -> str:
    """Get application data directory based on OS"""
    home = Path.home()

    if os.name == 'nt':  # Windows
        base = home / 'AppData' / 'Local'
    elif os.name == 'posix':  # Linux/macOS
        if home / '.local' / 'share':
            base = home / '.local' / 'share'
        else:
            base = home
    else:
        base = home

    return str(base / app_name)


def format_datetime(dt: datetime, format: str = None) -> str:
    """Format datetime to string"""
    if format:
        return dt.strftime(format)
    return dt.strftime('%Y-%m-%d %H:%M:%S')


def format_date(dt: datetime) -> str:
    """Format datetime to date string"""
    return dt.strftime('%Y-%m-%d')


def format_time(dt: datetime) -> str:
    """Format datetime to time string"""
    return dt.strftime('%H:%M:%S')


def format_timedelta(td: timedelta) -> str:
    """Format timedelta to human readable string"""
    total_seconds = int(td.total_seconds())
    hours, remainder = divmod(total_seconds, 3600)
    minutes, seconds = divmod(remainder, 60)

    if hours > 0:
        return f"{hours}h {minutes}m {seconds}s"
    elif minutes > 0:
        return f"{minutes}m {seconds}s"
    else:
        return f"{seconds}s"


def to_camel_case(snake_str: str) -> str:
    """Convert snake_case to camelCase"""
    components = snake_str.split('_')
    return components[0] + ''.join(x.title() for x in components[1:])


def to_snake_case(camel_str: str) -> str:
    """Convert camelCase to snake_case"""
    import re
    s1 = re.sub('(.)([A-Z][a-z]+)', r'\1_\2', camel_str)
    return re.sub('([a-z0-9])([A-Z])', r'\1_\2', s1).lower()


def dict_to_json(data: Any, indent: int = 2) -> str:
    """Convert dict/object to JSON string"""
    try:
        return json.dumps(data, indent=indent, default=str, ensure_ascii=False)
    except Exception as e:
        return f"{{'error': 'Serialization failed: {str(e)}'}}"


def json_to_dict(json_str: str) -> Any:
    """Parse JSON string to dict/object"""
    try:
        return json.loads(json_str)
    except Exception as e:
        return {'error': f'JSON parse failed: {str(e)}'}


def compress_file(src: str, dst: str = None) -> Optional[str]:
    """Compress file using gzip"""
    try:
        if dst is None:
            dst = src + '.gz'

        with open(src, 'rb') as f_in:
            with gzip.open(dst, 'wb') as f_out:
                shutil.copyfileobj(f_in, f_out)

        return dst
    except Exception as e:
        print(f"Compression failed: {e}")
        return None


def decompress_file(src: str, dst: str = None) -> Optional[str]:
    """Decompress gzip file"""
    try:
        if dst is None:
            dst = src.replace('.gz', '')

        with gzip.open(src, 'rb') as f_in:
            with open(dst, 'wb') as f_out:
                shutil.copyfileobj(f_in, f_out)

        return dst
    except Exception as e:
        print(f"Decompression failed: {e}")
        return None


def get_file_size(path: str) -> int:
    """Get file size in bytes"""
    try:
        return os.path.getsize(path)
    except:
        return 0


def format_file_size(size_bytes: int) -> str:
    """Format file size to human readable"""
    for unit in ['B', 'KB', 'MB', 'GB']:
        if size_bytes < 1024.0:
            return f"{size_bytes:.2f} {unit}"
        size_bytes /= 1024.0
    return f"{size_bytes:.2f} TB"


def list_files(path: str, pattern: str = None, recursive: bool = False) -> List[str]:
    """List files in directory with optional pattern"""
    try:
        if not os.path.exists(path):
            return []

        if recursive:
            files = []
            for root, dirs, filenames in os.walk(path):
                for filename in filenames:
                    if pattern is None or re.match(pattern, filename):
                        files.append(os.path.join(root, filename))
            return files
        else:
            files = [os.path.join(path, f) for f in os.listdir(path)
                    if os.path.isfile(os.path.join(path, f))]
            if pattern:
                import re
                files = [f for f in files if re.match(pattern, os.path.basename(f))]
            return files
    except Exception as e:
        print(f"List files error: {e}")
        return []


def safe_filename(filename: str) -> str:
    """Make filename safe for filesystem"""
    # Remove invalid characters
    invalid_chars = r'[<>:"/\\|?*\x00-\x1F]'
    import re
    filename = re.sub(invalid_chars, '_', filename)

    # Limit length
    if len(filename) > 255:
        name, ext = os.path.splitext(filename)
        filename = name[:255 - len(ext)] + ext

    return filename


def backup_file(src: str, dst: str, keep_original: bool = True) -> bool:
    """Backup file to destination"""
    try:
        shutil.copy2(src, dst)
        if not keep_original:
            os.remove(src)
        return True
    except Exception as e:
        print(f"Backup failed: {e}")
        return False


def archive_directory(src_dir: str, dst_zip: str) -> bool:
    """Create zip archive of directory"""
    try:
        shutil.make_archive(dst_zip.replace('.zip', ''), 'zip', src_dir)
        return True
    except Exception as e:
        print(f"Archive failed: {e}")
        return False


def extract_zip(zip_file: str, extract_to: str) -> bool:
    """Extract zip archive"""
    try:
        import zipfile
        with zipfile.ZipFile(zip_file, 'r') as zip_ref:
            zip_ref.extractall(extract_to)
        return True
    except Exception as e:
        print(f"Extract failed: {e}")
        return False


def merge_dicts(dict1: Dict, dict2: Dict) -> Dict:
    """Deep merge two dictionaries (dict2 overrides dict1)"""
    result = dict1.copy()
    for key, value in dict2.items():
        if key in result and isinstance(result[key], dict) and isinstance(value, dict):
            result[key] = merge_dicts(result[key], value)
        else:
            result[key] = value
    return result


def chunk_list(lst: List, chunk_size: int) -> List[List]:
    """Split list into chunks"""
    return [lst[i:i + chunk_size] for i in range(0, len(lst), chunk_size)]


def calculate_hash(data: Any, algorithm: str = 'md5') -> str:
    """Calculate hash of data"""
    import hashlib

    if isinstance(data, str):
        data = data.encode('utf-8')
    elif not isinstance(data, bytes):
        data = str(data).encode('utf-8')

    if algorithm == 'md5':
        return hashlib.md5(data).hexdigest()
    elif algorithm == 'sha1':
        return hashlib.sha1(data).hexdigest()
    elif algorithm == 'sha256':
        return hashlib.sha256(data).hexdigest()
    else:
        raise ValueError(f"Unsupported hash algorithm: {algorithm}")
