"""
Quick test script to verify PDF Processing System setup
"""

import sys
import logging
from pathlib import Path

# Setup basic logging
logging.basicConfig(level=logging.INFO, format='%(levelname)s: %(message)s')
logger = logging.getLogger(__name__)

def test_imports():
    """Test if all required modules can be imported"""
    print("=" * 60)
    print("TESTING IMPORTS")
    print("=" * 60)
    
    required_modules = [
        'PyPDF2',
        'pdf2image',
        'PIL',
        'openai',
        'requests',
        'psutil'
    ]
    
    failed = []
    
    for module_name in required_modules:
        try:
            __import__(module_name)
            print(f"✓ {module_name}")
        except ImportError as e:
            print(f"✗ {module_name} - {e}")
            failed.append(module_name)
    
    if failed:
        print(f"\n⚠ Missing modules: {', '.join(failed)}")
        print("Run: pip install -r requirements.txt")
        return False
    else:
        print("\n✓ All required modules imported successfully")
        return True

def test_poppler():
    """Test if Poppler is available"""
    print("\n" + "=" * 60)
    print("TESTING POPPLER")
    print("=" * 60)
    
    try:
        from pdf2image.exceptions import PDFInfoNotInstalledError
        import pdf2image
        
        # Try to use pdfinfo
        try:
            pdf2image.pdfinfo_from_path("dummy.pdf")
        except FileNotFoundError:
            print("✓ Poppler is installed and accessible")
            return True
        except PDFInfoNotInstalledError:
            print("✗ Poppler not found in PATH")
            print("\nInstallation instructions:")
            print("  Windows: https://blog.alivate.com.au/poppler-windows/")
            print("  Linux: sudo apt install poppler-utils")
            print("  macOS: brew install poppler")
            return False
        except Exception:
            # Other error means poppler is available
            print("✓ Poppler is installed")
            return True
    except Exception as e:
        print(f"✗ Error testing Poppler: {e}")
        return False

def test_lm_studio():
    """Test if LM Studio is running"""
    print("\n" + "=" * 60)
    print("TESTING LM STUDIO")
    print("=" * 60)
    
    try:
        import requests
        
        response = requests.get(
            "http://localhost:1234/v1/models",
            timeout=5
        )
        
        if response.status_code == 200:
            models = response.json()
            print(f"✓ LM Studio server is running")
            print(f"  Models available: {len(models.get('data', []))}")
            return True
        else:
            print(f"✗ LM Studio responded with status {response.status_code}")
            return False
            
    except requests.exceptions.ConnectionError:
        print("✗ LM Studio server not running on localhost:1234")
        print("\nTo use VLM features:")
        print("  1. Download LM Studio from https://lmstudio.ai/")
        print("  2. Install and launch the application")
        print("  3. Download a Vision-Language Model")
        print("  4. Load the model and start Local Server")
        return False
    except Exception as e:
        print(f"✗ Error testing LM Studio: {e}")
        return False

def test_system_resources():
    """Test system resource detection"""
    print("\n" + "=" * 60)
    print("TESTING SYSTEM RESOURCES")
    print("=" * 60)
    
    try:
        from resource_checker import HardwareResourceChecker
        
        checker = HardwareResourceChecker()
        resources = checker.get_all_resources()
        
        print(checker.format_resources())
        
        print(f"\nOptimal workers: {checker.get_optimal_workers()}")
        
        return True
    except Exception as e:
        print(f"✗ Error checking resources: {e}")
        return False

def test_configuration():
    """Test configuration loading"""
    print("\n" + "=" * 60)
    print("TESTING CONFIGURATION")
    print("=" * 60)
    
    try:
        from config_manager import ConfigManager
        
        config = ConfigManager()
        
        print(f"✓ Configuration loaded")
        print(f"  LM Studio URL: {config.get('lm_studio.base_url')}")
        print(f"  DPI: {config.get('processing.dpi')}")
        print(f"  Max Workers: {config.get('processing.max_workers')}")
        print(f"  Output Dir: {config.get('paths.output_dir')}")
        
        return True
    except Exception as e:
        print(f"✗ Error loading configuration: {e}")
        return False

def test_pdf_extractor():
    """Test PDF extractor initialization"""
    print("\n" + "=" * 60)
    print("TESTING PDF EXTRACTOR")
    print("=" * 60)
    
    try:
        from pdf_extractor import PDFExtractor
        
        extractor = PDFExtractor()
        print("✓ PDF extractor initialized (traditional mode)")
        
        # Try with VLM
        try:
            from vlm_client import VLMClient
            vlm = VLMClient("http://localhost:1234/v1")
            extractor_vlm = PDFExtractor(vlm_client=vlm)
            print("✓ PDF extractor initialized (VLM mode)")
        except Exception as e:
            print(f"⚠ VLM extractor not available: {e}")
        
        return True
    except Exception as e:
        print(f"✗ Error initializing extractor: {e}")
        return False

def main():
    """Run all tests"""
    print("\n")
    print("╔══════════════════════════════════════════════════════════╗")
    print("║                                                          ║")
    print("║      PDF PROCESSING SYSTEM - DIAGNOSTIC TESTS            ║")
    print("║                                                          ║")
    print("╚══════════════════════════════════════════════════════════╝")
    print()
    
    results = {
        "Imports": test_imports(),
        "Poppler": test_poppler(),
        "LM Studio": test_lm_studio(),
        "System Resources": test_system_resources(),
        "Configuration": test_configuration(),
        "PDF Extractor": test_pdf_extractor()
    }
    
    print("\n" + "=" * 60)
    print("TEST SUMMARY")
    print("=" * 60)
    
    for test_name, passed in results.items():
        status = "✓ PASS" if passed else "✗ FAIL"
        print(f"{status:8} {test_name}")
    
    total = len(results)
    passed = sum(results.values())
    
    print("\n" + "=" * 60)
    print(f"RESULTS: {passed}/{total} tests passed")
    print("=" * 60)
    
    if passed == total:
        print("\n✓ All tests passed! System is ready to use.")
        print("\nYou can now run: python main.py")
        return 0
    else:
        print("\n⚠ Some tests failed. Please fix the issues above.")
        print("\nYou can still use the system with limited functionality.")
        return 1

if __name__ == "__main__":
    sys.exit(main())