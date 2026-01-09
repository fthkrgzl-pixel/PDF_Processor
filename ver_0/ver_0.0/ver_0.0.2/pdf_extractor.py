"""
PDF text extraction methods
"""

import base64
import io
import logging
from pathlib import Path
from typing import Optional, List, Tuple
import PyPDF2
import pdf2image
from PIL import Image

from constants import *
from exceptions import PopperNotFoundError, PDFProcessingError
from vlm_client import VLMClient

logger = logging.getLogger(__name__)

class PDFExtractor:
    """Handles different PDF text extraction methods"""
    
    def __init__(self, vlm_client: Optional[VLMClient] = None, dpi: int = DEFAULT_DPI):
        """
        Initialize PDF extractor
        
        Args:
            vlm_client: VLM client for advanced extraction
            dpi: DPI for image conversion
        """
        self.vlm_client = vlm_client
        self.dpi = dpi
        self._poppler_available = None
    
    def check_poppler_available(self) -> bool:
        """
        Check if Poppler is available
        
        Returns:
            True if Poppler is available
        """
        if self._poppler_available is not None:
            return self._poppler_available
        
        try:
            # Test with a dummy path
            from pdf2image.exceptions import PDFInfoNotInstalledError
            # This will fail but tells us if poppler is installed
            pdf2image.pdfinfo_from_path("dummy.pdf")
        except FileNotFoundError:
            # File not found is OK - means poppler is installed
            self._poppler_available = True
            return True
        except pdf2image.exceptions.PDFInfoNotInstalledError:
            self._poppler_available = False
            return False
        except Exception:
            # Assume available for other errors
            self._poppler_available = True
            return True
        
        return True
    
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
    
    def pdf_to_images(self, pdf_path: Path) -> List[Image.Image]:
        """
        Convert PDF pages to images
        
        Args:
            pdf_path: Path to PDF file
            
        Returns:
            List of PIL Images
            
        Raises:
            PopperNotFoundError: If Poppler is not installed
        """
        if not self.check_poppler_available():
            raise PopperNotFoundError()
        
        try:
            logger.info(f"Converting PDF to images at {self.dpi} DPI")
            images = pdf2image.convert_from_path(pdf_path, dpi=self.dpi)
            logger.info(f"Converted {len(images)} pages to images")
            return images
        except pdf2image.exceptions.PDFInfoNotInstalledError:
            raise PopperNotFoundError()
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
            # Convert PDF to images
            images = self.pdf_to_images(pdf_path)
            
            extracted_text = ""
            
            # Process each page
            for i, image in enumerate(images):
                page_num = i + 1
                logger.info(f"Processing page {page_num}/{len(images)} with VLM")
                
                try:
                    # Convert to base64
                    image_b64 = self.image_to_base64(image)
                    
                    # Extract text
                    page_text = self.vlm_client.extract_text_from_image(image_b64)
                    
                    if page_text and page_text.strip():
                        extracted_text += f"--- Page {page_num} ---\n"
                        extracted_text += page_text + "\n\n"
                    else:
                        logger.warning(f"Page {page_num}: No text extracted")
                        
                except Exception as e:
                    logger.error(f"Failed to process page {page_num}: {e}")
                    # Continue with next page
                    continue
            
            return extracted_text if extracted_text.strip() else STATUS_NO_TEXT
            
        except PopperNotFoundError:
            # Fall back to traditional extraction
            logger.warning("Poppler not found, falling back to traditional extraction")
            return self.extract_traditional(pdf_path)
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