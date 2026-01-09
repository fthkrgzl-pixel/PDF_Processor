"""
Utility functions for PDF Processing System
"""

import os
import ipaddress
from pathlib import Path
from typing import Optional, List
from urllib.parse import urlparse
import logging

from exceptions import InvalidPathError, InvalidConfigurationError

logger = logging.getLogger(__name__)

def validate_folder_path(path: str) -> Path:
    """
    Validate and resolve folder path
    
    Args:
        path: Folder path to validate
        
    Returns:
        Resolved Path object
        
    Raises:
        InvalidPathError: If path is invalid
    """
    if not path or not isinstance(path, str):
        raise InvalidPathError("Path must be a non-empty string")
    
    path_obj = Path(path)
    
    if not path_obj.exists():
        raise InvalidPathError(f"Path does not exist: {path}")
    
    if not path_obj.is_dir():
        raise InvalidPathError(f"Not a directory: {path}")
    
    return path_obj.resolve()

def validate_url(url: str, allowed_hosts: Optional[List[str]] = None) -> bool:
    """
    Validate URL format and check against whitelist
    
    Args:
        url: URL to validate
        allowed_hosts: List of allowed hosts/CIDR ranges
        
    Returns:
        True if valid
        
    Raises:
        InvalidConfigurationError: If URL is invalid
    """
    if not url or not isinstance(url, str):
        raise InvalidConfigurationError("URL must be a non-empty string")
    
    if not url.startswith(('http://', 'https://')):
        raise InvalidConfigurationError(
            f"Invalid URL format: {url}. Must start with http:// or https://"
        )
    
    parsed = urlparse(url)
    
    if not parsed.netloc:
        raise InvalidConfigurationError(f"Invalid URL: {url}")
    
    # Check against whitelist if provided
    if allowed_hosts:
        hostname = parsed.hostname
        if not hostname:
            raise InvalidConfigurationError(f"Cannot extract hostname from URL: {url}")
        
        allowed = False
        for allowed_host in allowed_hosts:
            # Check if it's a CIDR range
            if '/' in allowed_host:
                try:
                    network = ipaddress.ip_network(allowed_host, strict=False)
                    ip = ipaddress.ip_address(hostname)
                    if ip in network:
                        allowed = True
                        break
                except ValueError:
                    continue
            # Direct hostname match
            elif hostname == allowed_host or hostname.endswith(f'.{allowed_host}'):
                allowed = True
                break
        
        if not allowed:
            raise InvalidConfigurationError(
                f"Host {hostname} not in allowed list: {allowed_hosts}"
            )
    
    return True

def ensure_directory(path: str) -> Path:
    """
    Ensure directory exists, create if not
    
    Args:
        path: Directory path
        
    Returns:
        Path object
    """
    path_obj = Path(path)
    path_obj.mkdir(parents=True, exist_ok=True)
    return path_obj

def format_size(bytes_size: int) -> str:
    """
    Format bytes to human-readable size
    
    Args:
        bytes_size: Size in bytes
        
    Returns:
        Formatted string (e.g., "1.5 GB")
    """
    for unit in ['B', 'KB', 'MB', 'GB', 'TB']:
        if bytes_size < 1024.0:
            return f"{bytes_size:.2f} {unit}"
        bytes_size /= 1024.0
    return f"{bytes_size:.2f} PB"

def sanitize_filename(filename: str) -> str:
    """
    Sanitize filename for safe file system operations
    
    Args:
        filename: Original filename
        
    Returns:
        Sanitized filename
    """
    # Remove or replace invalid characters
    invalid_chars = '<>:"/\\|?*'
    for char in invalid_chars:
        filename = filename.replace(char, '_')
    
    # Limit length
    max_length = 255
    if len(filename) > max_length:
        name, ext = os.path.splitext(filename)
        name = name[:max_length - len(ext)]
        filename = name + ext
    
    return filename

def get_pdf_files(folder_path: Path) -> List[Path]:
    """
    Get all PDF files from a folder
    
    Args:
        folder_path: Path to folder
        
    Returns:
        List of PDF file paths
    """
    return sorted([
        file for file in folder_path.iterdir() 
        if file.suffix.lower() == '.pdf' and file.is_file()
    ])