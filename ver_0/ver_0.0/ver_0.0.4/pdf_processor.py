"""
Main PDF processing system with parallel processing and graceful shutdown
"""

import signal
import sys
import os
import threading
import time
import logging
from pathlib import Path
from typing import Dict, Optional, List
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass, field
from datetime import datetime

from constants import *
from exceptions import PDFProcessingError
from config_manager import ConfigManager
from resource_checker import HardwareResourceChecker
from vlm_client import VLMClient
from pdf_extractor import PDFExtractor
from utils import validate_folder_path, get_pdf_files, ensure_directory

_processor_instance: Optional["PDFProcessingSystem"] = None
_last_sigint_time = 0.0
_PANIC_INTERVAL = 1.0  # seconds

def get_history_path(config: ConfigManager) -> Path:
    """Get path to history log file"""
    output_dir = Path(config.get('paths.output_dir'))
    return output_dir / HISTORY_LOG_FILE

logger = logging.getLogger(__name__)

@dataclass
class ProcessingStats:
    """Statistics for processing run"""
    total_files: int = 0
    processed_files: int = 0
    failed_files: int = 0
    skipped_files: int = 0
    start_time: Optional[datetime] = None
    end_time: Optional[datetime] = None
    errors: List[str] = field(default_factory=list)
    
    def duration(self) -> float:
        """Get duration in seconds"""
        if self.start_time and self.end_time:
            return (self.end_time - self.start_time).total_seconds()
        return 0.0
    
    def success_rate(self) -> float:
        """Get success rate as percentage"""
        if self.total_files == 0:
            return 0.0
        return (self.processed_files / self.total_files) * 100

class PDFProcessingSystem:
    """
    Complete PDF processing system with flexible extraction methods
    """
    
    def __init__(self, config: Optional[ConfigManager] = None):
        """
        Initialize PDF processing system
        
        Args:
            config: Configuration manager instance
        """
        self.config = config or ConfigManager()
        self.resource_checker = HardwareResourceChecker()
        self.vlm_client: Optional[VLMClient] = None
        self.extractor: Optional[PDFExtractor] = None
        
        # Processing control
        self.stop_requested = False
        self.processing_lock = threading.Lock()
        
        # Statistics
        self.stats = ProcessingStats()
        
        logger.info("PDF Processing System initialized")
    
    def setup_vlm(self, base_url: Optional[str] = None):
        """
        Setup VLM client
        
        Args:
            base_url: VLM server URL (uses config if not provided)
        """
        if base_url is None:
            base_url = self.config.get('lm_studio.base_url')
        
        try:
            self.vlm_client = VLMClient(
                base_url=base_url,
                timeout=self.config.get('lm_studio.timeout'),
                max_retries=self.config.get('lm_studio.max_retries'),
                retry_delay=self.config.get('lm_studio.retry_delay'),
                verify_ssl=self.config.get('security.verify_ssl'),
                max_tokens=self.config.get('api.max_tokens'),
                stop_callback=self.is_stop_requested
            )
            
            # Test connection
            if self.vlm_client.test_connection():
                logger.info("VLM client connected successfully")
                return True
            else:
                logger.warning("VLM connection test failed")
                return False
                
        except Exception as e:
            logger.error(f"Failed to setup VLM client: {e}")
            self.vlm_client = None
            return False
    
    def setup_extractor(self, use_vlm: bool = False):
        """
        Setup PDF extractor
        
        Args:
            use_vlm: Whether to use VLM for extraction
        """
        dpi = self.config.get('processing.dpi')
        
        if use_vlm and not self.vlm_client:
            logger.warning("VLM requested but not configured, using traditional extraction")
            use_vlm = False
        
        self.extractor = PDFExtractor(
            vlm_client=self.vlm_client if use_vlm else None,
            dpi=dpi,
            stop_callback=self.is_stop_requested
        )
        
        logger.info(f"Extractor configured (VLM: {use_vlm}, DPI: {dpi})")
    
    def request_stop(self):
        """Request graceful stop of processing"""
        with self.processing_lock:
            self.stop_requested = True
        logger.info("Processing stop requested")
    
    def is_stop_requested(self) -> bool:
        """Check if stop has been requested"""
        with self.processing_lock:
            return self.stop_requested
    
    def reset_stop_flag(self):
        """Reset the stop flag for new processing"""
        with self.processing_lock:
            self.stop_requested = False
    
    def process_single_pdf(
        self,
        pdf_path: Path,
        method: str = "traditional",
        enable_cleanup: bool = False
    ) -> tuple[str, str]:
        """
        Process a single PDF file
        
        Args:
            pdf_path: Path to PDF file
            method: Extraction method
            
        Returns:
            Tuple of (filename, extracted_text)
        """
        if self.is_stop_requested():
            return pdf_path.name, STATUS_STOPPED
        
        try:
            logger.info(f"Processing: {pdf_path.name}")
            text = self.extractor.extract(pdf_path, method)
            
            # AI Cleanup (if enabled and text is valid)
            if enable_cleanup and self.vlm_client and text not in [STATUS_ERROR, STATUS_NO_TEXT, STATUS_STOPPED]:
                # Don't clean if it's a partial result (might confuse model or lose footer)
                if "[PARTIAL RESULTS" not in text:
                    logger.info(f"Cleaning up extracted text for {pdf_path.name}")
                    text = self.vlm_client.cleanup_text(text)
            
            return pdf_path.name, text
            
        except Exception as e:
            error_msg = f"Failed to process {pdf_path.name}: {e}"
            logger.error(error_msg)
            self.stats.errors.append(error_msg)
            return pdf_path.name, STATUS_ERROR
    
    def process_folder(
        self,
        folder_path: str,
        method: str = "traditional",
        max_workers: Optional[int] = None,
        enable_cleanup: bool = False
    ) -> Dict[str, str]:
        """
        Process all PDFs in a folder
        
        Args:
            folder_path: Path to folder containing PDFs
            method: Extraction method ('traditional' or 'vlm')
            max_workers: Number of parallel workers (auto-detect if None)
            
        Returns:
        Returns:
            Dictionary mapping filenames to extracted text
        """
        # Reset state
        self.reset_stop_flag()
        self.stats = ProcessingStats()
        self.stats.start_time = datetime.now()
        
        # Validate folder
        try:
            folder = validate_folder_path(folder_path)
            output_dir = ensure_directory(self.config.get('paths.output_dir'))
        except Exception as e:
            logger.error(f"Invalid folder path or output dir: {e}")
            raise
        
        # Load history
        history_path = get_history_path(self.config)
        processed_history = set()
        if history_path.exists():
            try:
                with open(history_path, 'r', encoding='utf-8') as f:
                    processed_history = {line.strip() for line in f if line.strip()}
                logger.info(f"Loaded history: {len(processed_history)} files already processed")
            except Exception as e:
                logger.warning(f"Failed to load history: {e}")

        # Get PDF files and filter
        all_pdf_files = get_pdf_files(folder)
        pdf_files = []
        skipped_count = 0
        
        for p in all_pdf_files:
            if p.name in processed_history:
                skipped_count += 1
            else:
                pdf_files.append(p)
                
        self.stats.total_files = len(all_pdf_files)
        self.stats.skipped_files = skipped_count
        
        if skipped_count > 0:
            logger.info(f"Skipping {skipped_count} already processed files")

        if not pdf_files:
            if skipped_count > 0:
                print(f"All {len(all_pdf_files)} files have already been processed! ✅")
                return {}
            logger.warning(f"No PDF files found in {folder_path}")
            return {}

        
        logger.info(f"Found {len(pdf_files)} PDF files to process")
        
        # Show system resources
        resources = self.resource_checker.get_all_resources()
        print(self.resource_checker.format_resources())
        
        # Determine worker count
        if max_workers is None:
            max_workers = min(
                self.config.get('processing.max_workers'),
                self.resource_checker.get_optimal_workers()
            )
        
        logger.info(f"Using {max_workers} parallel workers")
        logger.info(f"Extraction method: {method}")
        
        # Process PDFs
        results = {}
        
        # ALWAYS use 1 worker for VLM to avoid overloading the server/GPU
        # ALWAYS use 1 worker for VLM to avoid overloading the server/GPU
        if method == "vlm":
            max_workers = 1
            logger.info("VLM extraction: Forced single worker mode")
        
        # Prepare history logging
        history_file = open(history_path, 'a', encoding='utf-8', buffering=1) # Line-buffered

        
        try:
            with ThreadPoolExecutor(max_workers=max_workers) as executor:

                # Submit all tasks
                future_to_file = {
                    executor.submit(
                        self.process_single_pdf, pdf_file, method, enable_cleanup
                    ): pdf_file
                    for pdf_file in pdf_files
                }
                
                # Process results as they complete
                for future in as_completed(future_to_file):
                    if self.is_stop_requested():
                        logger.info("Stop requested, cancelling remaining tasks")
                        break
                    
                    pdf_file = future_to_file[future]
                    
                    try:
                        filename, text = future.result()
                        
                        # Update statistics
                        if text == STATUS_STOPPED:
                            self.stats.skipped_files += 1
                        elif text == STATUS_ERROR:
                            self.stats.failed_files += 1
                        else:
                            self.stats.processed_files += 1
                            results[filename] = text
                        
                        # Progress update
                        completed = (
                            self.stats.processed_files +
                            self.stats.failed_files +
                            self.stats.skipped_files
                        )
                        
                        if completed % PROGRESS_UPDATE_INTERVAL == 0:
                            logger.info(
                                f"Progress: {completed}/{self.stats.total_files} files "
                                f"({self.stats.success_rate():.1f}% success)"
                            )
                            
                    except Exception as e:
                        logger.error(f"Unexpected error processing {pdf_file.name}: {e}")
                        self.stats.failed_files += 1
                        
                    # Save individual result immediately
                    if filename and text and text not in [STATUS_ERROR, STATUS_STOPPED]:
                        try:
                            # Save text file
                            txt_path = output_dir / f"{Path(filename).stem}.txt"
                            with open(txt_path, 'w', encoding='utf-8') as f:
                                f.write(text)
                            
                            # Update history
                            history_file.write(f"{filename}\n")
                            history_file.flush()
                            logger.info(f"Saved incremental result: {filename}")
                            
                        except Exception as e:
                            logger.error(f"Failed to save incremental result for {filename}: {e}")

        except KeyboardInterrupt:
            logger.info("Interrupted by user")
            self.request_stop()
        finally:
            if history_file:
                history_file.close()
        
        self.stats.end_time = datetime.now()
        
        return results
    
    def print_summary(self):
        """Print processing summary"""
        print("\n" + "=" * 60)
        print("PROCESSING SUMMARY")
        print("=" * 60)
        print(f"Total files: {self.stats.total_files}")
        print(f"Successfully processed: {self.stats.processed_files}")
        print(f"Failed: {self.stats.failed_files}")
        print(f"Skipped: {self.stats.skipped_files}")
        print(f"Success rate: {self.stats.success_rate():.1f}%")
        print(f"Duration: {self.stats.duration():.2f} seconds")
        
        if self.stats.errors:
            print(f"\nErrors ({len(self.stats.errors)}):")
            for error in self.stats.errors[:10]:  # Show first 10
                print(f"  - {error}")
            if len(self.stats.errors) > 10:
                print(f"  ... and {len(self.stats.errors) - 10} more")
        
        print("=" * 60)
    
    def save_results(
        self,
        results: Dict[str, str],
        output_format: str = "txt",
        output_path: Optional[str] = None
    ):
        """
        Save processing results to file
        
        Args:
            results: Processing results
            output_format: Output format ('txt' or 'json')
            output_path: Output file path
        """
        if output_path is None:
            output_dir = ensure_directory(self.config.get('paths.output_dir'))
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            
            if output_format == "json":
                output_path = output_dir / f"results_{timestamp}.json"
            else:
                output_path = output_dir / f"results_{timestamp}.txt"
        
        try:
            if output_format == "json":
                import json
                with open(output_path, 'w', encoding='utf-8') as f:
                    json.dump(results, f, indent=2, ensure_ascii=False)
            else:
                with open(output_path, 'w', encoding='utf-8') as f:
                    for filename, content in results.items():
                        f.write(f"{'=' * 60}\n")
                        f.write(f"FILE: {filename}\n")
                        f.write(f"{'=' * 60}\n")
                        f.write(content)
                        f.write("\n\n")
            
            logger.info(f"Results saved to {output_path}")
            print(f"\nResults saved to: {output_path}")
            
        except Exception as e:
            logger.error(f"Failed to save results: {e}")
            print(f"Failed to save results: {e}")


# Global instance for signal handler
_processor_instance: Optional[PDFProcessingSystem] = None
_last_sigint_time = 0


def signal_handler(sig, frame):
    """
    Clean signal handler:
    - First Ctrl+C → graceful shutdown
    - Second Ctrl+C within PANIC_INTERVAL → hard exit
    """
    global _last_sigint_time

    now = time.time()

    if sig == signal.SIGINT:
        # Double Ctrl+C → panic kill
        if now - _last_sigint_time < _PANIC_INTERVAL:
            print("\n\n🚨 PANIC KILL: Forced termination")
            os._exit(1)  # ONLY place this is allowed

        _last_sigint_time = now
        print("\n⏳ Graceful shutdown requested (press Ctrl+C again to force)")

        if _processor_instance:
            _processor_instance.request_stop()
        else:
            sys.exit(0)

    # Windows Ctrl+Break → immediate panic
    elif hasattr(signal, "SIGBREAK") and sig == signal.SIGBREAK:
        print("\n\n🚨 PANIC KILL (Ctrl+Break)")
        os._exit(1)


def setup_signal_handler(processor: PDFProcessingSystem):
    """Setup signal handlers for processor"""
    global _processor_instance
    _processor_instance = processor
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGBREAK, signal_handler)