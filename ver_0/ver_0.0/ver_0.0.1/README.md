# Complete PDF Processing System

A comprehensive Python-based PDF processing system that supports multiple extraction methods including traditional OCR, local VLM (Vision-Language Model) with GPU acceleration, and remote VLM processing via API.

## Overview

This system allows you to extract text from PDF files using various methods:
- **Traditional OCR**: Uses PyPDF2 for direct text extraction and Tesseract for OCR on images.
- **Local VLM via LM Studio**: Leverages LM Studio's Vision-Language Models running locally for advanced text recognition.
- **Remote VLM via LM Studio**: Processes PDFs via a remote LM Studio server for distributed processing.

The system automatically detects available hardware and optimizes processing with parallel workers based on system resources.

## How It Works

The main script (`main.py`) implements a `PDFProcessingSystem` class that:

1. **Initializes LM Studio Client**: Connects to local or remote LM Studio servers running VLM models.
2. **Converts PDFs to Images**: Uses poppler to convert PDF pages to high-resolution images (300 DPI).
3. **Extracts Text with VLM**: Sends images to the VLM model for advanced text recognition.
4. **Parallel Processing**: Processes multiple PDF files efficiently using ThreadPoolExecutor.
5. **Graceful Shutdown**: Supports Ctrl+C for safe interruption of long-running processes.
6. **Handles Errors**: Gracefully falls back to traditional OCR if VLM is unavailable.

## Features

- **LM Studio VLM Integration**: Uses Vision-Language Models from LM Studio (local or remote)
- **Multi-method Extraction**: Choose between traditional OCR or VLM processing
- **Parallel Processing**: Efficiently processes multiple PDF files using ThreadPoolExecutor
- **Resource Optimization**: Automatically adjusts worker count based on system resources
- **Graceful Process Control**: Press Ctrl+C to safely stop processing at any time
- **Remote & Local Support**: Process on local machine or distribute to remote LM Studio servers
- **Automatic Fallback**: Falls back to traditional OCR if VLM is unavailable

## Requirements

### Core Dependencies
- Python 3.7+
- PyPDF2 (PDF text extraction)
- pdf2image (PDF to image conversion)
- pytesseract (OCR engine)
- Pillow (Image processing)
- openai (LM Studio API client)
- requests (HTTP requests)
- psutil (System resource monitoring)

### System Requirements
- **LM Studio**: Download from https://lmstudio.ai/ and install a Vision-Language Model (e.g., llava, bakllava)
- **Poppler**: Required for PDF to image conversion
  - Download from: https://blog.alivate.com.au/poppler-windows/
  - Extract and add the `bin` folder to your Windows PATH
- **Tesseract OCR**: Optional, for fallback OCR extraction

## Installation

### 1. Install LM Studio

1. Download LM Studio from: https://lmstudio.ai/
2. Install and launch the application
3. Download a Vision-Language Model (e.g., "llava-v1.5-7b-q4" or "bakllava")
4. Load the model in LM Studio
5. Start the Local Server on port 1234 (default settings)

### 2. Install Poppler (Required for PDF to Image Conversion)

**Windows**:
1. Download from: https://blog.alivate.com.au/poppler-windows/
2. Extract the zip file (e.g., to `C:\poppler`)
3. Add to PATH:
   - Press `Win + R`, type `sysdm.cpl`, press Enter
   - Go to "Advanced" tab → "Environment Variables"
   - Under "System variables", find "Path" → "Edit"
   - Click "New" and add: `C:\poppler\bin` (adjust path if extracted elsewhere)
   - Click "OK" on all windows
4. Restart your terminal/command prompt

**Ubuntu/Debian**:
```bash
sudo apt install poppler-utils
```

**macOS**:
```bash
brew install poppler
```

### 3. Install Python Dependencies

Install Python requirements:
```bash
pip install -r requirements.txt
```

### 4. Optional: Install Tesseract OCR (Fallback)

For traditional OCR fallback method:

**Windows**:
- Download from [Tesseract releases](https://github.com/tesseract-ocr/tesseract/releases)
- Install the executable and add to PATH

**Ubuntu/Debian**:
```bash
sudo apt install tesseract-ocr
```

**macOS**:
```bash
brew install tesseract
```

### Automated Installation (Windows)

Run the provided `run.bat` script to install Python dependencies automatically:
```cmd
run.bat
```

This script installs core requirements. You must separately install LM Studio and Poppler as described above.

## Usage

### Running the Script

Execute the main script:
```bash
python main.py
```

You will be prompted to:
1. Enter the path to a folder containing PDF files
2. Choose processing method (1-4):
   - **1**: Traditional OCR (CPU-based fallback)
   - **2**: Local VLM via LM Studio (localhost:1234)
   - **3**: Remote VLM via LM Studio (e.g., http://192.168.1.100:1234/v1)
   - **4**: Both Local and Remote (hybrid, useful for comparison)

### Process Control

**During processing, press `Ctrl+C` at any time to:**
- Gracefully stop processing
- Complete current file processing
- Save partial results to file
- See processing summary (files processed, failed, stopped count)

### Example Usage in Code

```python
from main import PDFProcessingSystem

# Initialize processor
processor = PDFProcessingSystem()

# Process a folder of PDFs using traditional OCR (fallback)
results = processor.process_pdf_folder(
    folder_path="/path/to/pdf/folder",
    use_local_vlm=False,
    use_remote_vlm=False
)

# Process with local LM Studio VLM (default: localhost:1234/v1)
results = processor.process_pdf_folder(
    folder_path="/path/to/pdf/folder",
    use_local_vlm=True,
    use_remote_vlm=False
)

# Process with remote LM Studio server
results = processor.process_pdf_folder(
    folder_path="/path/to/pdf/folder",
    use_local_vlm=False,
    use_remote_vlm=True,
    remote_server_url="http://192.168.1.100:1234/v1"
)

# Graceful stop from code
processor.request_stop()  # Stops processing gracefully
```

## Output

- Results are displayed in the console with processing statistics
- Optionally save results to `processed_results.txt` with extracted text from each PDF

## Troubleshooting# OpenVINO (Intel) - Installation
- Download from https://lmstudio.ai/
- Load the OpenVINO model (e.g., "openvino-v1.5-7b-q4")
- Start the Local Server on port 1234


### VLM Processing Error: "Unable to get page count. Is poppler installed and in PATH?"
- **Solution**: Install poppler binaries and add to PATH as described in Installation section
- Verify poppler is in PATH: Open new terminal and run `pdfinfo --version`

### LM Studio Connection Failed
- **Local Server**: Ensure LM Studio is running and server is started on port 1234
- **Remote Server**: Verify network connectivity and correct IP:port (e.g., http://192.168.1.100:1234/v1)
- Check firewall allows connections on port 1234

### VLM Model Not Found
- Ensure a Vision-Language Model is loaded in LM Studio before processing
- Download and load a compatible model (llava, bakllava, moondream)

### OCR Errors (Fallback)
- Verify Tesseract is installed and accessible in PATH
- Restart terminal after installing Tesseract

### Processing Hangs
- Press `Ctrl+C` to gracefully stop processing
- Check available disk space for temporary image files
- Reduce number of parallel workers by editing code if needed

## License

MIT