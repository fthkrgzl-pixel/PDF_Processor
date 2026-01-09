"""
Custom exceptions for PDF Processing System
"""

class PDFProcessingError(Exception):
    """Base exception for PDF processing errors"""
    pass

class PopperNotFoundError(PDFProcessingError):
    """Raised when Poppler binaries are not found"""
    def __init__(self, message=None):
        if message is None:
            message = (
                "Poppler not found. Please install poppler binaries:\n"
                "Windows: https://blog.alivate.com.au/poppler-windows/\n"
                "Linux: sudo apt install poppler-utils\n"
                "macOS: brew install poppler\n\n"
                "After installation, restart your terminal."
            )
        super().__init__(message)

class LMStudioConnectionError(PDFProcessingError):
    """Raised when connection to LM Studio fails"""
    pass

class VLMProcessingError(PDFProcessingError):
    """Raised when VLM processing fails"""
    pass

class InvalidConfigurationError(PDFProcessingError):
    """Raised when configuration is invalid"""
    pass

class InvalidPathError(PDFProcessingError):
    """Raised when provided path is invalid"""
    pass

class RemoteServerError(PDFProcessingError):
    """Raised when remote server operations fail"""
    pass