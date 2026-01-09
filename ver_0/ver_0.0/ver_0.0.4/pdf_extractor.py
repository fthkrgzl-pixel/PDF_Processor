"""
PDF text extraction methods
"""

import time
import base64
import io
import logging
from pathlib import Path
from typing import Optional, List, Tuple
import PyPDF2
# Replaced pdf2image with fitz (PyMuPDF)
import fitz
from PIL import Image

from constants import *
from exceptions import PDFProcessingError, VLMDeviceLostError
from vlm_client import VLMClient

logger = logging.getLogger(__name__)

class PDFExtractor:
    """Handles different PDF text extraction methods"""
    
    def __init__(self, vlm_client: Optional[VLMClient] = None, dpi: int = DEFAULT_DPI, stop_callback: Optional[callable] = None):
        """
        Initialize PDF extractor
        
        Args:
            vlm_client: VLM client for advanced extraction
            dpi: DPI for image conversion
            stop_callback: Optional callable that returns True if processing should stop
        """
        self.vlm_client = vlm_client
        self.dpi = dpi
        self.stop_callback = stop_callback
        # Poppler check removed as we use PyMuPDF now
    
    def extract_traditional(self, pdf_path: Path) -> str:
        """
        Extract text using traditional PyPDF2 method
        
        Args:
            pdf_path: Path to PDF file
            
        Returns:
            Extracted text
        """
        text_content = ""
        
        try:
            with open(pdf_path, 'rb') as file:
                pdf_reader = PyPDF2.PdfReader(file)
                
                num_pages = len(pdf_reader.pages)
                logger.info(f"Extracting text from {num_pages} pages using PyPDF2")
                
                for page_num in range(num_pages):
                    try:
                        page = pdf_reader.pages[page_num]
                        page_text = page.extract_text()
                        
                        if page_text and page_text.strip():
                            text_content += f"--- Page {page_num + 1} ---\n"
                            text_content += page_text + "\n\n"
                    except Exception as e:
                        logger.warning(f"Failed to extract page {page_num + 1}: {e}")
                        continue
                        
        except Exception as e:
            logger.error(f"Traditional extraction failed: {e}")
            raise PDFProcessingError(f"Traditional extraction failed: {e}")
        
        return text_content if text_content.strip() else STATUS_NO_TEXT
    
    def pdf_to_images(self, pdf_path: Path):
        """
        Convert PDF pages to images (Generator)
        
        Args:
            pdf_path: Path to PDF file
            
        Yields:
            PIL Image objects
        """
        try:
            logger.info(f"Opening PDF with PyMuPDF: {pdf_path.name}")
            doc = fitz.open(pdf_path)
            num_pages = len(doc)
            
            logger.info(f"Converting {num_pages} pages to images (DPI: {self.dpi})")
            
            # loop over pages
            for i in range(num_pages):
                logger.debug(f"Converting page {i+1}/{num_pages}")
                page = doc.load_page(i)  # number of page
                
                # Set zoom factor based on DPI (72 is default PDF dpi)
                zoom = self.dpi / 72
                mat = fitz.Matrix(zoom, zoom)
                
                pix = page.get_pixmap(matrix=mat)
                
                # Convert to PIL Image
                # pix.samples is the buffer
                img = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
                
                yield img
                
                # Cleanup
                del img
                del pix
                
            doc.close()
                
        except Exception as e:
            logger.error(f"PDF to image conversion failed: {e}")
            raise PDFProcessingError(f"Failed to convert PDF to images: {e}")
    
    def image_to_base64(self, image: Image.Image, format: str = IMAGE_FORMAT) -> str:
        """
        Convert PIL Image to base64 string
        
        Args:
            image: PIL Image
            format: Image format (PNG, JPEG, etc.)
            
        Returns:
            Base64-encoded image string
        """
        buffer = io.BytesIO()
        image.save(buffer, format=format)
        return base64.b64encode(buffer.getvalue()).decode('utf-8')
    
    def extract_with_vlm(self, pdf_path: Path) -> str:
        """
        Extract text using VLM
        
        Args:
            pdf_path: Path to PDF file
            
        Returns:
            Extracted text
            
        Raises:
            PDFProcessingError: If VLM client not configured
        """
        if not self.vlm_client:
            raise PDFProcessingError("VLM client not configured")
        
        try:
            extracted_text = ""
            page_num = 0
            failure_count = 0
            
            # Consume generator one page at a time
            for image in self.pdf_to_images(pdf_path):
                # Check for stop signal
                if self.stop_callback and self.stop_callback():
                    logger.info("Extraction stopped by user")
                    if extracted_text and extracted_text.strip():
                        return extracted_text + "\n\n[PARTIAL RESULTS - STOPPED BY USER]"
                    return STATUS_STOPPED

                page_num += 1
                logger.info(f"Processing page {page_num} with VLM")

                # Model Fallback Loop
                failed_models = []
                extracted_successfully = False

                while not extracted_successfully:
                    try:
                        # Adaptive resize loop
                        current_max_dim = VLM_MAX_DIMENSION
                        unrecoverable_error = False
                        current_model_failed = False
                        
                        # Get a clean copy of the image for this model attempt
                        current_image = image.copy()
                        
                        for resolution_retry in range(3): # Try up to 3 resolutions: 1024, 768, 512
                            try:
                                # Resize image logic
                                if max(current_image.size) > current_max_dim:
                                    ratio = current_max_dim / max(current_image.size)
                                    new_size = (int(current_image.width * ratio), int(current_image.height * ratio))
                                    logger.debug(f"sizing image to {new_size} (Max: {current_max_dim})")
                                    attempt_image = current_image.resize(new_size, Image.Resampling.LANCZOS)
                                else:
                                    attempt_image = current_image

                                # Convert to base64
                                image_b64 = self.image_to_base64(attempt_image)

                                # Extract text (pass excluded models)
                                page_text = self.vlm_client.extract_text_from_image(image_b64, excluded_models=failed_models)
                                extracted_successfully = True
                                break # Success
                                
                            except VLMDeviceLostError:
                                logger.warning(f"GPU Device Lost (OOM/Crash). Reducing resolution from {current_max_dim}...")
                                current_max_dim = int(current_max_dim * 0.75) # Reduce by 25%
                                if current_max_dim < 500:
                                    logger.error("Image limit reached for this model.")
                                    current_model_failed = True
                                    break
                                time.sleep(2) # Cooldown
                                continue
                            except Exception as e:
                                # Other errors (network/unknown) that bubble up
                                logger.error(f"Error during extraction: {e}")
                                current_model_failed = True
                                break

                        if current_model_failed:
                            # This model failed all resolutions/attempts
                            # Identify which model was used? VLMClient doesn't return that easily, 
                            # but we can just ask VLMClient to exclude based on what it WOULD have picked.
                            # Better: We just retry the outer loop. To "exclude" the current model,
                            # we need to know what it was. 
                            # Since we can't easily get the model name back from extract_text_from_image without changing signature return,
                            # we will assume the VLMClient's "best model" check is deterministic.
                            
                            # WORKAROUND: Ask client what the current best model IS, and block it.
                            try:
                                bad_model = self.vlm_client._select_best_model(excluded_models=failed_models)
                                logger.warning(f"Model '{bad_model}' failed/crashed. Marking as failed and trying next model...")
                                failed_models.append(bad_model)
                                continue # Retry outer loop with new exclusion
                            except Exception:
                                # No more models
                                logger.error("All models failed.")
                                break
                        
                        if extracted_successfully:
                            break

                    except Exception as e:
                         extracted_text += f"\n[ERROR: Failed to process page {page_num}: {e}]\n\n"
                         break
                
                # Process result if successful
                if extracted_successfully and page_text and page_text.strip():
                    extracted_text += f"--- Page {page_num} ---\n"
                    extracted_text += page_text + "\n\n"
                    failure_count = 0 # Reset on success
                else:
                    logger.warning(f"Page {page_num}: No text extracted after model fallback attempts")

                # Post-page cleanup
                if 'current_image' in locals():
                    del current_image
                if 'attempt_image' in locals():
                    del attempt_image
                if 'image_b64' in locals():
                    del image_b64
                import gc
                gc.collect()

            return extracted_text if extracted_text.strip() else STATUS_NO_TEXT
            
        except Exception as e:
            logger.error(f"VLM extraction failed: {e}")
            # Fall back to traditional extraction
            logger.info("Falling back to traditional extraction")
            return self.extract_traditional(pdf_path)
    
    def extract(
        self,
        pdf_path: Path,
        method: str = "traditional"
    ) -> str:
        """
        Extract text from PDF using specified method
        
        Args:
            pdf_path: Path to PDF file
            method: Extraction method ('traditional' or 'vlm')
            
        Returns:
            Extracted text
        """
        if method == "vlm":
            return self.extract_with_vlm(pdf_path)
        else:
            return self.extract_traditional(pdf_path)
    
    def batch_extract(
        self,
        pdf_paths: List[Path],
        method: str = "traditional"
    ) -> List[Tuple[Path, str]]:
        """
        Extract text from multiple PDFs
        
        Args:
            pdf_paths: List of PDF paths
            method: Extraction method
            
        Returns:
            List of (path, extracted_text) tuples
        """
        results = []
        
        for pdf_path in pdf_paths:
            try:
                text = self.extract(pdf_path, method)
                results.append((pdf_path, text))
            except Exception as e:
                logger.error(f"Failed to process {pdf_path.name}: {e}")
                results.append((pdf_path, STATUS_ERROR))
        
        return results