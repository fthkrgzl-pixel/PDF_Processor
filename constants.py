"""
Constants for PDF Processing System
"""

# Status constants
STATUS_NO_TEXT = "No text extracted"
STATUS_ERROR = "Processing error"
STATUS_STOPPED = "Processing stopped"

# Default values
DEFAULT_DPI = 200
DEFAULT_LOG_FILE = "processing.log"
LOG_FORMAT = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
LOG_DATE_FORMAT = "%Y-%m-%d %H:%M:%S"
HISTORY_LOG_FILE = "processed_files.log"


# Progress tracking
PROGRESS_UPDATE_INTERVAL = 5

# Image format
IMAGE_FORMAT = "PNG"
VLM_MAX_DIMENSION = 1024


# Priority list of preferred VLM models (ordered by preference)
VLM_MODEL_PRIORITY_LIST = ["qwen/qwen3-vl-8b", "qwen3-vl-8b", "mineru2.5-2509-1.2b", "paddleocr-vl-half-pured", "granite-docling-258m", "allenai/olmocr-2-7b", "olmocr-2-7b", "llava-1.5", "llava-next", "qwen-vl", "phi3-vision"]

# Supported extraction methods
EXTRACTION_METHODS = ["traditional", "vlm"]

# Configuration defaults
DEFAULT_CONFIG = {
    "processing": {
        "dpi": DEFAULT_DPI,
        "max_workers": 4
    },
    "lm_studio": {
        "base_url": "http://localhost:1234/v1",
        "timeout": 300,
        "max_retries": 3,
        "retry_delay": 2
    },
    "paths": {
        "log_file": DEFAULT_LOG_FILE,
        "output_dir": "results"
    },
    "security": {
        "verify_ssl": True
    },
    "api": {
        "max_tokens": 4096
    },
    "model_priority_list": VLM_MODEL_PRIORITY_LIST
}