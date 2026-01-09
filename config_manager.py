"""
Configuration manager for PDF Processing System
Loads configuration from config.json and supports environment variable overrides
"""

import os
import json
from pathlib import Path
from typing import Any, Optional

from constants import DEFAULT_CONFIG

class ConfigManager:
    """
    Configuration manager that loads settings from config.json and supports
    environment variable overrides.
    """
    
    def __init__(self, config_file: str = "config.json"):
        self.config_file = Path(config_file)
        self._config = self._load_config()
    
    def _load_config(self) -> dict:
        """Load configuration from file or use defaults if file doesn't exist"""
        try:
            if self.config_file.exists():
                with open(self.config_file, 'r', encoding='utf-8') as f:
                    config = json.load(f)
                    # Merge with default config to ensure all keys exist
                    return self._merge_with_defaults(config)
            else:
                print(f"Config file {self.config_file} not found. Using defaults.")
                return DEFAULT_CONFIG.copy()
        except Exception as e:
            print(f"Error loading config: {e}. Using defaults.")
            return DEFAULT_CONFIG.copy()
    
    def _merge_with_defaults(self, user_config: dict) -> dict:
        """Merge user configuration with default values to ensure all keys exist"""
        merged = DEFAULT_CONFIG.copy()
        
        # Merge processing section
        if "processing" in user_config:
            merged["processing"] = {**merged["processing"], **user_config["processing"]}
        
        # Merge lm_studio section
        if "lm_studio" in user_config:
            merged["lm_studio"] = {**merged["lm_studio"], **user_config["lm_studio"]}
        
        # Merge paths section
        if "paths" in user_config:
            merged["paths"] = {**merged["paths"], **user_config["paths"]}
        
        # Merge security section
        if "security" in user_config:
            merged["security"] = {**merged["security"], **user_config["security"]}

        # Merge api section
        if "api" in user_config:
            merged["api"] = {**merged["api"], **user_config["api"]}
        
        return merged
    
    def get(self, key_path: str, default: Any = None) -> Any:
        """
        Get configuration value using dot notation (e.g., "processing.dpi")
        Supports environment variable overrides (uppercase with underscores)
        
        Args:
            key_path: Dot-separated path to config value
            default: Default value if key not found
            
        Returns:
            Config value or default
        """
        keys = key_path.split('.')
        current = self._config
        
        # Traverse the nested dictionary
        for key in keys:
            if isinstance(current, dict) and key in current:
                current = current[key]
            else:
                return default
        
        # Check for environment variable override (uppercase with underscores)
        env_key = key_path.upper().replace('.', '_')
        if env_key in os.environ:
            value = os.environ[env_key]
            # Try to convert string values to appropriate types
            if isinstance(current, bool):
                return value.lower() in ('true', '1', 'yes', 'on')
            elif isinstance(current, int):
                try:
                    return int(value)
                except ValueError:
                    pass
            elif isinstance(current, float):
                try:
                    return float(value)
                except ValueError:
                    pass
            
            # Return as string for other types
            return value
        
        return current
    
    def set(self, key_path: str, value: Any) -> None:
        """
        Set configuration value (for runtime modifications)
        
        Args:
            key_path: Dot-separated path to config value
            value: Value to set
        """
        keys = key_path.split('.')
        current = self._config
        
        # Traverse to the parent of the target key
        for key in keys[:-1]:
            if isinstance(current, dict) and key in current:
                current = current[key]
            else:
                raise KeyError(f"Path {key_path} not found")
        
        # Set the final value
        last_key = keys[-1]
        if isinstance(current, dict):
            current[last_key] = value
        else:
            raise KeyError(f"Cannot set value at path {key_path}")
    
    def save(self) -> None:
        """Save current configuration to config.json file"""
        try:
            with open(self.config_file, 'w', encoding='utf-8') as f:
                json.dump(self._config, f, indent=2, ensure_ascii=False)
            print(f"Configuration saved to {self.config_file}")
        except Exception as e:
            print(f"Error saving configuration: {e}")