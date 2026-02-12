import logging
import time
from config import Config

def setup_logging():
    """Configure centralized logging."""
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(levelname)s - %(message)s',
        handlers=[
            logging.StreamHandler(),
            logging.FileHandler(Config.LOG_FILE)
        ]
    )
    return logging.getLogger(__name__)

class StreamlitLogHandler(logging.Handler):
    """Logging handler to redirect logs to a Streamlit container."""
    def __init__(self, container):
        super().__init__()
        self.container = container
        
    def emit(self, record):
        log_entry = self.format(record)
        self.container.code(log_entry, language=None)

def timer(func):
    """Decorator to measure execution time of functions."""
    def wrapper(*args, **kwargs):
        start_time = time.time()
        result = func(*args, **kwargs)
        duration = time.time() - start_time
        return result, duration
    return wrapper
