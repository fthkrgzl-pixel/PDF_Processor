"""
Configuration management for PDF Processing System
"""

import json
import os
from pathlib import Path
from typing import Any, Dict, Optional
import logging

from constants import *
from exceptions import InvalidConfigurationError

logger = logging.getLogger(__name__)

class ConfigManager:
    """Manages configuration from file and environment variables"""
    
    DEFAULT_CONFIG = {
        "lm_studio": {
            "base_url": "http://localhost:1234/v1",
            "timeout": DEFAULT_TIMEOUT,
            "max_retries": API_RETRY_ATTEMPTS,
            "retry_delay": API_RETRY_DELAY
        },
        "processing": {
            "dpi": DEFAULT_DPI,
            "max_workers": DEFAULT_MAX_WORKERS,
            "batch_size": BATCH_SIZE,
            "image_format": IMAGE_FORMAT
        },
        "paths": {
            "output_dir": DEFAULT_OUTPUT_DIR,
            "cache_dir": DEFAULT_CACHE_DIR,
            "log_file": DEFAULT_LOG_FILE
        },
        "api": {
            "max_tokens": DEFAULT_MAX_TOKENS,
            "temperature": DEFAULT_TEMPERATURE
        },
        "security": {
            "allowed_remote_hosts": ["localhost", "127.0.0.1"],
            "verify_ssl": True
        }
    }
    
    def __init__(self, config_path: Optional[str] = None):
        """
        Initialize configuration manager
        
        Args:
            config_path: Path to config.json file
        """
        self.config = self._deep_copy_dict(self.DEFAULT_CONFIG)
        
        # Load from file if exists
        if config_path and Path(config_path).exists():
            self.load_from_file(config_path)
        elif Path("config.json").exists():
            self.load_from_file("config.json")
        
        # Override with environment variables
        self.load_from_env()
        
        # Validate configuration
        self.validate()
    
    def _deep_copy_dict(self, d: Dict) -> Dict:
        """Deep copy a dictionary"""
        import copy
        return copy.deepcopy(d)
    
    def load_from_file(self, config_path: str):
        """Load configuration from JSON file"""
        try:
            with open(config_path, 'r') as f:
                file_config = json.load(f)
                self._merge_config(file_config)
            logger.info(f"Loaded configuration from {config_path}")
        except json.JSONDecodeError as e:
            logger.error(f"Invalid JSON in config file: {e}")
            raise InvalidConfigurationError(f"Invalid JSON in config file: {e}")
        except Exception as e:
            logger.error(f"Failed to load config file: {e}")
            raise InvalidConfigurationError(f"Failed to load config file: {e}")
    
    def load_from_env(self):
        """Load configuration from environment variables"""
        # LM Studio settings
        if url := os.getenv('LM_STUDIO_URL'):
            self.config['lm_studio']['base_url'] = url
        
        if timeout := os.getenv('LM_STUDIO_TIMEOUT'):
            try:
                self.config['lm_studio']['timeout'] = int(timeout)
            except ValueError:
                logger.warning(f"Invalid LM_STUDIO_TIMEOUT: {timeout}")
        
        # Processing settings
        if dpi := os.getenv('PDF_DPI'):
            try:
                self.config['processing']['dpi'] = int(dpi)
            except ValueError:
                logger.warning(f"Invalid PDF_DPI: {dpi}")
        
        if workers := os.getenv('MAX_WORKERS'):
            try:
                self.config['processing']['max_workers'] = int(workers)
            except ValueError:
                logger.warning(f"Invalid MAX_WORKERS: {workers}")
        
        # Paths
        if output_dir := os.getenv('OUTPUT_DIR'):
            self.config['paths']['output_dir'] = output_dir
        
        if log_file := os.getenv('LOG_FILE'):
            self.config['paths']['log_file'] = log_file
    
    def _merge_config(self, new_config: Dict[str, Any]):
        """Recursively merge new config into existing config"""
        for key, value in new_config.items():
            if key in self.config and isinstance(value, dict) and isinstance(self.config[key], dict):
                self._merge_dict(self.config[key], value)
            else:
                self.config[key] = value
    
    def _merge_dict(self, base: Dict, update: Dict):
        """Merge update dict into base dict"""
        for key, value in update.items():
            if key in base and isinstance(value, dict) and isinstance(base[key], dict):
                self._merge_dict(base[key], value)
            else:
                base[key] = value
    
    def validate(self):
        """Validate configuration values"""
        # Validate DPI
        dpi = self.config['processing']['dpi']
        if not (MIN_DPI <= dpi <= MAX_DPI):
            raise InvalidConfigurationError(
                f"DPI must be between {MIN_DPI} and {MAX_DPI}, got {dpi}"
            )
        
        # Validate workers
        workers = self.config['processing']['max_workers']
        if not (MIN_WORKERS <= workers <= MAX_WORKERS):
            raise InvalidConfigurationError(
                f"Workers must be between {MIN_WORKERS} and {MAX_WORKERS}, got {workers}"
            )
        
        # Validate timeout
        timeout = self.config['lm_studio']['timeout']
        if timeout <= 0:
            raise InvalidConfigurationError(f"Timeout must be positive, got {timeout}")
        
        # Validate batch size
        batch_size = self.config['processing']['batch_size']
        if batch_size <= 0:
            raise InvalidConfigurationError(f"Batch size must be positive, got {batch_size}")
    
    def get(self, key_path: str, default: Any = None) -> Any:
        """
        Get configuration value by dot-separated path
        
        Args:
            key_path: Dot-separated path (e.g., 'lm_studio.base_url')
            default: Default value if not found
            
        Returns:
            Configuration value
        """
        keys = key_path.split('.')
        value = self.config
        
        for key in keys:
            if isinstance(value, dict) and key in value:
                value = value[key]
            else:
                return default
        
        return value
    
    def set(self, key_path: str, value: Any):
        """
        Set configuration value by dot-separated path
        
        Args:
            key_path: Dot-separated path (e.g., 'lm_studio.base_url')
            value: Value to set
        """
        keys = key_path.split('.')
        config = self.config
        
        for key in keys[:-1]:
            if key not in config:
                config[key] = {}
            config = config[key]
        
        config[keys[-1]] = value
    
    def save_to_file(self, config_path: str = "config.json"):
        """Save current configuration to file"""
        try:
            with open(config_path, 'w') as f:
                json.dump(self.config, f, indent=2)
            logger.info(f"Saved configuration to {config_path}")
        except Exception as e:
            logger.error(f"Failed to save config: {e}")
            raise InvalidConfigurationError(f"Failed to save config: {e}")
    
    def __repr__(self):
        return f"ConfigManager({json.dumps(self.config, indent=2)})"