class FactorioModManagerError(Exception):
    """Base exception for the library."""
    pass

class ModProcessingError(FactorioModManagerError):
    """Raised when processing a mod (parsing, evaluating) fails."""
    pass

class DownloadError(FactorioModManagerError):
    """Raised when a download from the Factorio Mod Portal fails."""
    pass

class EmptyFileError(DownloadError):
    """Raised when the downloaded mod file is empty."""
    pass

class DependencyResolutionError(FactorioModManagerError):
    """Raised when mod dependencies cannot be resolved."""
    pass
