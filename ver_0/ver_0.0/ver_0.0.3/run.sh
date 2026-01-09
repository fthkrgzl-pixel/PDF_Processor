#!/bin/bash

# PDF Processing System v2.0 - Setup & Run Script
# For Linux and macOS

set -e

echo ""
echo "==============================================="
echo "  PDF Processing System v2.0 - Setup & Run"
echo "==============================================="
echo ""

# Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Check Python installation
if ! command -v python3 &> /dev/null; then
    echo -e "${RED}[ERROR]${NC} Python 3 is not installed"
    echo "Please install Python 3.8 or higher"
    exit 1
fi

echo -e "${GREEN}[INFO]${NC} Python installation found"
python3 --version

# Check if virtual environment should be used
if [ ! -d "venv" ]; then
    echo ""
    echo -e "${YELLOW}[INFO]${NC} Virtual environment not found"
    read -p "Create virtual environment? (y/n) " -n 1 -r
    echo ""
    if [[ $REPLY =~ ^[Yy]$ ]]; then
        echo -e "${GREEN}[INFO]${NC} Creating virtual environment..."
        python3 -m venv venv
        source venv/bin/activate
        echo -e "${GREEN}[INFO]${NC} Virtual environment activated"
    fi
else
    echo -e "${GREEN}[INFO]${NC} Activating virtual environment..."
    source venv/bin/activate
fi

# Check dependencies
echo ""
echo -e "${GREEN}[INFO]${NC} Checking dependencies..."
if python3 -c "import PyPDF2, fitz, requests, psutil" 2>/dev/null; then
    echo -e "${GREEN}[INFO]${NC} All dependencies are installed"
else
    echo -e "${YELLOW}[WARN]${NC} Some dependencies are missing"
    echo -e "${GREEN}[INFO]${NC} Installing dependencies from requirements.txt..."
    pip install -r requirements.txt
fi

# Poppler check removed (PyMuPDF does not require external binaries)

# Check for LM Studio (optional)
echo ""
echo -e "${GREEN}[INFO]${NC} Checking for LM Studio..."
if curl -s http://localhost:1234/v1/models &> /dev/null; then
    echo -e "${GREEN}[INFO]${NC} LM Studio server is running"
else
    echo -e "${YELLOW}[WARN]${NC} LM Studio server not detected on localhost:1234"
    echo ""
    echo "LM Studio is required for VLM processing!"
    echo ""
    echo "To use VLM features:"
    echo "  1. Download LM Studio from https://lmstudio.ai/"
    echo "  2. Install and launch the application"
    echo "  3. Download a Vision-Language Model (e.g., llava)"
    echo "  4. Load the model and start the Local Server"
    echo ""
    echo "You can still use Traditional OCR mode without LM Studio."
    echo ""
fi

echo ""
echo "==============================================="
echo "  Environment Check Complete"
echo "==============================================="
echo ""
echo "Ready to run PDF Processing System!"
echo ""
echo "Features available:"
echo "  [X] Traditional OCR (PyPDF2)"
if curl -s http://localhost:1234/v1/models &> /dev/null; then
    echo "  [X] VLM Processing (LM Studio)"
else
    echo "  [ ] VLM Processing (LM Studio not detected)"
fi
echo ""
echo "Press Ctrl+C at any time to stop processing gracefully"
echo ""
read -p "Press Enter to start..."

echo ""
echo "==============================================="
echo "  Starting PDF Processing System"
echo "==============================================="
echo ""

# Run system diagnostics
echo ""
echo "Running system diagnostics..."
python3 test_system.py

if [ $? -ne 0 ]; then
    echo ""
    echo -e "${YELLOW}[WARN]${NC} System tests failed!"
    read -p "Do you want to continue anyway? (y/n) " -n 1 -r
    echo ""
    if [[ ! $REPLY =~ ^[Yy]$ ]]; then
        exit 1
    fi
fi

# Run the application
python3 main.py

echo ""
echo "==============================================="
echo "  Session Complete"
echo "==============================================="
echo ""