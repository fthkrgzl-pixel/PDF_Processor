"""
VLM API client with retry logic and error handling
"""

import time
import logging
from typing import Optional, Dict, Any
from openai import OpenAI, OpenAIError

from constants import *
from exceptions import LMStudioConnectionError, VLMProcessingError
from utils import validate_url

logger = logging.getLogger(__name__)

class VLMClient:
    """Client for interacting with VLM API (LM Studio)"""
    
    def __init__(
        self,
        base_url: str,
        timeout: int = DEFAULT_TIMEOUT,
        max_retries: int = API_RETRY_ATTEMPTS,
        retry_delay: int = API_RETRY_DELAY,
        verify_ssl: bool = True
    ):
        """
        Initialize VLM client
        
        Args:
            base_url: Base URL for API
            timeout: Request timeout in seconds
            max_retries: Maximum number of retry attempts
            retry_delay: Delay between retries in seconds
            verify_ssl: Whether to verify SSL certificates
        """
        # Validate URL
        validate_url(base_url)
        
        self.base_url = base_url
        self.timeout = timeout
        self.max_retries = max_retries
        self.retry_delay = retry_delay
        self.verify_ssl = verify_ssl
        
        # Initialize OpenAI client
        try:
            self.client = OpenAI(
                base_url=base_url,
                api_key="lm-studio",  # LM Studio doesn't require real key
                timeout=timeout
            )
            logger.info(f"VLM client initialized for {base_url}")
        except Exception as e:
            logger.error(f"Failed to initialize VLM client: {e}")
            raise LMStudioConnectionError(f"Failed to initialize client: {e}")
    
    def test_connection(self) -> bool:
        """
        Test connection to VLM server
        
        Returns:
            True if connection successful
        """
        try:
            # Try to list models as a connection test
            models = self.client.models.list()
            logger.info(f"Connection test successful. Available models: {len(models.data)}")
            return True
        except Exception as e:
            logger.error(f"Connection test failed: {e}")
            return False
    
    def extract_text_from_image(
        self,
        image_base64: str,
        prompt: str = VLM_EXTRACTION_PROMPT,
        max_tokens: int = DEFAULT_MAX_TOKENS,
        temperature: float = DEFAULT_TEMPERATURE
    ) -> str:
        """
        Extract text from image using VLM
        
        Args:
            image_base64: Base64-encoded image
            prompt: Extraction prompt
            max_tokens: Maximum tokens in response
            temperature: Sampling temperature
            
        Returns:
            Extracted text
            
        Raises:
            VLMProcessingError: If extraction fails after retries
        """
        messages = [
            {
                "role": "user",
                "content": [
                    {"type": "text", "text": prompt},
                    {
                        "type": "image_url",
                        "image_url": {"url": f"data:image/png;base64,{image_base64}"}
                    }
                ]
            }
        ]
        
        last_error = None
        
        for attempt in range(self.max_retries):
            try:
                response = self.client.chat.completions.create(
                    model="local-model",
                    messages=messages,
                    max_tokens=max_tokens,
                    temperature=temperature
                )
                
                text = response.choices[0].message.content.strip()
                
                if not text:
                    logger.warning("VLM returned empty response")
                    return ""
                
                return text
                
            except OpenAIError as e:
                last_error = e
                logger.warning(
                    f"VLM API error (attempt {attempt + 1}/{self.max_retries}): {e}"
                )
                
                if attempt < self.max_retries - 1:
                    time.sleep(self.retry_delay * (attempt + 1))  # Exponential backoff
                
            except Exception as e:
                last_error = e
                logger.error(f"Unexpected error during VLM extraction: {e}")
                break
        
        # All retries failed
        error_msg = f"VLM extraction failed after {self.max_retries} attempts: {last_error}"
        logger.error(error_msg)
        raise VLMProcessingError(error_msg)
    
    def get_stats(self) -> Dict[str, Any]:
        """
        Get client statistics
        
        Returns:
            Dictionary with client stats
        """
        return {
            'base_url': self.base_url,
            'timeout': self.timeout,
            'max_retries': self.max_retries,
            'retry_delay': self.retry_delay,
            'verify_ssl': self.verify_ssl
        }
    
    def __repr__(self):
        return f"VLMClient(base_url='{self.base_url}', timeout={self.timeout})"