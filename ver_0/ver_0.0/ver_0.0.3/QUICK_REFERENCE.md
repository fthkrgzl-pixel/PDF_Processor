# Quick Reference Guide (v0.0.3)

## Module Overview

### Core Modules

| Module | Purpose | Key Classes/Functions |
|--------|---------|----------------------|
| `main.py` | Entry point, CLI interface | `main()`, `print_banner()` |
| `pdf_processor.py` | Main processing orchestration | `PDFProcessingSystem`, `ProcessingStats` |
| `pdf_extractor.py` | VLM & OCR Logic (Self-Healing) | `PDFExtractor` |
| `vlm_client.py` | LM Studio API & Text Cleanup | `VLMClient` |
| `config_manager.py` | Configuration management | `ConfigManager` |
| `resource_checker.py` | Hardware detection & Tuning | `HardwareResourceChecker` |

## Module Dependencies

```
main.py
  ├── pdf_processor.py  (Orchestrator)
  │     ├── vlm_client.py       (AI Cleanup)
  │     ├── pdf_extractor.py    (Extraction + Self-Healing)
  │     │     ├── vlm_client.py (VLM Querying)
  │     │     └── fitz          (PyMuPDF - Rendering)
  │     ├── resource_checker.py (Hardware Info)
  │     └── config_manager.py
  └── utils.py
```

## Quick Start Code Examples

### Example 1: Basic Usage (Traditional OCR)

```python
from config_manager import ConfigManager
from pdf_processor import PDFProcessingSystem

# Initialize
config = ConfigManager()
processor = PDFProcessingSystem(config)

# Setup extractor (uses PyMuPDF + PyPDF2)
processor.setup_extractor(use_vlm=False)

# Process folder
results = processor.process_folder(
    folder_path="./my_pdfs",
    method="traditional"
)
```

### Example 2: VLM Processing with AI Cleanup

```python
from config_manager import ConfigManager
from pdf_processor import PDFProcessingSystem

processor = PDFProcessingSystem()

# Connect to LM Studio
if processor.setup_vlm("http://localhost:1234/v1"):
    processor.setup_extractor(use_vlm=True)
    
    # Process with VLM + Cleanup
    results = processor.process_folder(
        folder_path="./scanned_docs",
        method="vlm",
        enable_cleanup=True  # Fixes typos/formatting
    )
```

### Example 3: Smart Resume Logic

```python
# The system automatically tracks processed files in 'output/processed_history.log'
# If you interrupt this script and run it again, it will skip files 
# that are already in the history log.

processor.process_folder("./huge_dataset", method="vlm")
# > Found 1000 files
# > Skipping 500 already processed files
# > Processing remaining 500...
```

### Example 4: Direct PDF Extraction (Custom Scripting)

```python
from pathlib import Path
from pdf_extractor import PDFExtractor
from vlm_client import VLMClient

# Initialize VLM Client
vlm = VLMClient("http://localhost:1234/v1")

# Initialize Extractor with Self-Healing enabled by default
extractor = PDFExtractor(vlm_client=vlm, dpi=200)

# Extract
text = extractor.extract(Path("invoice.pdf"), method="vlm")
print(text)
```

## Configuration Reference (`config.json`)

```json
{
  "lm_studio": {
    "base_url": "http://localhost:1234/v1",
    "timeout": 300,        // Increased for heavy models (v0.0.3 change)
    "max_retries": 3,
    "retry_delay": 2
  },
  "processing": {
    "dpi": 200,            // Base DPI (will auto-downscale on crash)
    "max_workers": 4,      // Traditional mode only. VLM uses 1 worker.
    "image_format": "PNG"
  },
  "paths": {
    "output_dir": "output",
    "log_file": "pdf_processing.log"
  }
}
```

## Self-Healing Mechanism (New in 0.0.3)

The `PDFExtractor` now implements a robust retry loop for VLM processing:

1.  **Attempt 1**: Process page at full resolution (e.g., 1024px).
2.  **IF GPU Crash (`ErrorDeviceLost`)**:
    *   Log warning.
    *   **Action**: Resize image to 75% (768px).
    *   **Retry**: Send smaller image to model.
3.  **IF Model Stalls/Fails repeatedly**:
    *   **Action**: Blacklist current model for this page.
    *   **Retry**: Switch to next available model in LM Studio.

## Exception Hierarchy

```
Exception
  └── PDFProcessingError
        ├── VLMConnectionError   (Server down/unreachable)
        ├── VLMDeviceLostError   (GPU Crash/OOM - triggers self-healing)
        ├── InvalidConfigurationError
        └── FileAccessError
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
processor = PDFProcessingSystem()

# Connect to remote server
processor.setup_vlm("http://192.168.1.100:1234/v1")
processor.setup_extractor(use_vlm=True)

results = processor.process_folder("./pdfs", method="vlm")
```

### Task: Process with AI cleanup enabled

```python
processor = PDFProcessingSystem()
processor.setup_vlm("http://localhost:1234/v1")
processor.setup_extractor(use_vlm=True)

results = processor.process_folder(
    folder_path="./pdfs",
    method="vlm",
    enable_cleanup=True  # Fixes typos and formatting
)
```

### Task: Save results in both formats

```python
processor = PDFProcessingSystem()
processor.setup_extractor(use_vlm=False)

results = processor.process_folder("./pdfs", method="traditional")

# Save as text
processor.save_results(results, output_format="txt")

# Save as JSON
processor.save_results(results, output_format="json")
```

## Constants Reference

### From `constants.py`

```python
# Status constants
STATUS_NO_TEXT = "No text extracted"
STATUS_ERROR = "Processing error"
STATUS_STOPPED = "Processing stopped"

# Image settings
DEFAULT_DPI = 200
IMAGE_FORMAT = "PNG"
VLM_MAX_DIMENSION = 1024  # Starting resolution for VLM

# Processing
PROGRESS_UPDATE_INTERVAL = 5  # Show progress every N files
HISTORY_LOG_FILE = "processed_files.log"

# VLM Model Priority (tried in order)
VLM_MODEL_PRIORITY_LIST = [
    "qwen/qwen3-vl-8b",
    "qwen3-vl-8b",
    "allenai/olmocr-2-7b",
    "olmocr-2-7b",
    "llava-1.5",
    "llava-next",
    "qwen-vl",
    "phi3-vision"
]

# Extraction methods
EXTRACTION_METHODS = ["traditional", "vlm"]
```

## Utility Functions Reference

### From `utils.py`

```python
# Path validation
validate_folder_path(path: str) -> Path
  # Validates and normalizes folder path
  # Raises: FileNotFoundError, PermissionError

get_pdf_files(folder: Path) -> List[Path]
  # Get all PDF files in folder (recursive)
  # Returns sorted list for consistent processing

# Directory operations
ensure_directory(path: Union[str, Path]) -> Path
  # Creates directory if needed, validates write access
  # Raises: OSError, PermissionError

# File operations
sanitize_filename(filename: str) -> str
  # Removes unsafe characters from filenames
  # Replaces invalid chars with underscores

# Formatting
format_bytes(bytes_value: int) -> str
  # Converts bytes to human-readable format (KB, MB, GB)

# URL validation
is_url_valid(url: str, whitelist: Optional[List[str]]) -> bool
  # Validates URL format and checks against whitelist
```

## API Reference

### PDFProcessingSystem

```python
class PDFProcessingSystem:
    def __init__(self, config: Optional[ConfigManager] = None)
    
    def setup_vlm(self, base_url: Optional[str] = None) -> bool
        # Returns True if connection successful
    
    def setup_extractor(self, use_vlm: bool = False)
    
    def process_folder(
        self,
        folder_path: str,
        method: str = "traditional",
        max_workers: Optional[int] = None,
        enable_cleanup: bool = False
    ) -> Dict[str, str]
        # Returns: {filename: extracted_text}
    
    def print_summary()
        # Prints processing statistics
    
    def save_results(
        self,
        results: Dict[str, str],
        output_format: str = "txt",
        output_path: Optional[str] = None
    )
```

### PDFExtractor

```python
class PDFExtractor:
    def __init__(
        self,
        vlm_client: Optional[VLMClient] = None,
        dpi: int = DEFAULT_DPI,
        stop_callback: Optional[callable] = None
    )
    
    def extract(self, pdf_path: Path, method: str = "traditional") -> str
        # Main extraction method
    
    def extract_traditional(self, pdf_path: Path) -> str
        # PyPDF2-based extraction
    
    def extract_with_vlm(self, pdf_path: Path) -> str
        # VLM-based extraction with self-healing
```

### VLMClient

```python
class VLMClient:
    def __init__(
        self,
        base_url: str,
        timeout: int = 30,
        max_retries: int = 3,
        retry_delay: float = 2.0,
        verify_ssl: bool = True,
        stop_callback: Optional[callable] = None
    )
    
    def test_connection() -> bool
        # Test VLM server availability
    
    def extract_text_from_image(
        self,
        image_b64: str,
        excluded_models: Optional[list] = None
    ) -> str
        # Extract text from base64 image
    
    def cleanup_text(self, text: str) -> str
        # AI-powered text cleanup (streaming)
    
    def get_available_models() -> list
        # Get list of loaded models from server
```

## Testing Commands

```bash
# Test all modules
python test_system.py

# Test individual components
python -c "from config_manager import ConfigManager; print(ConfigManager())"
python -c "from resource_checker import HardwareResourceChecker; HardwareResourceChecker().get_all_resources()"
python -c "from vlm_client import VLMClient; VLMClient('http://localhost:1234/v1').test_connection()"

# Check dependencies
pip list | grep -E "PyPDF2|PyMuPDF|psutil|requests|Pillow"

# Verify PyMuPDF installation
python -c "import fitz; print(f'PyMuPDF version: {fitz.version}')"
```

## Troubleshooting

### "System tests failed"
*   **Fix**: Run `pip install pymupdf requests`. Poppler is **NOT** required anymore.

### "VLM processing is slow"
*   **Fix**: This is normal for heavy models. Ensure `lm_studio.timeout` is set to `300` or more in `config.json`.

### "GPU runs out of memory"
*   **Fix**: Use the adaptive downscaling feature. If it still crashes, manually lower `processing.dpi` to `150` in config.

### Import Error: "No module named 'fitz'"
*   **Fix**: Install PyMuPDF: `pip install pymupdf`

### "Permission denied" when saving results
*   **Fix**: Check write permissions on `output/` directory. On Linux: `chmod +w output/`

### VLM returns empty text
*   **Fix**: 
    1. Check if model is vision-capable (not text-only)
    2. Verify model is loaded in LM Studio
    3. Check `lm_studio.log` for errors
