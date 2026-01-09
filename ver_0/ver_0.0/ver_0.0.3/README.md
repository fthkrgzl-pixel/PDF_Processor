# PDF Processing System v0.0.3

A robust, self-healing PDF text extraction system with AI-powered Vision-Language Model (VLM) support via LM Studio. Designed for high-volume processing with automatic crash recovery, smart resume capabilities, and optional AI text cleanup.

---

## 🚀 Key Features

### 🧠 Intelligent Extraction
- **Dual Mode Processing**:
  - **Traditional OCR**: Fast extraction using PyMuPDF and PyPDF2 for text-based PDFs
  - **VLM (AI Vision)**: Advanced extraction using local LLMs (Qwen2-VL, OlmOCR, Llava) for perfect layout preservation, tables, and handwriting
- **AI Text Cleanup**: Optional post-processing that fixes typos, merges broken paragraphs, and improves readability using streaming LLM responses

### 🛡️ Hardware Resilience (Self-Healing)
- **Adaptive Downscaling**: Automatically reduces image resolution (1024px → 768px → 576px) when GPU runs out of memory or crashes (`ErrorDeviceLost`)
- **Model Auto-Fallback**: If a primary model (e.g., `olmocr`) fails repeatedly, the system automatically switches to backup models (e.g., `qwen`, `llava`) for that specific page
- **Hardware Agnostic**: Runs effectively on NVIDIA, AMD, Intel, or CPU-only setups (though VLM is slower on CPU)

### ⚡ Reliability & Performance
- **Smart Resume**: Automatically skips files already processed (tracked in `processed_files.log`). If power fails after 500/1000 files, restart to resume from file #501
- **Incremental Saving**: Results are saved to disk (`output/filename.txt`) immediately after processing. No data loss on crash or interruption
- **Parallel Processing**: Multi-threaded orchestration optimizes worker count based on your system's CPU/RAM (Traditional mode only; VLM uses single worker to protect GPU)

### 🎯 Zero External Dependencies
- **No Poppler Required**: Uses PyMuPDF (fitz) for native PDF rendering
- **No Tesseract Required**: VLM handles OCR directly; traditional mode uses PyPDF2
- **Pure Python**: Just `pip install` and run

---

## 📋 Prerequisites

1. **Python 3.8+**
2. **LM Studio** (Optional, required only for VLM/AI features):
   - Download from [lmstudio.ai](https://lmstudio.ai/)
   - Start the **Local Inference Server** on port `1234`
   - Load a vision-capable model:
     - **Recommended**: `Qwen2-VL-7B`, `OlmOCR`, `Llava-v1.6`
     - Any OpenAI-compatible vision model works

---

## 🛠️ Installation

### Quick Start (Windows)

```cmd
# 1. Clone or extract the repository
cd ver_0.0.3

# 2. Run the automated setup script
run.bat
```

The `run.bat` script will:
- Create a virtual environment
- Install all Python dependencies
- Run system tests
- Launch the application

### Quick Start (Linux/macOS)

```bash
# 1. Navigate to the directory
cd ver_0.0.3

# 2. Make the script executable and run
chmod +x run.sh
./run.sh
```

### Manual Installation

```bash
# 1. Create virtual environment (recommended)
python -m venv .venv

# 2. Activate virtual environment
# Windows:
.venv\Scripts\activate
# Linux/macOS:
source .venv/bin/activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Run the application
python main.py
```

---

## 🚦 Usage

### Basic Usage

1. **Run the application**:
   ```bash
   python main.py
   ```

2. **Follow the interactive prompts**:
   - Enter the path to your PDF folder
   - Choose extraction method:
     - **Traditional**: Fast, CPU-based, good for text PDFs
     - **VLM**: AI-powered, best for scanned documents, tables, handwriting
   - (Optional) Enable AI text cleanup

3. **Results**:
   - Individual text files appear in `./output/` as each PDF completes
   - Processing log: `pdf_processing.log`
   - History log: `output/processed_files.log`

### Example: Traditional OCR

```bash
$ python main.py

Enter PDF folder path: ./invoices
Choose method (1-2): 1

Processing...
✓ invoice_001.pdf
✓ invoice_002.pdf
...
```

### Example: VLM with AI Cleanup

```bash
$ python main.py

Enter PDF folder path: ./scanned_documents
Choose method (1-2): 2
Enter LM Studio URL [http://localhost:1234/v1]: 
Enable AI text cleanup? (Y/n): y

Processing with VLM + AI Cleanup...
```

### Programmatic Usage

```python
from config_manager import ConfigManager
from pdf_processor import PDFProcessingSystem

# Initialize
config = ConfigManager()
processor = PDFProcessingSystem(config)

# Setup VLM (optional)
if processor.setup_vlm("http://localhost:1234/v1"):
    processor.setup_extractor(use_vlm=True)
    
    # Process with VLM + Cleanup
    results = processor.process_folder(
        folder_path="./my_pdfs",
        method="vlm",
        enable_cleanup=True
    )
else:
    # Fallback to traditional
    processor.setup_extractor(use_vlm=False)
    results = processor.process_folder(
        folder_path="./my_pdfs",
        method="traditional"
    )

# Print summary
processor.print_summary()
```

---

## ⚙️ Configuration

Edit `config.json` to customize behavior:

```json
{
  "lm_studio": {
    "base_url": "http://localhost:1234/v1",
    "timeout": 300,        // Increased for heavy models
    "max_retries": 3,
    "retry_delay": 2
  },
  "processing": {
    "dpi": 200,            // Base DPI (auto-downscales on GPU crash)
    "max_workers": 4,      // Traditional mode only (VLM uses 1)
    "image_format": "PNG"
  },
  "paths": {
    "output_dir": "output",
    "log_file": "pdf_processing.log"
  }
}
```

### Key Settings

| Setting | Default | Description |
|---------|---------|-------------|
| `lm_studio.timeout` | `300` | Max seconds to wait for AI response (increased for heavy models) |
| `processing.dpi` | `200` | Base image quality for VLM. Auto-downscales on GPU crash |
| `processing.max_workers` | `4` | Parallel workers for Traditional mode. VLM forced to 1 |
| `paths.output_dir` | `output` | Where extracted text files are saved |

---

## 🔧 Troubleshooting

### "System tests failed" at startup
**Cause**: Missing dependencies  
**Fix**: Run `pip install -r requirements.txt`

### VLM processing is very slow
**Cause**: Normal for heavy models  
**Fix**: Ensure `lm_studio.timeout` is set to `300` or higher in `config.json`

### GPU runs out of memory
**Cause**: Image resolution too high for your VRAM  
**Fix**: The system will automatically downscale. If it still crashes:
1. Manually lower `processing.dpi` to `150` in `config.json`
2. Use a smaller VLM model (e.g., 7B instead of 13B)

### "LM Studio connection failed"
**Cause**: LM Studio server not running  
**Fix**:
1. Open LM Studio
2. Load a vision-capable model
3. Click "Start Server" (default port 1234)
4. Verify: `curl http://localhost:1234/v1/models`

### Files are being reprocessed
**Cause**: History log was deleted or moved  
**Fix**: The history log is at `output/processed_files.log`. Don't delete it between runs.

---

## 📊 Self-Healing Mechanism

The system implements a robust retry loop for VLM processing:

1. **Attempt 1**: Process page at full resolution (e.g., 1024px)
2. **IF GPU Crash (`ErrorDeviceLost`)**:
   - Log warning
   - Resize image to 75% (768px)
   - Retry with smaller image
3. **IF Model Fails Repeatedly**:
   - Blacklist current model for this page
   - Switch to next available model in LM Studio
4. **IF All Models Fail**:
   - Fall back to traditional PyPDF2 extraction

This ensures maximum reliability even on systems with limited VRAM.

---

## 📁 Project Structure

```
ver_0.0.3/
├── main.py                  # Entry point
├── pdf_processor.py         # Orchestration engine
├── pdf_extractor.py         # Extraction logic (self-healing)
├── vlm_client.py            # VLM API client + text cleanup
├── config_manager.py        # Configuration loader
├── resource_checker.py      # Hardware detection
├── constants.py             # System constants
├── exceptions.py            # Custom exceptions
├── utils.py                 # Utility functions
├── config.json              # Configuration file
├── requirements.txt         # Python dependencies
├── run.bat                  # Windows launcher
├── run.sh                   # Linux/macOS launcher
├── test_system.py           # System diagnostics
├── README.md                # This file
├── QUICK_REFERENCE.md       # Developer reference
├── CHANGELOG.md             # Version history
└── output/                  # Results directory
    └── processed_files.log  # Smart resume history
```

---

## 🆚 What's New in v0.0.3

### Major Changes
- **PyMuPDF Integration**: Replaced `pdf2image` (Poppler) with native `fitz` (PyMuPDF) for PDF rendering
- **Self-Healing**: Automatic GPU crash recovery with adaptive downscaling
- **Model Fallback**: Automatic model switching on repeated failures
- **AI Text Cleanup**: Optional LLM-based post-processing to fix OCR artifacts
- **Smart Resume**: Skip already-processed files automatically
- **Incremental Saving**: Save results immediately, not at end of batch

### Breaking Changes
- **No Poppler Required**: Remove Poppler from your system if upgrading from v0.0.2
- **Dependencies**: `pdf2image` and `openai` removed; `PyMuPDF` added

### Migration from v0.0.2
1. Update dependencies: `pip install -r requirements.txt`
2. (Optional) Uninstall Poppler binaries
3. Update `config.json`: Set `lm_studio.timeout` to `300` (was `30`)

---

## 📜 License

MIT License - See `LICENSE.md` for details

---

## 🤝 Support

For detailed developer documentation, see [`QUICK_REFERENCE.md`](QUICK_REFERENCE.md)

For version history and migration guides, see [`CHANGELOG.md`](CHANGELOG.md)
