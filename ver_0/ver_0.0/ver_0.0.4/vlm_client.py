"""
VLM (Vision-Language Model) Client for LM Studio API integration
Implements retry logic, connection testing, and exponential backoff
"""

import time
import logging
from typing import Optional
import requests
from PIL import Image

from constants import DEFAULT_CONFIG, VLM_MODEL_PRIORITY_LIST
from exceptions import VLMConnectionError, VLMDeviceLostError

logger = logging.getLogger(__name__)

class VLMClient:
    """
    Client for interacting with LM Studio's VLM API endpoint.
    Implements retry logic, connection testing, and exponential backoff.
    """
    
    def __init__(self,
                base_url: str,
                timeout: int = 30,
                max_retries: int = 3,
                retry_delay: float = 2.0,
                verify_ssl: bool = True,
                max_tokens: int = 1024,
                model_priority_list: Optional[list] = None,
                stop_callback: Optional[callable] = None):
        """
        Initialize VLM client
        
        Args:
            base_url: Base URL of LM Studio server (e.g., "http://localhost:1234/v1")
            timeout: Request timeout in seconds
            max_retries: Maximum number of retry attempts
            retry_delay: Initial delay between retries (exponential backoff)
            verify_ssl: Whether to verify SSL certificates
            stop_callback: Optional callable that returns True if processing should stop
        """
        self.base_url = base_url.rstrip('/')
        self.timeout = timeout
        self.max_retries = max_retries
        self.retry_delay = retry_delay
        self.stop_callback = stop_callback
        
        # Automatically disable SSL verification for localhost/127.0.0.1 since LM Studio uses HTTP only
        if "localhost" in base_url or "127.0.0.1" in base_url:
            self.verify_ssl = False
        else:
            self.verify_ssl = verify_ssl
        self.max_tokens = max_tokens
        self.model_priority_list = model_priority_list or VLM_MODEL_PRIORITY_LIST

        # 🔒 Connection check throttling (prevents server overload)
        self._last_check = 0.0
        self._check_interval = 30  # seconds
        
    def _should_stop(self) -> bool:
        """Check if stop has been requested"""
        if self.stop_callback and self.stop_callback():
            logger.info("VLM client stopped by user request")
            return True
        return False

    def test_connection(self) -> bool:
        """
        Test connection to VLM server by requesting available models
        
        Returns:
            True if connection successful, False otherwise
        """
        if self._should_stop():
            return False
        try:
            url = f"{self.base_url}/models"
            response = requests.get(
                url,
                timeout=self.timeout,
                verify=self.verify_ssl
            )
            
            if response.status_code == 200:
                models_data = response.json().get('data', [])
                if len(models_data) > 0:
                    logger.info(f"Connected to VLM server at {self.base_url} with {len(models_data)} models available")
                    return True
                else:
                    logger.warning(f"VLM server connected but no models available at {self.base_url}")
                    return False
            else:
                logger.warning(f"VLM server returned status code {response.status_code} at {self.base_url}")
                return False
        except Exception as e:
            logger.error(f"Failed to connect to VLM server at {self.base_url}: {e}")
            return False
    
    def extract_text_from_image(self, image_b64: str, excluded_models: Optional[list] = None) -> str:
        current_time = time.time()
        """
        Extract text from base64-encoded image using VLM model
        
        Args:
            image_b64: Base64-encoded image string
            excluded_models: List of model IDs to exclude from selection
            
        Returns:
            Extracted text
        """
        if self._should_stop():
            raise VLMConnectionError("Processing stopped by user")

        # Check server status immediately before request
        if current_time - self._last_check > self._check_interval:
            if not self.test_connection():
                logger.warning("VLM server is unreachable or overloaded — skipping request")
                raise VLMConnectionError(self.base_url)
            self._last_check = current_time

        payload = {
            "model": self._select_best_model(),
            "messages": [
                {
                    "role": "user",
                    "content": [
                        {
                            "type": "text",
                            "text": "Describe the text in this image. Return only the extracted text, nothing else." 
                        },
                        {
                            "type": "image_url",
                            "image_url": {
                                "url": f"data:image/png;base64,{image_b64}"
                            }
                        }
                    ]
                }
            ],
            "max_tokens": self.max_tokens
        }
        
        for attempt in range(self.max_retries):
            try:
                url = f"{self.base_url}/chat/completions"
                response = requests.post(
                    url,
                    json=payload,
                    timeout=self.timeout,
                    verify=self.verify_ssl
                )
                
                if response.status_code == 200:
                    result = response.json()
                    text = result.get('choices', [{}])[0].get('message', {}).get('content', '').strip()
                    logger.info("VLM extraction successful")
                    return text
                else:
                    error_text = response.text
                    logger.warning(f"VLM request failed with status {response.status_code}: {error_text}")
                    # Check for Device Lost (GPU crash) OR empty error (often implies crash)
                    if "ErrorDeviceLost" in error_text or '{"error":""}' in error_text:
                        raise VLMDeviceLostError()
            
            except VLMDeviceLostError:
                logger.warning("Device Lost detected - propagating to extractor for resize")
                raise

            except requests.exceptions.Timeout:
                logger.warning(f"Request timeout on attempt {attempt + 1}/{self.max_retries}")
            
            except requests.exceptions.ConnectionError:
                logger.warning(f"Connection error on attempt {attempt + 1}/{self.max_retries}")
            
            except Exception as e:
                logger.error(f"Unexpected error on attempt {attempt + 1}/{self.max_retries}: {e}")
            
            # Wait before retry (exponential backoff)
            if attempt < self.max_retries - 1:
                wait_time = self.retry_delay * (2 ** attempt)
                logger.info(f"Waiting {wait_time} seconds before retry...")
                
                # Interruptible sleep
                start_wait = time.time()
                while time.time() - start_wait < wait_time:
                    if self._should_stop():
                        raise VLMConnectionError("Processing stopped by user")
                    time.sleep(0.5)
        
        # All attempts failed
        raise VLMConnectionError(self.base_url)
    
    def get_available_models(self) -> list:
        """
        Get list of available models from the server
        
        Returns:
            List of model names
        """
        try:
            url = f"{self.base_url}/models"
            response = requests.get(
                url,
                timeout=self.timeout,
                verify=self.verify_ssl
            )
            if response.status_code == 200:
                models_data = response.json().get('data', [])
                return [model['id'] for model in models_data]
            else:
                logger.warning(f"Failed to get models list: {response.status_code}")
                return []
        except Exception as e:
            logger.error(f"Error getting available models: {e}")
            return []

    def _select_best_model(self, excluded_models: Optional[list] = None) -> str:
        """
        Select the best available model from server based on priority list.
        
        Returns:
            The first model from VLM_MODEL_PRIORITY_LIST that is available on server,
            or fallback to first available model if none match.
            
        Raises:
            VLMConnectionError if no models are available at all
        """
        available_models = self.get_available_models()
        
        if not available_models:
            raise VLMConnectionError(self.base_url)
        
        # Try matching models from priority list in order
        for preferred_model in self.model_priority_list:
            if excluded_models and preferred_model in excluded_models:
                continue
            if preferred_model in available_models:
                logger.info(f"Selected preferred model: {preferred_model}")
                return preferred_model
        
        # Fallback: use first available model (that isn't excluded)
        for model in available_models:
            if excluded_models and model in excluded_models:
                continue
            logger.warning(f"No preferred models found; using fallback: {model}")
            return model
            
        # If all valid models are excluded
        if excluded_models:
            raise VLMConnectionError("All available models have been excluded/failed")
        
        fallback_model = available_models[0]
        logger.warning(f"No preferred models found; using fallback: {fallback_model}")
        return fallback_model

    def cleanup_text(self, text: str) -> str:
        """
        Clean up text using VLM model (LLM mode)
        
        Args:
            text: Raw text to clean
            
        Returns:
            Cleaned text
        """
        if not text or not text.strip():
            return text
            
        # Check connection throttled
        current_time = time.time()
        if current_time - self._last_check > self._check_interval:
             if not self.test_connection():
                 logger.warning("VLM server unreachable during cleanup")
                 return text
             self._last_check = current_time

        payload = {
            "model": self._select_best_model(),
            "messages": [
                {
                    "role": "system",
                    "content": "You are a professional editor for academic papers. Your job is to fix typos, merge broken paragraphs, and improve the readability of raw OCR text. Rules: 1. Do NOT summarize or shorten the text. 2. Do NOT cut any content. 3. Do NOT add comments or conversational filler. 4. Return ONLY the cleaned text."
                },
                {
                    "role": "user",
                    "content": text
                }
            ],
            "max_tokens": -1,
            "stream": True
        }
        
        for attempt in range(self.max_retries):
            if self._should_stop():
                return text

            try:
                url = f"{self.base_url}/chat/completions"
                cleaned_text = ""
                
                with requests.post(
                    url,
                    json=payload,
                    timeout=self.timeout,  # Use configured timeout for TTFB
                    verify=self.verify_ssl,
                    stream=True
                ) as response:
                    if response.status_code != 200:
                        logger.warning(f"Cleanup failed: {response.status_code}")
                        continue
                        
                    # Process stream
                    import json
                    for line in response.iter_lines(decode_unicode=False):
                        if self._should_stop():
                            return text
                        if line:
                            # Manually decode as UTF-8 to ensure correct handling of standard characters
                            try:
                                line = line.decode('utf-8')
                            except UnicodeDecodeError:
                                # Fallback or skip partial byte chunks (should be rare with iter_lines)
                                continue
                            
                            if line.startswith('data: '):
                                data_str = line[6:]
                                if data_str == '[DONE]':
                                    break
                                try:
                                    data = json.loads(data_str)
                                    delta = data.get('choices', [{}])[0].get('delta', {})
                                    content = delta.get('content', '')
                                    if content:
                                        cleaned_text += content
                                except json.JSONDecodeError:
                                    continue
                
                if cleaned_text:
                    logger.info("Text cleanup successful (streamed)")
                    return cleaned_text.strip()
                    
            except Exception as e:
                logger.error(f"Cleanup error on attempt {attempt+1}: {e}")
                
            # Wait
            if attempt < self.max_retries - 1:
                time.sleep(1)
        
        return text