"""
Logger setup and configuration
"""
import logging
import colorlog
from pathlib import Path
from datetime import datetime
import os
import threading


class PauseOnIssueHandler(logging.Handler):
    """
    Logging handler that pauses execution on WARNING or ERROR and waits
    for the user to press Enter before continuing.

    Controlled by the environment variable PAUSE_ON_ISSUE (default: True).
    Set PAUSE_ON_ISSUE=False to disable (e.g. in CI / unattended runs).
    """

    def __init__(self):
        super().__init__(level=logging.WARNING)
        self._lock = threading.Lock()

    def emit(self, record: logging.LogRecord):
        if os.getenv('PAUSE_ON_ISSUE', 'True').lower() != 'true':
            return

        level_label = record.levelname
        color = '\033[93m' if record.levelno == logging.WARNING else '\033[91m'
        reset = '\033[0m'

        prompt = (
            f"\n{color}{'─' * 60}\n"
            f"⚠  {level_label} — execution paused\n"
            f"   {record.getMessage()}\n"
            f"   Press [Enter] to continue  |  Ctrl+C to abort\n"
            f"{'─' * 60}{reset}\n> "
        )

        import sys
        with self._lock:
            sys.stdout.write(prompt)
            sys.stdout.flush()
            try:
                sys.stdin.readline()
            except KeyboardInterrupt:
                sys.stdout.write("\n🛑 Aborted by user (Ctrl+C)\n")
                sys.stdout.flush()
                os._exit(1)


def setup_logger(name: str = None, log_level: str = None) -> logging.Logger:
    """
    Setup and configure logger with color output and file logging
    
    Args:
        name: Logger name (default: root logger)
        log_level: Log level (default: from env or INFO)
        
    Returns:
        Configured logger instance
    """
    # Get log level from environment or use default
    if log_level is None:
        log_level = os.getenv('LOG_LEVEL', 'INFO')
    
    # Create logger
    logger = logging.getLogger(name)
    logger.setLevel(getattr(logging, log_level.upper()))
    
    # Avoid duplicate handlers
    if logger.handlers:
        return logger

    # Console handler with colors
    console_handler = colorlog.StreamHandler()
    console_formatter = colorlog.ColoredFormatter(
        '%(log_color)s%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S',
        log_colors={
            'DEBUG': 'cyan',
            'INFO': 'green',
            'WARNING': 'yellow',
            'ERROR': 'red',
            'CRITICAL': 'red,bg_white',
        }
    )
    console_handler.setFormatter(console_formatter)
    logger.addHandler(console_handler)

    # Pause-on-issue handler — pauses execution on WARNING/ERROR for user review
    logger.addHandler(PauseOnIssueHandler())

    # File handler (if enabled)
    log_to_file = os.getenv('LOG_TO_FILE', 'True').lower() == 'true'
    if log_to_file:
        log_dir = Path('logs')
        log_dir.mkdir(exist_ok=True)

        log_file = log_dir / f"automation_{datetime.now().strftime('%Y%m%d')}.log"
        file_handler = logging.FileHandler(log_file, encoding='utf-8')
        file_formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        file_handler.setFormatter(file_formatter)
        logger.addHandler(file_handler)
    
    return logger
