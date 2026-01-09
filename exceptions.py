"""
Custom exceptions for PDF Processing System
"""

class PDFProcessingError(Exception):
    """Base exception for PDF processing errors"""
    pass



class VLMConnectionError(PDFProcessingError):
    """Exception raised when VLM server connection fails"""
    def __init__(self, url: str):
        super().__init__(f"Failed to connect to VLM server at {url}")

class VLMDeviceLostError(VLMConnectionError):
    """Exception raised when VLM server reports DeviceLost (GPU crash/timeout)"""
    def __init__(self, message: str = "Device lost"):
        super(PDFProcessingError, self).__init__(f"VLM Server Error: {message}")

class InvalidConfigError(PDFProcessingError):
    """Exception raised when configuration is invalid"""
    pass

class ResourceDetectionError(PDFProcessingError):
    """Exception raised when hardware resource detection fails"""
    pass