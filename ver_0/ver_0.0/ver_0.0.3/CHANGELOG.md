# Changelog

All notable changes to the PDF Processing System will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/0.0.1/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v0.0.2.html).

## [0.0.3] - 2025-12-21

### 🚀 New Features

**AI Text Cleanup:**
- **Real-time Cleaning**: Optionally cleans extracted text immediately after processing each file using an LLM.
- **Streaming Support**: Uses HTTP streaming to prevent timeouts on long documents, ensuring reliable processing for large files.
- **Hybrid Persona**: Optimized "Professional Academic Editor" prompt that fixes typos and formatting without altering content or adding conversational filler.
- **Encoding Fix**: Forced UTF-8 decoding during streaming to prevent mojibake (e.g., `Ã©` -> `é`) artifacts on Windows.

**Hardware Resilience (Self-Healing):**
- **Adaptive Downscaling**: Automatically reduces image resolution (1024px -> 768px -> 576px) if the GPU crashes (`ErrorDeviceLost`) during VLM extraction.
- **Model Auto-Fallback**: If a prioritized model (e.g., `olmocr`) crashes repeatedly even after downscaling, the system automatically blacklists it for that page and retries with the next best model (e.g., `qwen`) to ensure completion.
- **Universal Model Support**: "Hardware Agnostic" design allows using heavy models on smaller GPUs with graceful degradation.

**Process Control:**
- **Smart Resume**: Automatically skips files that have already been processed (tracked in `processed_files.log`), allowing seamlessly resuming interrupted jobs.
- **Incremental Saving**: Saves each file's result immediately to disk (`filename.txt`) instead of waiting for the entire batch to finish.
- **Partial Result Saving**: Extracted text is now saved even if the user interrupts processing with `Ctrl+C`.
- **Graceful Shutdown**: Improved signal handling ensures all threads clean up properly on exit.

### 🛠️ Changes

**Core Engine:**
- **PyMuPDF Migration**: Replaced `pdf2image` (Poppler) with `fitz` (PyMuPDF) for faster, built-in PDF rendering. No external binary installation is required anymore.
- **Leaner Dependencies**: Removed `openai` and `urllib3` from `requirements.txt` (now using lightweight raw `requests`).
- **Config Overlay**: Fixed `config.json` loading to correctly override default constants.

**Scripts & Tests:**
- **Simplified Setup**: `run.sh` and `run.bat` no longer check for Poppler binaries.
- **Standardized Tests**: `test_system.py` updated to check for `fitz` and removed obsolete Poppler tests.
- **Model Listing**: `test_system.py` now lists all available model IDs from local LM Studio server.

### 🐛 Fixed

- **GPU Crash Loop**: Fixed logic where `vlm_client` would retry the exact same failing request on `DeviceLost` instead of triggering fallback.
- **Character Encoding**: Fixed Windows-1252 artifacts in saved text files by enforcing UTF-8 encoding on write.
- **Import Errors**: Fixed missing `time` module import in extraction logic that caused crashes during retry.
- **Timeout Management**: Increased default VLM timeout to 300s to accommodate heavy model processing time.

### 📂 File Structure (v0.0.3)

```
# Core System
main.py                  # Entry Point
pdf_processor.py         # Orchestration Engine
pdf_extractor.py         # Extraction Logic
vlm_client.py            # VLM Client
config_manager.py        # Config Loader
resource_checker.py      # Hardware Detection
constants.py             # System Constants
exceptions.py            # Error Definitions
utils.py                 # Common Utilities

# Configuration & Scripts
config.json              # Config File
requirements.txt         # Dependencies
run.bat                  # Windows Launcher
run.sh                   # Unix Launcher
test_system.py           # Diagnostic Tool

# Artifacts
output/                  # Results Directory
*.log                    # System Logs
```

### ⬆️ Upgrading from v0.0.2

No breaking configuration changes, but dependency updates are required.

1.  **Update Python Packages**:
    ```bash
    pip install -r requirements.txt
    ```
    *(This installs `pymupdf` and removes `openai`/`pdf2image`)*

2.  **System Cleanup (Optional)**:
    - You can safely uninstall **Poppler**. It is no longer used.
    - `run.sh` / `run.bat` have been updated to reflect this.

3.  **Config**: check `config.json`. Recommended `vlm_timeout` is now **300** (was 30).

---

## [0.0.2] - 2025-12-XX

### 🎉 Major Rewrite

Complete architectural overhaul of the system to make it production-ready, modular, and robust.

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

### Migration Guide: v0.0.1 → v0.0.2

**Configuration Changes:**
- Moved from hardcoded variables to `config.json`.

**API Changes:**
- Moved from functions to `PDFProcessingSystem` class.

**Installation Changes:**
- Moved from manual `pip install` to automated `run.bat` / `run.sh` scripts.

---

## [0.0.1] - 2025-11-XX (Original Version)

### 🐣 Initial Release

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

## [0.0.4] - 2025-12-XX (Future Roadmap)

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