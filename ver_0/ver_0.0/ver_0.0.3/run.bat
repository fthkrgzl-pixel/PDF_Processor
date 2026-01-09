@echo off
echo.
echo ========================================
echo  PDF Processing System - Setup ^& Run
echo ========================================
echo.
echo Installing Python dependencies...
pip install -r requirements.txt

echo.
echo ========================================
echo Installation complete!
echo ========================================
echo.
echo IMPORTANT: Before running the script, ensure you have:
echo.
echo 1. LM Studio installed and running
echo    - Download from: https://lmstudio.ai/
echo    - Load a Vision-Language Model (e.g., llava, bakllava)
echo    - Start the Local Server on port 1234
echo.
echo 2. (Optional) Tesseract OCR for fallback processing
echo    - Download from: https://github.com/tesseract-ocr/tesseract/releases
echo    - Install and add to PATH
echo.
echo For detailed instructions, see README.md
echo.
echo ========================================
echo.
echo Press any key to run the PDF Processing System...
pause >nul

echo.
echo Running PDF Processing System...
echo.
echo Tip: Press Ctrl+C at any time to gracefully stop processing
echo.
echo ========================================
echo.
echo Running system diagnostics...
python test_system.py
if %errorlevel% neq 0 (
    echo.
    echo [WARN] System tests failed!
    set /p "continue=Do you want to continue anyway? (y/n) "
    if /i "%continue%" neq "y" exit /b 1
)

python main.py

echo.
echo ========================================
echo Script execution complete.
echo ========================================
pause