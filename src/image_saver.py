"""
ImageSaver component for saving synthetic receipt images.

This module handles the creation of the output directory and saving of
generated images with proper naming conventions.
"""

from pathlib import Path
import logging


logger = logging.getLogger(__name__)


class ImageSaver:
    """Saves synthetic receipt images to the output directory.
    
    This component is responsible for:
    - Creating the output directory if it doesn't exist
    - Saving image bytes to files with order ID naming format
    - Verifying file write success
    - Handling file I/O errors gracefully
    """
    
    def __init__(self, output_dir: Path):
        """Initialize the image saver.
        
        Args:
            output_dir: Path to the directory where synthetic images will be saved
        """
        self.output_dir = Path(output_dir)
    
    def ensure_output_dir(self) -> None:
        """Create the output directory if it doesn't exist.
        
        This method creates the output directory and any necessary parent
        directories. If the directory already exists, no action is taken.
        
        Raises:
            OSError: If directory creation fails due to permissions or other I/O errors
            
        Requirements: 4.3
        """
        try:
            self.output_dir.mkdir(parents=True, exist_ok=True)
            logger.info(f"Output directory ready: {self.output_dir}")
        except OSError as e:
            error_msg = f"Failed to create output directory {self.output_dir}: {e}"
            logger.error(error_msg)
            raise OSError(error_msg) from e
    
    def save(self, image_data: bytes, order_id: str) -> Path:
        """Save image bytes to file with order ID naming format.
        
        This method saves the provided image data to a PNG file named according
        to the order ID (e.g., "0001.png"). If a file with the same name exists,
        it will be overwritten.
        
        Args:
            image_data: The image data as bytes
            order_id: The order identifier (e.g., "0001")
            
        Returns:
            Path to the saved image file
            
        Raises:
            ValueError: If image_data is empty or order_id is invalid
            OSError: If file write fails due to permissions or other I/O errors
            
        Requirements: 4.1, 4.2, 4.4, 4.5, 8.4
        """
        # Validate inputs
        if not image_data:
            error_msg = f"Cannot save empty image data for order {order_id}"
            logger.error(error_msg)
            raise ValueError(error_msg)
        
        if not order_id:
            error_msg = "Order ID cannot be empty"
            logger.error(error_msg)
            raise ValueError(error_msg)
        
        # Construct file path with order ID naming format
        filename = f"{order_id}.png"
        file_path = self.output_dir / filename
        
        try:
            # Write image data to file
            file_path.write_bytes(image_data)
            
            # Verify file was written successfully
            if not file_path.exists():
                error_msg = f"File verification failed: {file_path} does not exist after write"
                logger.error(error_msg)
                raise OSError(error_msg)
            
            # Verify file has content
            file_size = file_path.stat().st_size
            if file_size == 0:
                error_msg = f"File verification failed: {file_path} is empty after write"
                logger.error(error_msg)
                raise OSError(error_msg)
            
            logger.info(f"Successfully saved image: {file_path} ({file_size} bytes)")
            return file_path
            
        except OSError as e:
            error_msg = f"Failed to save image for order {order_id} to {file_path}: {e}"
            logger.error(error_msg)
            raise OSError(error_msg) from e

