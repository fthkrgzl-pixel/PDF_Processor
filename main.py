"""
Main entry point for PDF Processing System
"""

import sys
import logging
from pathlib import Path

from constants import *
from config_manager import ConfigManager
from pdf_processor import PDFProcessingSystem, setup_signal_handler
from exceptions import PDFProcessingError

# Setup logging
def setup_logging(log_file: str = DEFAULT_LOG_FILE, level: int = logging.INFO):
    """Configure logging"""
    logging.basicConfig(
        level=level,
        format=LOG_FORMAT,
        datefmt=LOG_DATE_FORMAT,
        handlers=[
            logging.FileHandler(log_file),
            logging.StreamHandler()
        ]
    )

logger = logging.getLogger(__name__)

def print_banner():
    """Print application banner"""
    banner = """
    ╔══════════════════════════════════════════════════════════╗
    ║                                                          ║
    ║           PDF PROCESSING SYSTEM v0.0.3                   ║
    ║                                                          ║
    ║     Advanced text extraction with VLM support            ║
    ║                                                          ║
    ╚══════════════════════════════════════════════════════════╝
    """
    print(banner)

def get_user_input_safe(prompt: str, default: str = "") -> str:
    """Get user input with default value"""
    try:
        value = input(f"{prompt} [{default}]: ").strip()
        return value if value else default
    except (EOFError, KeyboardInterrupt):
        print("\nInput cancelled")
        sys.exit(0)

def choose_extraction_method() -> str:
    """
    Let user choose extraction method
    
    Returns:
        Method name ('traditional' or 'vlm')
    """
    print("\n" + "=" * 60)
    print("EXTRACTION METHOD")
    print("=" * 60)
    print("1. Traditional OCR (PyPDF2)")
    print("   - Fast, CPU-based")
    print("   - Works on any hardware")
    print("   - Good for text-based PDFs")
    print()
    print("2. VLM via LM Studio")
    print("   - Advanced AI-powered extraction")
    print("   - Better for scanned documents and images")
    print("   - Requires LM Studio with VLM model")
    print()
    
    choice = get_user_input_safe("Choose method (1-2)", "1")
    
    if choice == "2":
        return "vlm"
    else:
        return "traditional"

def get_vlm_url(default_url: str) -> str:
    """Get VLM server URL from user with validation and auto-correction"""
    print("\n" + "=" * 60)
    print("VLM CONFIGURATION")
    print("=" * 60)
    print("Enter LM Studio server URL")
    print("Examples:")
    print("  - Local: http://localhost:1234/v1")
    print("  - Remote: http://192.168.1.100:1234/v1")
    print()
    
    url = get_user_input_safe("Server URL", default_url)
    
    # Auto-correct common mistakes
    if not url:
        return default_url
    
    # If user types 'localhost', 'local', or '127.0.0.1', auto-convert to correct format
    if url.lower() == 'localhost' or url.lower() == 'local':
        url = "http://localhost:1234/v1"
        print(f"✓ Auto-corrected to: {url}")
    elif url.lower() == '127.0.0.1':
        url = "http://127.0.0.1:1234/v1"
        print(f"✓ Auto-corrected to: {url}")
        
    return url

def confirm_action(prompt: str, default: bool = True) -> bool:
    """Get yes/no confirmation from user"""
    default_str = "Y/n" if default else "y/N"
    response = get_user_input_safe(f"{prompt} ({default_str})", 
                                   "y" if default else "n")
    
    if response.lower() in ['y', 'yes']:
        return True
    elif response.lower() in ['n', 'no']:
        return False
    else:
        return default

def main():
    """Main application entry point"""
    # Print banner
    print_banner()
    
    # Setup logging
    try:
        config = ConfigManager()
        log_file = config.get('paths.log_file')
        setup_logging(log_file)
        logger.info("Application started")
    except Exception as e:
        print(f"Warning: Failed to load configuration: {e}")
        print("Using default configuration")
        config = ConfigManager()
        setup_logging()
    
    try:
        # Get folder path
        print("\n" + "=" * 60)
        print("FOLDER SELECTION")
        print("=" * 60)
        folder_path = get_user_input_safe(
            "Enter PDF folder path",
            "."
        )
        
        # Choose extraction method
        method = choose_extraction_method()
        
        # Initialize processor
        processor = PDFProcessingSystem(config)
        
        # Setup signal handler for Ctrl+C
        setup_signal_handler(processor)
        
        # Setup VLM if needed (for VLM extraction OR AI cleanup)
        # We might not know if cleanup is needed yet for traditional, 
        # so we might need to ask first or just setup VLM if user wants it later.
        # Better flow: Ask about method, then ask about cleanup, THEN setup VLM.
        
        # Method is already chosen.
        
        # Ask about cleanup if using traditional
        enable_cleanup = False
        if method == "vlm":
            # For VLM, cleanup is optional but recommended
            pass # Will ask later or assume? Current code asks later.
        else:
            # For Traditional, ask if they want AI cleanup
            enable_cleanup = confirm_action("Enable AI Cleanup (requires LM Studio)?", False)

        # Setup VLM if extraction needs it OR cleanup needs it
        if method == "vlm" or enable_cleanup:
            default_url = config.get('lm_studio.base_url')
            vlm_url = get_vlm_url(default_url)
            
            print("\nConnecting to VLM server...")
            connection_result = processor.setup_vlm(vlm_url)
            
            if not connection_result:
                logger.warning("Failed to connect to VLM server")
                print("\n⚠ WARNING: Failed to connect to VLM server")
                
                if method == "vlm":
                    print("Falling back to traditional extraction (Cleanup disabled)")
                    method = "traditional"
                    enable_cleanup = False
                else:
                    print("Cleanup disabled due to connection failure")
                    enable_cleanup = False
            else:
                logger.info("VLM client connected successfully")
        
        # Setup extractor
        processor.setup_extractor(use_vlm=(method == "vlm"))
           
        # Confirm before processing
        print("\n" + "=" * 60)
        print("READY TO PROCESS")
        print("=" * 60)
        print(f"Folder: {folder_path}")
        print(f"Method: {method.upper()}")
        print(f"Cleanup: {'Enabled' if enable_cleanup else 'Disabled'}")
        print(f"Workers: {config.get('processing.max_workers')}")
        print()
        print("Press Ctrl+C at any time to stop gracefully")
        print()
        
        if not confirm_action("Start processing?", True):
            print("Processing cancelled")
            return
        
        # Optional AI Cleanup (ask for VLM if not already set or confirmed)
        if method == "vlm":
             # We deferred this question for VLM users
             enable_cleanup = confirm_action("Do you want to clean up results using AI? (Recommended)", False)

        # Process folder
        print("\n" + "=" * 60)
        print("PROCESSING")
        print("=" * 60)
        
        results = processor.process_folder(
            folder_path=folder_path,
            method=method,
            enable_cleanup=enable_cleanup
        )
        
        # Print summary
        processor.print_summary()
        
        # Save results
        if results and confirm_action("\nSave results to file?", True):
            output_format = get_user_input_safe(
                "Choose format (txt/json)",
                "txt"
            )
            processor.save_results(results, output_format)
        
        logger.info("Application completed successfully")
        print("\n✓ Processing complete!")
        
    except PDFProcessingError as e:
        logger.error(f"Processing error: {e}")
        print(f"\n✗ Error: {e}")
        sys.exit(1)
        
    except KeyboardInterrupt:
        logger.info("Application interrupted by user")
        print("\n\n✗ Interrupted by user")
        sys.exit(0)
        
    except Exception as e:
        logger.error(f"Unexpected error: {e}", exc_info=True)
        print(f"\n✗ Unexpected error: {e}")
        print("Check log file for details")
        sys.exit(1)

if __name__ == "__main__":
    main()