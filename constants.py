"""
Configuration constants for PDF Processing System
"""

# Image processing
DEFAULT_DPI = 200
MIN_DPI = 72
MAX_DPI = 600
IMAGE_FORMAT = "PNG"

# API settings
DEFAULT_TIMEOUT = 30
DEFAULT_MAX_TOKENS = 1000
DEFAULT_TEMPERATURE = 0.1
API_RETRY_ATTEMPTS = 3
API_RETRY_DELAY = 2  # seconds

# Threading
DEFAULT_MAX_WORKERS = 4
MIN_WORKERS = 1
MAX_WORKERS = 16

# Queue settings
QUEUE_TIMEOUT = 1  # seconds
QUEUE_JOIN_TIMEOUT = 60  # seconds

# Processing
BATCH_SIZE = 10
PROGRESS_UPDATE_INTERVAL = 5  # files

# File paths
DEFAULT_OUTPUT_DIR = "output"
DEFAULT_CACHE_DIR = "cache"
DEFAULT_LOG_FILE = "pdf_processing.log"

# VLM prompt
VLM_EXTRACTION_PROMPT = "Extract all readable text from this image. Return only the text content without any additional comments."

# Status messages
STATUS_STOPPED = "[STOPPED]"
STATUS_NO_TEXT = "[NO TEXT EXTRACTED]"
STATUS_ERROR = "[ERROR]"

# Logging
LOG_FORMAT = '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
LOG_DATE_FORMAT = '%Y-%m-%d %H:%M:%S'