import os
import PyPDF2
from pathlib import Path
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
import requests
import signal
import threading
import queue
try:
    import torch
    TORCH_AVAILABLE = True
except ImportError:
    TORCH_AVAILABLE = False
import psutil
import json
import pytesseract
from PIL import Image
import pdf2image
import base64
from openai import OpenAI

# Import resource checker
from MultiVendor_Resource_Checker import HardwareResourceChecker

class PDFProcessingSystem:
    """
    Complete PDF processing system with flexible GPU support and multi-method options
    """
    
    def __init__(self):
        self.gpu_detection_order = [
            ("cuda", "CUDA (NVIDIA)"),
            ("rocm", "ROCm (AMD)"),
            ("mps", "MPS (Apple Silicon)"),
            ("openvino", "OpenVINO (Intel)"),
            ("vulkan", "Vulkan (Universal GPU)"),
            ("cpu", "CPU fallback")
        ]
        self.lm_client = None
        self.stop_requested = False
        self.processing_lock = threading.Lock()
        self.request_queue = queue.Queue()
        self.vlm_results = {}
        self.queue_active = False
        self.resource_checker = HardwareResourceChecker()  # Add resource checker instance
    
    def request_stop(self):
        """
        Request graceful stop of processing
        """
        with self.processing_lock:
            self.stop_requested = True
        print("\n[STOP] Processing stop requested. Waiting for current tasks to complete...")
    
    def is_stop_requested(self):
        """
        Check if stop has been requested
        """
        with self.processing_lock:
            return self.stop_requested
    
    def reset_stop_flag(self):
        """
        Reset the stop flag for new processing
        """
        with self.processing_lock:
            self.stop_requested = False
    
    def vlm_queue_consumer(self):
        """
        Consumer worker that processes VLM requests sequentially from queue
        """
        while self.queue_active:
            try:
                # Get item from queue with timeout to allow graceful shutdown
                request_id, image_b64, page_num, pdf_name = self.request_queue.get(timeout=1)
                
                if self.is_stop_requested():
                    self.request_queue.task_done()
                    continue
                
                try:
                    # Create message with image
                    messages = [
                        {
                            "role": "user",
                            "content": [
                                {"type": "text", "text": "Extract all readable text from this image. Return only the text content without any additional comments."},
                                {"type": "image_url", "image_url": {"url": f"data:image/png;base64,{image_b64}"}}
                            ]
                        }
                    ]
                    
                    # Call LM Studio API - waits for completion before processing next
                    response = self.lm_client.chat.completions.create(
                        model="local-model",
                        messages=messages,
                        max_tokens=1000,
                        temperature=0.1
                    )
                    
                    page_text = response.choices[0].message.content.strip()
                    self.vlm_results[request_id] = f"Page {page_num}:\n{page_text}\n\n"
                    
                except Exception as e:
                    print(f"VLM API error for {pdf_name} page {page_num}: {e}")
                    self.vlm_results[request_id] = None
                
                finally:
                    self.request_queue.task_done()
                    
            except queue.Empty:
                continue
    
    def init_lm_client(self, base_url="http://localhost:1234/v1"):
        """
        Initialize OpenAI client for LM Studio
        """
        self.lm_client = OpenAI(base_url=base_url, api_key="lm-studio")
    
    def detect_gpu_type(self):
        """
        Detect available GPU type in priority order
        """
        if not TORCH_AVAILABLE:
            return "cpu"
            
        for gpu_type, description in self.gpu_detection_order:
            try:
                if gpu_type == "cuda":
                    if torch.cuda.is_available():
                        return gpu_type
                    
                elif gpu_type == "rocm":
                    # Check ROCm availability
                    if hasattr(torch, 'rocm') and torch.rocm.is_available():
                        return gpu_type
                        
                elif gpu_type == "mps":
                    # Check MPS availability
                    if hasattr(torch, 'mps') and torch.mps.is_available():
                        return gpu_type
                        
                elif gpu_type == "openvino":
                    # Check OpenVINO availability
                    try:
                        import openvino
                        return gpu_type
                    except ImportError:
                        continue
                        
                elif gpu_type == "vulkan":
                    # Check Vulkan availability
                    try:
                        import vulkan
                        instance = vulkan.VkInstance()
                        physical_devices = vulkan.vkEnumeratePhysicalDevices(instance)
                        if len(physical_devices) > 0:
                            return gpu_type
                    except ImportError:
                        continue
                        
            except Exception:
                continue
        
        # Default to CPU
        return "cpu"
    
    def get_optimal_workers(self):
        """
        Auto-detect optimal worker count based on system resources
        """
        # Reduced to 1 worker to avoid overwhelming LM Studio server
        return 1
    
    def extract_text_from_pdf(self, pdf_path):
        """
        Extract text using traditional method (works on any hardware)
        """
        text_content = ""
        
        try:
            with open(pdf_path, 'rb') as file:
                pdf_reader = PyPDF2.PdfReader(file)
                
                for page_num in range(len(pdf_reader.pages)):
                    page_text = pdf_reader.pages[page_num].extract_text()
                    if page_text.strip():
                        text_content += page_text + "\n"
        except Exception as e:
            print(f"Text extraction error: {e}")
            
        return text_content
    
    def extract_with_vlm(self, pdf_path, base_url="http://localhost:1234/v1"):
        """
        Extract text using VLM via LM Studio with queue-based request management
        """
        if self.is_stop_requested():
            return "[STOPPED]"
        
        if self.lm_client is None:
            self.init_lm_client(base_url)
        
        try:
            # Check if poppler is available
            try:
                import pdf2image
                # Test poppler availability
                pdf2image.convert_from_path(pdf_path, dpi=72, first_page=1, last_page=1)
            except Exception as poppler_error:
                print(f"Poppler not found: {poppler_error}")
                print("Please install poppler binaries:")
                print("1. Download from: https://blog.alivate.com.au/poppler-windows/")
                print("2. Extract and add 'bin' folder to PATH")
                print("3. Restart your terminal/command prompt")
                print("Falling back to traditional OCR...")
                return self.extract_text_from_pdf(pdf_path)
            
            # Convert PDF to images (parallel, fast I/O operation)
            # Reduced to 200 DPI for GPU memory efficiency with 4GB VRAM
            images = pdf2image.convert_from_path(pdf_path, dpi=200)
            extracted_text = ""
            request_ids = []
            pdf_name = Path(pdf_path).name
            
            # Queue all image processing requests
            for i, image in enumerate(images):
                if self.is_stop_requested():
                    return "[STOPPED]"
                
                # Convert image to base64 (fast, can be done in parallel)
                import io
                buffer = io.BytesIO()
                image.save(buffer, format="PNG")
                img_base64 = base64.b64encode(buffer.getvalue()).decode('utf-8')
                
                # Create unique request ID
                request_id = f"{pdf_name}_{i}"
                request_ids.append(request_id)
                
                # Queue the request instead of calling API directly
                self.request_queue.put((request_id, img_base64, i + 1, pdf_name))
            
            # Wait for all requests for this PDF to be processed
            self.request_queue.join()
            
            # Collect results in order
            for request_id in request_ids:
                if request_id in self.vlm_results:
                    result = self.vlm_results[request_id]
                    if result is not None:
                        extracted_text += result
                    # Clean up
                    del self.vlm_results[request_id]
            
            return extracted_text if extracted_text else "[NO TEXT EXTRACTED]"
            
        except Exception as e:
            print(f"VLM processing error: {e}")
            # Fallback to OCR
            return self.extract_text_from_pdf(pdf_path)
    
    def extract_with_remote_vlm(self, pdf_path, remote_server_url):
        """
        Extract using remote VLM server via API
        """
        try:
            # Validate URL format
            if not remote_server_url.startswith(('http://', 'https://')):
                raise ValueError("Invalid URL format")
                
            with open(pdf_path, 'rb') as file:
                files = {'pdf_file': file}
                response = requests.post(
                    f"{remote_server_url}/process_pdf",
                    files=files,
                    timeout=30
                )
                
                if response.status_code == 200:
                    return response.json()['text_content']
                else:
                    raise Exception(f"Remote processing failed: {response.status_code}")
                    
        except Exception as e:
            print(f"Remote VLM processing error: {e}")
            return ""
    
    def process_single_pdf(self, pdf_path, use_local_vlm=False, use_remote_vlm=False, 
                          remote_server_url=None):
        """
        Process single PDF with chosen method
        """
        if use_remote_vlm and remote_server_url:
            return self.extract_with_vlm(pdf_path, remote_server_url)
        elif use_local_vlm:
            return self.extract_with_vlm(pdf_path)
        else:
            # Traditional OCR method
            return self.extract_text_from_pdf(pdf_path)
    
    def process_pdf_folder(self, folder_path, use_local_vlm=False, use_remote_vlm=False, 
                          remote_server_url=None):
        """
        Process multiple PDF files in folder with parallel processing and queue-based VLM requests
        """
        self.reset_stop_flag()
        
        print("Starting PDF Processing...")
        print(f"Folder: {folder_path}")
        print("Press Ctrl+C at any time to stop processing gracefully.")
        print("-" * 50)
        
        # Get system resources before processing
        print("Checking system resources...")
        resources = self.resource_checker.get_all_resources()
        print(self.resource_checker.format_resources())
        print("-" * 50)
        
        # Detect GPU type
        gpu_type = self.detect_gpu_type()
        # Find the description for the detected GPU type
        gpu_description = next((desc for gt, desc in self.gpu_detection_order if gt == gpu_type), "Unknown")
        print(f"Detected GPU type: {gpu_description}")
        
        # Auto-detect optimal workers for PDF conversion (not VLM API calls)
        max_workers = self.get_optimal_workers()
        print(f"Using {max_workers} parallel workers for PDF conversion")
        
        # Get PDF files
        folder = Path(folder_path)
        pdf_files = [file for file in folder.iterdir() if file.suffix.lower() == '.pdf']
        
        total_files = len(pdf_files)
        print(f"Found {total_files} PDF files to process")
        print("-" * 50)
        
        start_time = time.time()
        
        # Start VLM queue consumer if using local VLM
        queue_consumer_thread = None
        if use_local_vlm:
            self.queue_active = True
            queue_consumer_thread = threading.Thread(target=self.vlm_queue_consumer, daemon=False)
            queue_consumer_thread.start()
            print("VLM queue consumer started (sequential processing)")
        
        # Process with parallel execution for PDF conversion
        pdf_texts = {}
        processed_files = 0
        stopped = False
        failed_files = 0
        
        try:
            with ThreadPoolExecutor(max_workers=max_workers) as executor:
                future_to_file = {
                    executor.submit(self.process_single_pdf, pdf_file, use_local_vlm, use_remote_vlm, remote_server_url): pdf_file 
                    for pdf_file in pdf_files
                }
                
                # Process results as they complete
                for future in as_completed(future_to_file):
                    # Check if stop was requested
                    if self.is_stop_requested():
                        stopped = True
                        break
                    
                    pdf_file = future_to_file[future]
                    try:
                        text_content = future.result()
                        
                        # Skip stopped entries
                        if text_content == "[STOPPED]":
                            print(f"Skipped (stopped): {pdf_file.name}")
                            continue
                        
                        pdf_texts[pdf_file.name] = text_content
                        processed_files += 1
                        
                        # Show progress every 5 files
                        if processed_files % 5 == 0:
                            print(f"Progress: {processed_files}/{total_files} files processed")
                            
                    except Exception as e:
                        print(f"Failed to process {pdf_file.name}: {e}")
                        failed_files += 1
        finally:
            # Stop queue consumer
            if use_local_vlm:
                self.queue_active = False
                if queue_consumer_thread:
                    queue_consumer_thread.join(timeout=10)
        
        end_time = time.time()
        
        # Print summary
        print(f"\n" + "=" * 50)
        print(f"Processing Summary:")
        print(f"Total files: {total_files}")
        print(f"Successfully processed: {processed_files}")
        print(f"Failed files: {failed_files}")
        print(f"Stopped: {'Yes' if stopped else 'No'}")
        print(f"Time taken: {end_time - start_time:.2f} seconds")
        print("=" * 50)
        
        return pdf_texts

def get_user_choice():
    """
    Get user choice for processing method
    """
    print("\nPDF Processing Options:")
    print("1. Traditional OCR (CPU-based)")
    print("2. Local VLM via LM Studio")
    print("3. Remote VLM via LM Studio")
    print("4. Both Local and Remote (hybrid)")
    
    choice = input("Choose processing method (1-4): ")
    
    use_local_vlm = False
    use_remote_vlm = False
    remote_server_url = None
    
    if choice == '1':
        return False, False, None
    elif choice == '2':
        use_local_vlm = True
    elif choice == '3':
        use_remote_vlm = True
        remote_server_url = input("Enter LM Studio server URL (e.g., http://192.168.1.100:1234/v1): ")
        # Validate URL format
        if not remote_server_url.startswith(('http://', 'https://')):
            print("Invalid URL format. Please try again.")
            return False, False, None
    elif choice == '4':
        use_local_vlm = True
        use_remote_vlm = True
        remote_server_url = input("Enter LM Studio server URL (e.g., http://192.168.1.100:1234/v1): ")
        # Validate URL format
        if not remote_server_url.startswith(('http://', 'https://')):
            print("Invalid URL format. Please try again.")
            return False, False, None
    
    return use_local_vlm, use_remote_vlm, remote_server_url

# Global processor instance for signal handler
_processor = None

def signal_handler(sig, frame):
    """
    Handle Ctrl+C signal for graceful shutdown
    """
    global _processor
    if _processor is not None:
        _processor.request_stop()
    else:
        print("\nInterrupted by user")
        exit(1)

def main():
    """
    Main function to run the complete PDF processing system
    """
    global _processor
    
    print("=== PDF Processing System ===")
    
    # Get user folder input
    folder_path = input("Enter PDF folder path: ")
    
    # Get user choice
    use_local_vlm, use_remote_vlm, remote_server_url = get_user_choice()
    
    # Create processor instance
    processor = PDFProcessingSystem()
    _processor = processor
    
    # Set up signal handler for Ctrl+C
    signal.signal(signal.SIGINT, signal_handler)
    
    try:
        # Process folder
        results = processor.process_pdf_folder(
            folder_path=folder_path,
            use_local_vlm=use_local_vlm,
            use_remote_vlm=use_remote_vlm,
            remote_server_url=remote_server_url
        )
        
        print("\nProcessing complete!")
        print(f"Total documents processed: {len(results)}")
        
        # Save results (optional)
        output_file = input("Save results to file? (y/n): ")
        if output_file.lower() == 'y':
            save_format = input("Choose format (txt/json): ").lower()
            if save_format == 'json':
                with open('processed_results.json', 'w') as f:
                    json.dump(results, f, indent=2)
                print("Results saved to processed_results.json")
            else:
                with open('processed_results.txt', 'w') as f:
                    for filename, content in results.items():
                        f.write(f"=== {filename} ===\n")
                        f.write(content)
                        f.write("\n\n")
                print("Results saved to processed_results.txt")
    
    except KeyboardInterrupt:
        print("\n[ERROR] Processing interrupted by user")
    except Exception as e:
        print(f"\n[ERROR] An error occurred: {e}")
    finally:
        _processor = None

# Example usage:
if __name__ == "__main__":
    main()