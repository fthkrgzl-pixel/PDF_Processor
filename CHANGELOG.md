# Changelog

All notable changes to the PDF Processing System will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [2.0.0] - 2025-01-XX

### 🎉 Major Rewrite

Complete rewrite of the PDF processing system with production-ready architecture.

### ✨ Added

**Architecture & Design:**
- Modular architecture with separated concerns
- Configuration file support (JSON)
- Environment variable overrides
- Custom exception hierarchy
- Comprehensive logging system
- Type hints throughout codebase

**Processing Features:**
- Improved parallel processing with ThreadPoolExecutor
- Graceful shutdown handling (Ctrl+C safe)
- Processing statistics tracking
- Progress indicators
- Automatic worker count optimization
- Batch processing support

**VLM Integration:**
- Dedicated VLM client with retry logic
- Exponential backoff for failed requests
- Connection testing before processing
- Better error messages
- Automatic fallback to traditional OCR

**Resource Management:**
- Multi-vendor GPU detection (NVIDIA, AMD, Intel)
- CUDA/ROCm/OpenVINO detection
- System resource monitoring
- Optimal worker calculation
- Memory-aware processing

**Security:**
- URL validation with whitelist support
- CIDR range support for allowed hosts
- SSL certificate verification
- Input path validation
- Safe filename sanitization

**User Experience:**
- Interactive CLI with guided setup
- Better progress reporting
- Detailed error messages
- Processing summary statistics
- Configurable output formats (TXT/JSON)

**Developer Experience:**
- Comprehensive documentation
- Example configuration files
- Test script for system validation
- Launch scripts for Windows/Linux/macOS
- Inline code documentation

### 🔧 Changed

**Breaking Changes:**
- Complete API redesign
- New configuration format
- Different file structure
- Updated dependencies

**Improvements:**
- Fixed queue architecture issues
- Better memory management
- More robust error handling
- Improved logging
- Platform-independent code
- Better resource cleanup

### 🐛 Fixed

- Queue blocking issue in parallel processing
- Memory leaks in image conversion
- Platform-specific GPU detection failures
- Race conditions in stop flag handling
- Inconsistent error handling
- Missing dependencies in requirements.txt

### 🗑️ Removed

- Dead code in remote VLM method
- Unused torch dependencies
- Hardcoded configuration values
- Magic numbers throughout code

### 📝 Documentation

- Complete README rewrite
- Architecture documentation
- Configuration guide
- Troubleshooting section
- Performance benchmarks
- Security guidelines

### 🔒 Security

- Fixed arbitrary URL execution vulnerability
- Added URL whitelist validation
- Improved input sanitization
- SSL verification by default
- Path traversal protection

---

## [1.0.0] - 2025-01-XX (Original Version)

### Initial Release

**Features:**
- Basic PDF text extraction with PyPDF2
- LM Studio VLM integration
- Parallel processing with ThreadPoolExecutor
- GPU type detection (CUDA, ROCm, MPS, OpenVINO, Vulkan)
- Queue-based VLM request management
- Ctrl+C graceful shutdown
- Progress reporting
- JSON/TXT output formats

**Known Issues:**
- Queue architecture blocks parallel processing
- Limited error handling
- Hardcoded configuration
- Platform-specific GPU detection issues
- Memory management concerns
- Security vulnerabilities in URL handling

---

## Migration Guide: v1.0 → v2.0

### Configuration Changes

**Old (v1.0):** Hardcoded values
```python
dpi = 200
max_workers = 1
base_url = "http://localhost:1234/v1"
```

**New (v2.0):** Configuration file
```json
{
  "processing": {
    "dpi": 200,
    "max_workers": 4
  },
  "lm_studio": {
    "base_url": "http://localhost:1234/v1"
  }
}
```

### API Changes

**Old (v1.0):**
```python
processor = PDFProcessingSystem()
results = processor.process_pdf_folder(
    folder_path="./pdfs",
    use_local_vlm=True
)
```

**New (v2.0):**
```python
config = ConfigManager()
processor = PDFProcessingSystem(config)
processor.setup_vlm()
processor.setup_extractor(use_vlm=True)
results = processor.process_folder(
    folder_path="./pdfs",
    method="vlm"
)
```

### File Structure Changes

**Old (v1.0):**
```
main.py (3000+ lines)
MultiVendor_Resource_Checker.py
```

**New (v2.0):**
```
main.py                  # Entry point (~200 lines)
pdf_processor.py         # Core system
pdf_extractor.py         # Extraction logic
vlm_client.py           # VLM API client
config_manager.py       # Configuration
resource_checker.py     # Hardware detection
constants.py            # Constants
exceptions.py           # Custom exceptions
utils.py                # Utilities
config.json             # Configuration file
```

### Installation Changes

**Old (v1.0):** Manual dependency installation

**New (v2.0):** Automated setup scripts
```bash
# Windows
run.bat

# Linux/macOS
chmod +x run.sh
./run.sh
```

---

## Roadmap

### [2.1.0] - Planned

**Features:**
- Web interface (FastAPI)
- REST API for remote processing
- Database support for result storage
- Document comparison tool
- OCR quality assessment
- Multiple VLM provider support

**Improvements:**
- Streaming processing for large PDFs
- Incremental results saving
- Resume interrupted processing
- Better caching system
- Performance profiling tools

### [2.2.0] - Future

**Features:**
- Docker containerization
- Kubernetes deployment support
- Cloud storage integration (S3, Azure, GCS)
- Webhook notifications
- Scheduled processing
- Multi-language support

**Improvements:**
- Machine learning for extraction quality
- Adaptive DPI selection
- Smart worker allocation
- Cost estimation tool
- Batch optimization

---

## Support

For bug reports and feature requests, please create an issue on GitHub.