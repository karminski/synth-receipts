"""
Configuration loader for the Receipt Image Synthesizer.

This module handles loading and validating configuration from environment
variables and .env files.
"""

import os
import logging
from pathlib import Path
from typing import Optional

from dotenv import load_dotenv

from models import Config


logger = logging.getLogger(__name__)


class ConfigurationError(Exception):
    """Raised when required configuration is missing or invalid."""
    pass


def load_config(env_file: Optional[Path] = None) -> Config:
    """Load configuration from environment variables and .env file.
    
    This function loads configuration in the following order:
    1. Load from .env file (if it exists)
    2. Read from system environment variables (overrides .env)
    
    Args:
        env_file: Optional path to .env file. If None, looks for .env in current directory.
    
    Returns:
        Config object with validated configuration
        
    Raises:
        ConfigurationError: If GEMINI_API_KEY is not found or other validation fails
        
    Requirements:
        - 6.1: Load configuration from .env file in project root
        - 6.2: Read GEMINI_API_KEY environment variable
        - 6.3: Check system environment if .env doesn't exist
        - 6.4: Report error and terminate if API key not found
    """
    # Load .env file if it exists
    if env_file is None:
        env_file = Path(".env")
    
    logger.info("Loading configuration...")
    
    if env_file.exists():
        logger.info(f"Loading configuration from {env_file}")
        load_dotenv(env_file)
    else:
        logger.info("No .env file found, using system environment variables")
    # If .env doesn't exist, dotenv will just use system environment variables
    
    # Read required configuration
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        logger.critical("GEMINI_API_KEY not found in environment")
        raise ConfigurationError(
            "GEMINI_API_KEY not found. Please set it in .env file or system environment."
        )
    
    # Read optional configuration with defaults
    model_name = os.getenv("MODEL_NAME", "gemini-2.0-flash-exp")
    source_dir = Path(os.getenv("SOURCE_DIR", "original_data"))
    output_dir = Path(os.getenv("OUTPUT_DIR", "synthetic_data"))
    
    # Read timeout configuration (default: 300 seconds)
    timeout_str = os.getenv("REQUEST_TIMEOUT", "300")
    try:
        timeout = int(timeout_str)
    except ValueError:
        logger.warning(f"Invalid REQUEST_TIMEOUT value '{timeout_str}', using default 300 seconds")
        timeout = 300
    
    # Recipe file is optional and not in .env.example, but we support it
    recipe_file_str = os.getenv("RECIPE_FILE")
    recipe_file = Path(recipe_file_str) if recipe_file_str else None
    
    logger.info(f"Configuration loaded successfully:")
    logger.info(f"  - API Key: {api_key[:4]}..." if len(api_key) > 4 else "  - API Key: (configured)")
    logger.info(f"  - Model: {model_name}")
    logger.info(f"  - Source Directory: {source_dir}")
    logger.info(f"  - Output Directory: {output_dir}")
    logger.info(f"  - Request Timeout: {timeout} seconds")
    if recipe_file:
        logger.info(f"  - Recipe File: {recipe_file}")
    
    return Config(
        api_key=api_key,
        source_dir=source_dir,
        output_dir=output_dir,
        recipe_file=recipe_file,
        model_name=model_name,
        timeout=timeout
    )
