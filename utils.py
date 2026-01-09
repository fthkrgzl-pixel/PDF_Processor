"""
Utility functions for PDF Processing System
"""

import os
import re
from pathlib import Path
from typing import List, Union


def validate_folder_path(folder_path: str) -> Path:
    """
    Validate and normalize folder path
    
    Args:
        folder_path: String path to folder
        
    Returns:
        Path object of validated folder
        
    Raises:
        FileNotFoundError: If folder doesn't exist
        PermissionError: If folder is not accessible
    """
    try:
        path = Path(folder_path).resolve()
        if not path.exists():
            raise FileNotFoundError(f"Folder does not exist: {folder_path}")
        if not path.is_dir():
            raise NotADirectoryError(f"Path is not a directory: {folder_path}")
        if not os.access(path, os.R_OK):
            raise PermissionError(f"No read access to folder: {folder_path}")
        return path
    except Exception as e:
        raise FileNotFoundError(f"Invalid folder path '{folder_path}': {e}")


def get_pdf_files(folder: Path) -> List[Path]:
    """
    Get all PDF files in a folder (recursive)
    
    Args:
        folder: Path object of folder to search
        
    Returns:
        List of Path objects for PDF files
    """
    pdf_files = []
    
    # Search recursively for .pdf files
    for file_path in folder.rglob("*.pdf"):
        if file_path.is_file():
            pdf_files.append(file_path)
    
    return sorted(pdf_files)  # Sort for consistent processing order


def ensure_directory(path: Union[str, Path]) -> Path:
    """
    Ensure directory exists and is writable
    
    Args:
        path: Path to directory
        
    Returns:
        Path object of created/validated directory
    """
    path = Path(path)
    try:
        if not path.exists():
            path.mkdir(parents=True, exist_ok=True)
        elif not path.is_dir():
            raise NotADirectoryError(f"Path exists but is not a directory: {path}")
        
        # Test write access
        test_file = path / "._test_write"
        try:
            test_file.touch()
            test_file.unlink()
        except PermissionError:
            raise PermissionError(f"No write access to directory: {path}")
        
        return path
    except Exception as e:
        raise OSError(f"Failed to ensure directory '{path}': {e}")


def sanitize_filename(filename: str) -> str:
    """
    Sanitize filename to remove unsafe characters
    
    Args:
        filename: Original filename
        
    Returns:
        Sanitized filename
    """
    # Remove or replace invalid characters for filesystems
    # Keep alphanumeric, spaces, underscores, hyphens, and dots
    sanitized = re.sub(r'[<>:"|?*]', '_', filename)
    # Remove leading/trailing whitespace and dots
    sanitized = sanitized.strip().strip('.')
    
    # Ensure not empty
    if not sanitized:
        sanitized = "unnamed_file"
    
    return sanitized


def format_bytes(bytes_value: int) -> str:
    """
    Format bytes into human readable format (KB, MB, GB)
    
    Args:
        bytes_value: Number of bytes
        
    Returns:
        Human readable string
    """
    for unit in ['B', 'KB', 'MB', 'GB']:
        if bytes_value < 1024.0:
            return f"{bytes_value:.1f} {unit}" if unit != 'B' else f"{bytes_value} {unit}"
        bytes_value /= 1024.0
    return f"{bytes_value:.1f} TB"


def is_url_valid(url: str, whitelist: Optional[List[str]] = None) -> bool:
    """
    Validate URL against whitelist and basic format requirements
    
    Args:
        url: URL to validate
        whitelist: List of allowed domains or IP addresses (optional)
        
    Returns:
        True if URL is valid, False otherwise
    """
    import re
    from urllib.parse import urlparse
    
    # Basic URL format validation
    url_pattern = re.compile(
        r'^https?://'  # http:// or https://
        r'(?:(?:[A-Z0-9](?:[A-Z0-9-]{0,61}[A-Z0-9])?\.)+[A-Z]{2,6}\.?'  # domain
        r'|localhost)'  # localhost
        r'|(?:\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}))'  # IP address
        r'(?:\:\d+)?'  # optional port
        r'(?:/?|[/?]\S+)$', re.IGNORECASE)
    
    if not url_pattern.match(url):
        return False
    
    # Parse URL components
    parsed = urlparse(url)
    hostname = parsed.hostname
    
    # Check whitelist if provided
    if whitelist:
        if hostname not in whitelist:
            return False
    
    # Additional checks
    if parsed.scheme not in ['http', 'https']:
        return False
    
    return True