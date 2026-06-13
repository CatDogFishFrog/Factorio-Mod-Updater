import sys
from loguru import logger
import os

def setup_logger(log_dir: str = "logs"):
    """
    Configures loguru to log to both a file (all levels, high detail) and the console (warnings/errors only).
    """
    # Remove default handlers
    logger.remove()

    os.makedirs(log_dir, exist_ok=True)
    log_file = os.path.join(log_dir, "factorio_mod_manager.log")

    # Console Handler: Warnings and Errors only (INFO if requested by user in future, but based on prompt we keep critical stuff)
    # The prompt says: "у консоль тільки критичні попередження, помилки та винятки"
    logger.add(
        sys.stderr,
        level="WARNING",
        format="<level>{level: <8}</level> | <cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> - <level>{message}</level>",
        enqueue=True,
    )

    # File Handler: Every single action (TRACE/DEBUG) with telemetry
    logger.add(
        log_file,
        level="TRACE",
        rotation="10 MB",
        retention="5 days",
        format="{time:YYYY-MM-DD HH:mm:ss.SSS} | {level: <8} | {name}:{function}:{line} | {message}",
        enqueue=True,
        backtrace=True,
        diagnose=True,
    )

# Initialize with default settings on import
setup_logger()

# Optional decorator for timing functions
import time
from functools import wraps

def time_it(func):
    """Decorator to measure and log execution time of a function."""
    @wraps(func)
    def wrapper(*args, **kwargs):
        start = time.perf_counter()
        result = func(*args, **kwargs)
        end = time.perf_counter()
        logger.debug(f"Telemetry: Function '{func.__name__}' executed in {end - start:.4f} seconds.")
        return result
    return wrapper
