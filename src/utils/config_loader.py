"""
Configuration loader utilities
"""
import json
from pathlib import Path
from typing import Dict
import logging
from dotenv import load_dotenv
import os

logger = logging.getLogger(__name__)


def load_config(config_path: str = 'config/settings.json') -> Dict:
    """
    Load configuration from JSON file
    
    Args:
        config_path: Path to config file
        
    Returns:
        Configuration dictionary
    """
    try:
        path = Path(config_path)
        if not path.exists():
            logger.warning(f"Config file not found: {config_path}, using defaults")
            return {}
        
        with open(path, 'r', encoding='utf-8') as f:
            config = json.load(f)
        
        logger.info(f"Configuration loaded from: {config_path}")
        return config
        
    except Exception as e:
        logger.error(f"Error loading config: {e}", exc_info=True)
        return {}


def load_env() -> Dict:
    """
    Load environment variables from .env file
    
    Returns:
        Dictionary of environment variables
    """
    # Load .env file
    env_path = Path('.env')
    if env_path.exists():
        load_dotenv(env_path)
        logger.info("Environment variables loaded from .env")
    else:
        logger.warning(".env file not found, using system environment variables")
    
    # Return relevant environment variables as dict
    return {
        'HEADLESS_MODE': os.getenv('HEADLESS_MODE', 'False'),
        'BROWSER_TYPE': os.getenv('BROWSER_TYPE', 'chromium'),
        'SLOW_MO': os.getenv('SLOW_MO', '100'),
        'DEFAULT_TIMEOUT': os.getenv('DEFAULT_TIMEOUT', '30000'),
        'NAVIGATION_TIMEOUT': os.getenv('NAVIGATION_TIMEOUT', '60000'),
        'DATA_SOURCE': os.getenv('DATA_SOURCE', 'excel'),
        'EXCEL_FILE_PATH': os.getenv('EXCEL_FILE_PATH', 'data/input/insurance_data.xlsx'),
        'TARGET_URL': os.getenv('TARGET_URL', ''),
        'LOGIN_REQUIRED': os.getenv('LOGIN_REQUIRED', 'False'),
        'USERNAME': os.getenv('USERNAME', ''),
        'PASSWORD': os.getenv('PASSWORD', ''),
        'LOG_LEVEL': os.getenv('LOG_LEVEL', 'INFO'),
        'LOG_TO_FILE': os.getenv('LOG_TO_FILE', 'True'),
        'SAVE_SCREENSHOTS': os.getenv('SAVE_SCREENSHOTS', 'True'),
        'SAVE_REPORTS': os.getenv('SAVE_REPORTS', 'True'),
    }
