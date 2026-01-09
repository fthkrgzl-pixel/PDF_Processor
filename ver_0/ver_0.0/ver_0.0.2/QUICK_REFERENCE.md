# Quick Reference Guide

## Module Overview

### Core Modules

| Module | Purpose | Key Classes/Functions |
|--------|---------|----------------------|
| `main.py` | Entry point, CLI interface | `main()`, `print_banner()` |
| `pdf_processor.py` | Main processing orchestration | `PDFProcessingSystem`, `ProcessingStats` |
| `pdf_extractor.py` | PDF text extraction | `PDFExtractor` |
| `vlm_client.py` | VLM API communication | `VLMClient` |
| `config_manager.py` | Configuration management | `ConfigManager` |
| `resource_checker.py` | Hardware detection | `HardwareResourceChecker` |
| `constants.py` | Configuration constants | All constants |
| `exceptions.py` | Custom exceptions | All exception classes |
| `utils.py` | Utility functions | Various helper functions |

## Module Dependencies

```
main.py
  ├── config_manager.py
  │     ├── constants.py
  │     └── exceptions.py
  │
  ├── pdf_processor.py
  │     ├── config_manager.py
  │     ├── resource_checker.py
  │     ├── vlm_client.py
  │     │     ├── constants.py
  │     │     ├── exceptions.py
  │     │     └── utils.py
  │     ├── pdf_extractor.py
  │     │     ├── constants.py
  │     │     ├── exceptions.py
  │     │     └── vlm_client.py
  │     ├── constants.py
  │     ├── exceptions.py
  │     └── utils.py
  │
  └── exceptions.py
```

## Quick Start Code Examples

### Example 1: Basic Usage

```python
from config_manager import ConfigManager
from pdf_processor import PDFProcessingSystem

# Initialize with default config
config = ConfigManager()
processor = PDFProcessingSystem(config)

# Setup extractor (traditional OCR)
processor.setup_extractor(use_vlm=False)

# Process folder
results = processor.process_folder(
    folder_path="./my_pdfs",
    method="traditional"
)

# Print summary and save
processor.print_summary()
processor.save_results(results, output_format="txt")
```

### Example 2: VLM Processing

```python
from config_manager import ConfigManager
from pdf_processor import PDFProcessingSystem

# Initialize
config = ConfigManager()
processor = PDFProcessingSystem(config)

# Setup VLM
if processor.setup_vlm("http://localhost:1234/v1"):
    processor.setup_extractor(use_vlm=True)
    
    # Process with VLM
    results = processor.process_folder(
        folder_path="./scanned_docs",
        method="vlm",
        max_workers=2
    )
    
    processor.save_results(results, output_format="json")
```

### Example 3: Custom Configuration

```python
from config_manager import ConfigManager
from pdf_processor import PDFProcessingSystem

# Create custom config
config = ConfigManager()
config.set('processing.dpi', 300)
config.set('processing.max_workers', 8)
config.set('lm_studio.timeout', 60)

# Save for future use
config.save_to_file("my_config.json")

# Use config
processor = PDFProcessingSystem(config)
processor.setup_extractor(use_vlm=False)

results = processor.process_folder("./pdfs", method="traditional")
```

### Example 4: Direct PDF Extraction

```python
from pathlib import Path
from pdf_extractor import PDFExtractor
from vlm_client import VLMClient

# Traditional extraction
extractor = PDFExtractor(dpi=200)
text = extractor.extract(Path("document.pdf"), method="traditional")
print(text)

# VLM extraction
vlm = VLMClient("http://localhost:1234/v1")
extractor_vlm = PDFExtractor(vlm_client=vlm, dpi=200)
text = extractor_vlm.extract(Path("scanned.pdf"), method="vlm")
print(text)
```

### Example 5: Hardware Detection

```python
from resource_checker import HardwareResourceChecker

checker = HardwareResourceChecker()
resources = checker.get_all_resources()

# Display formatted output
print(checker.format_resources())

# Get optimal workers
optimal = checker.get_optimal_workers()
print(f"Recommended workers: {optimal}")

# Access raw data
print(f"CPU cores: {resources['cpu']['count_logical']}")
print(f"RAM: {resources['system']['ram_total'] / (1024**3):.2f} GB")

if 'gpus' in resources:
    for gpu in resources['gpus']:
        print(f"GPU: {gpu['name']}")
```

### Example 6: Error Handling

```python
from config_manager import ConfigManager
from pdf_processor import PDFProcessingSystem
from exceptions import (
    PDFProcessingError,
    LMStudioConnectionError,
    PopperNotFoundError
)

try:
    config = ConfigManager()
    processor = PDFProcessingSystem(config)
    
    # Try VLM setup
    if not processor.setup_vlm():
        print("VLM not available, using traditional")
        processor.setup_extractor(use_vlm=False)
    else:
        processor.setup_extractor(use_vlm=True)
    
    results = processor.process_folder("./pdfs", method="vlm")
    
except LMStudioConnectionError:
    print("LM Studio not running. Start LM Studio and try again.")
    
except PopperNotFoundError:
    print("Poppler not installed. Install poppler or use traditional mode.")
    
except PDFProcessingError as e:
    print(f"Processing error: {e}")
    
except KeyboardInterrupt:
    print("Processing interrupted by user")
```

## Common Tasks

### Task: Process PDFs with custom DPI

```python
config = ConfigManager()
config.set('processing.dpi', 300)  # Higher quality

processor = PDFProcessingSystem(config)
processor.setup_extractor(use_vlm=False)
results = processor.process_folder("./pdfs", method="traditional")
```

### Task: Limit workers to avoid memory issues

```python
config = ConfigManager()
config.set('processing.max_workers', 2)  # Use only 2 workers

processor = PDFProcessingSystem(config)
results = processor.process_folder("./pdfs", method="traditional", max_workers=2)
```

### Task: Use remote LM Studio server

```python
config = ConfigManager()
processor = PDFProcessingSystem(config)

# Connect to remote server
processor.setup_vlm("http://192.168.1.100:1234/v1")
processor.setup_extractor(use_vlm=True)

results = processor.process_folder("./pdfs", method="vlm")
```

### Task: Batch process with progress tracking

```python
from pathlib import Path

config = ConfigManager()
processor = PDFProcessingSystem(config)
processor.setup_extractor(use_vlm=False)

# Process and watch progress in console
results = processor.process_folder(
    folder_path="./large_folder",
    method="traditional",
    max_workers=4
)

# Results are automatically displayed every 5 files
processor.print_summary()
```

### Task: Save results in both formats

```python
processor = PDFProcessingSystem()
processor.setup_extractor(use_vlm=False)

results = processor.process_folder("./pdfs", method="traditional")

# Save as text
processor.save_results(results, output_format="txt", output_path="results.txt")

# Save as JSON
processor.save_results(results, output_format="json", output_path="results.json")
```

## Configuration Reference

### config.json Structure

```json
{
  "lm_studio": {
    "base_url": "http://localhost:1234/v1",
    "timeout": 30,
    "max_retries": 3,
    "retry_delay": 2
  },
  "processing": {
    "dpi": 200,
    "max_workers": 4,
    "batch_size": 10,
    "image_format": "PNG"
  },
  "paths": {
    "output_dir": "output",
    "cache_dir": "cache",
    "log_file": "pdf_processing.log"
  },
  "api": {
    "max_tokens": 1000,
    "temperature": 0.1
  },
  "security": {
    "allowed_remote_hosts": ["localhost", "127.0.0.1"],
    "verify_ssl": true
  }
}
```

### Environment Variables

```bash
# Override config.json settings
export LM_STUDIO_URL="http://localhost:1234/v1"
export LM_STUDIO_TIMEOUT=60
export PDF_DPI=300
export MAX_WORKERS=8
export OUTPUT_DIR="./my_output"
export LOG_FILE="my_app.log"
```

## Constants Reference

### From constants.py

```python
# Image settings
DEFAULT_DPI = 200          # 72-600 range
IMAGE_FORMAT = "PNG"       # PNG, JPEG, etc.

# API settings
DEFAULT_TIMEOUT = 30       # seconds
DEFAULT_MAX_TOKENS = 1000
DEFAULT_TEMPERATURE = 0.1
API_RETRY_ATTEMPTS = 3
API_RETRY_DELAY = 2        # seconds

# Threading
DEFAULT_MAX_WORKERS = 4
MIN_WORKERS = 1
MAX_WORKERS = 16

# Processing
BATCH_SIZE = 10
PROGRESS_UPDATE_INTERVAL = 5  # Show progress every N files

# Status messages
STATUS_STOPPED = "[STOPPED]"
STATUS_NO_TEXT = "[NO TEXT EXTRACTED]"
STATUS_ERROR = "[ERROR]"
```

## Exception Hierarchy

```
Exception
  └── PDFProcessingError (base)
        ├── PopperNotFoundError
        ├── LMStudioConnectionError
        ├── VLMProcessingError
        ├── InvalidConfigurationError
        ├── InvalidPathError
        └── RemoteServerError
```

## Utility Functions Reference

### From utils.py

```python
# Path validation
validate_folder_path(path: str) -> Path
validate_url(url: str, allowed_hosts: List[str]) -> bool

# File operations
ensure_directory(path: str) -> Path
get_pdf_files(folder_path: Path) -> List[Path]
sanitize_filename(filename: str) -> str

# Formatting
format_size(bytes_size: int) -> str
```

## Testing Commands

```bash
# Test all modules
python test_system.py

# Test individual components
python -c "from config_manager import ConfigManager; print(ConfigManager())"
python -c "from resource_checker import HardwareResourceChecker; HardwareResourceChecker().get_all_resources()"
python -c "from vlm_client import VLMClient; VLMClient('http://localhost:1234/v1').test_connection()"

# Run with custom config
python main.py --config my_config.json  # If you add argparse support

# Check dependencies
pip list | grep -E "PyPDF2|pdf2image|openai|psutil"
```

## Troubleshooting Quick Fixes

### Import Error
```bash
pip install -r requirements.txt
```

### Poppler Not Found
```bash
# Windows: Download and add to PATH
# Linux: sudo apt install poppler-utils
# macOS: brew install poppler
```

### LM Studio Connection Failed
```bash
# Check if server is running
curl http://localhost:1234/v1/models

# Start LM Studio and load a VLM model
```

### Out of Memory
```python
config.set('processing.dpi', 150)  # Lower DPI
config.set('processing.max_workers', 2)  # Fewer workers
```

### Permission Denied
```bash
# Windows: Run as Administrator
# Linux: chmod +x run.sh
# Check file permissions: ls -la
```