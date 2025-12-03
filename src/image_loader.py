"""
ImageLoader component for scanning and validating original receipt images.

This module handles the discovery and validation of source images from the
original_data directory.
"""

from pathlib import Path
from typing import List
import logging


logger = logging.getLogger(__name__)


class ImageLoader:
    """Loads and validates original receipt images from the source directory.
    
    This component is responsible for:
    - Scanning the source directory for PNG files
    - Sorting images by filename in ascending order
    - Validating that exactly 100 images exist
    - Handling directory not found errors
    """
    
    def __init__(self, source_dir: Path):
        """Initialize the image loader.
        
        Args:
            source_dir: Path to the directory containing original images
        """
        self.source_dir = Path(source_dir)
    
    def scan_images(self) -> List[Path]:
        """Scan the source directory and return sorted list of PNG image paths.
        
        This method finds all PNG files in the source directory and sorts them
        by filename in ascending order to ensure consistent processing order.
        
        Returns:
            List of Path objects for PNG files, sorted by filename
            
        Raises:
            FileNotFoundError: If the source directory does not exist
            
        Requirements: 1.1, 1.2
        """
        # Check if directory exists
        if not self.source_dir.exists():
            error_msg = f"Source directory not found: {self.source_dir}"
            logger.error(error_msg)
            raise FileNotFoundError(error_msg)
        
        if not self.source_dir.is_dir():
            error_msg = f"Source path is not a directory: {self.source_dir}"
            logger.error(error_msg)
            raise NotADirectoryError(error_msg)
        
        # Find all PNG files
        png_files = list(self.source_dir.glob("*.png"))
        
        # Sort by filename in ascending order
        sorted_files = sorted(png_files, key=lambda p: p.name)
        
        logger.info(f"Found {len(sorted_files)} PNG files in {self.source_dir}")
        
        return sorted_files
    
    def validate_count(self, images: List[Path], expected: int = 100) -> bool:
        """Validate that the number of images matches the expected count.
        
        Args:
            images: List of image paths to validate
            expected: Expected number of images (default: 100)
            
        Returns:
            True if the count matches expected value
            
        Raises:
            ValueError: If the number of images does not match expected count
            
        Requirements: 1.4
        """
        actual_count = len(images)
        
        if actual_count != expected:
            error_msg = (
                f"Image count validation failed: "
                f"expected {expected} images, found {actual_count}"
            )
            logger.error(error_msg)
            raise ValueError(error_msg)
        
        logger.info(f"Image count validation passed: {actual_count} images")
        return True
