"""
ReceiptSynthesizer - Main orchestrator for the receipt image synthesis system.

This module coordinates all components to execute the full pipeline:
scan images → generate prompts → call API → save images → build dataset
"""

import argparse
import logging
import sys
from pathlib import Path
from typing import List

from models import Config, ProcessingReport
from image_loader import ImageLoader
from prompt_generator import PromptGenerator
from gemini_client import GeminiClient
from image_saver import ImageSaver
from dataset_builder import DatasetBuilder
from config_loader import load_config, ConfigurationError


logger = logging.getLogger(__name__)


class ReceiptSynthesizer:
    """Main orchestrator that coordinates all components for receipt synthesis.
    
    This class initializes all components and manages the complete pipeline
    for processing original images into synthetic Chinese receipt images with
    structured dataset output.
    
    Requirements: 8.1, 8.4
    """
    
    def __init__(self, config: Config):
        """Initialize the receipt synthesizer with all components.
        
        Args:
            config: Configuration object containing API key, directories, etc.
        """
        self.config = config
        
        # Initialize all components
        logger.info("Initializing ReceiptSynthesizer components...")
        
        self.image_loader = ImageLoader(config.source_dir)
        logger.debug(f"ImageLoader initialized with source: {config.source_dir}")
        
        self.prompt_generator = PromptGenerator(config.recipe_file)
        logger.debug("PromptGenerator initialized")
        
        self.gemini_client = GeminiClient(config.api_key, config.model_name, config.timeout)
        logger.debug(f"GeminiClient initialized with model: {config.model_name}, timeout: {config.timeout}s")
        
        self.image_saver = ImageSaver(config.output_dir)
        logger.debug(f"ImageSaver initialized with output: {config.output_dir}")
        
        self.dataset_builder = DatasetBuilder()
        logger.debug("DatasetBuilder initialized")
        
        # Tracking for successful and failed orders
        self.successful_orders: List[str] = []
        self.failed_orders: List[tuple] = []  # List of (order_id, error_message)
        
        logger.info("All components initialized successfully")
    
    def process_single_image(self, image_path: Path, order_id: str) -> bool:
        """Process a single image through the full pipeline.
        
        This method handles one image through all steps:
        1. Generate prompt with order data
        2. Call Gemini API to edit the image
        3. Save the synthetic image
        4. Add order data to dataset
        
        Error handling is implemented at each step to ensure that failures
        are logged and tracked, but don't stop processing of other images.
        
        Args:
            image_path: Path to the original image file
            order_id: The order identifier (e.g., "0001")
            
        Returns:
            True if processing succeeded, False if any step failed
            
        Requirements: 8.1, 8.4
        """
        try:
            logger.info(f"Processing order {order_id}: {image_path.name}")
            
            # Step 1: Generate prompt and extract order data
            try:
                prompt_text, order_data = self.prompt_generator.generate(order_id)
                logger.debug(f"Order {order_id}: Prompt generated successfully")
            except Exception as e:
                error_msg = f"Prompt generation failed: {str(e)}"
                logger.error(f"Order {order_id}: {error_msg}")
                self.failed_orders.append((order_id, error_msg))
                return False
            
            # Step 2: Call Gemini API to edit the image
            try:
                synthetic_image_data = self.gemini_client.edit_image(image_path, prompt_text)
                logger.debug(f"Order {order_id}: Image edited successfully via Gemini API")
            except Exception as e:
                error_msg = f"Gemini API call failed: {str(e)}"
                logger.error(f"Order {order_id}: {error_msg}")
                self.failed_orders.append((order_id, error_msg))
                return False
            
            # Step 3: Save the synthetic image
            try:
                image_filename = f"{order_id}.png"
                saved_path = self.image_saver.save(synthetic_image_data, order_id)
                logger.debug(f"Order {order_id}: Image saved to {saved_path}")
            except Exception as e:
                error_msg = f"Image save failed: {str(e)}"
                logger.error(f"Order {order_id}: {error_msg}")
                self.failed_orders.append((order_id, error_msg))
                return False
            
            # Step 4: Add order data to dataset
            try:
                self.dataset_builder.add_order(order_data, image_filename)
                logger.debug(f"Order {order_id}: Added to dataset")
            except Exception as e:
                error_msg = f"Dataset addition failed: {str(e)}"
                logger.error(f"Order {order_id}: {error_msg}")
                self.failed_orders.append((order_id, error_msg))
                return False
            
            # Success!
            self.successful_orders.append(order_id)
            logger.info(f"Order {order_id}: Processing completed successfully")
            return True
            
        except Exception as e:
            # Catch-all for any unexpected errors
            error_msg = f"Unexpected error: {str(e)}"
            logger.error(f"Order {order_id}: {error_msg}", exc_info=True)
            self.failed_orders.append((order_id, error_msg))
            return False
    
    def _check_existing_images(self) -> set:
        """Check which order IDs already have generated images.
        
        Returns:
            Set of order IDs (as strings) that already exist in output directory
        """
        existing_ids = set()
        
        if not self.config.output_dir.exists():
            return existing_ids
        
        # Scan for existing PNG files in output directory
        for img_path in self.config.output_dir.glob("*.png"):
            # Extract order ID from filename (e.g., "0001.png" -> "0001")
            order_id = img_path.stem
            if order_id.isdigit() and len(order_id) == 4:
                existing_ids.add(order_id)
        
        return existing_ids
    
    def run(self) -> ProcessingReport:
        """Execute the full receipt synthesis pipeline.
        
        This method orchestrates the complete workflow:
        1. Display startup message
        2. Scan and validate images
        3. Check for existing images (resume support)
        4. Process each image with progress display
        5. Save dataset
        6. Display final summary report
        
        Returns:
            ProcessingReport with execution summary
            
        Requirements: 7.1, 7.2, 7.3, 7.4, 8.5
        """
        # Display startup message (Requirement 7.1)
        print("Receipt Image Synthesizer v1.0")
        print("=" * 50)
        print()
        
        logger.info("=" * 60)
        logger.info("Receipt Image Synthesizer v1.0 - Starting execution")
        logger.info("=" * 60)
        
        try:
            # Scan images
            logger.info("Phase 1: Scanning source images")
            print("Scanning images...", end=" ", flush=True)
            images = self.image_loader.scan_images()
            print(f"Found {len(images)} images ✓")
            logger.info(f"Successfully scanned {len(images)} images from {self.config.source_dir}")
            
            # Validate count
            logger.info("Phase 2: Validating image count")
            try:
                self.image_loader.validate_count(images, expected=100)
                logger.info("Image count validation passed")
            except ValueError as e:
                logger.critical(f"Image count validation failed: {str(e)}")
                print(f"\n✗ Error: {str(e)}")
                return ProcessingReport(
                    total=len(images),
                    successful=0,
                    failed=len(images),
                    errors=[("N/A", str(e))]
                )
            
            # Initialize Gemini API
            logger.info("Phase 3: Initializing Gemini API client")
            print("Initializing Gemini API...", end=" ", flush=True)
            print("✓")
            logger.info("Gemini API client ready")
            
            # Ensure output directory exists
            logger.info("Phase 4: Preparing output directory")
            self.image_saver.ensure_output_dir()
            logger.info(f"Output directory ready: {self.config.output_dir}")
            
            # Check for existing images (resume support)
            existing_images = set()
            skipped_count = 0
            if not self.config.overwrite:
                logger.info("Phase 4.5: Checking for existing images (resume mode)")
                existing_images = self._check_existing_images()
                if existing_images:
                    skipped_count = len(existing_images)
                    logger.info(f"Found {skipped_count} existing images, will skip them")
                    print(f"Resume mode: Found {skipped_count} existing images, will skip them")
                    
                    # Load existing dataset to preserve previous orders
                    dataset_path = self.config.output_dir / "dataset.json"
                    if dataset_path.exists():
                        loaded_count = self.dataset_builder.load_existing(dataset_path)
                        logger.info(f"Loaded {loaded_count} orders from existing dataset.json")
                        print(f"Loaded {loaded_count} orders from existing dataset.json")
                    else:
                        logger.warning("Found existing images but no dataset.json - will create new dataset")
                else:
                    logger.info("No existing images found, will process all")
            else:
                logger.info("Overwrite mode: Will regenerate all images")
                print("Overwrite mode: Will regenerate all existing images")
            
            print()
            print("Processing images:")
            logger.info("Phase 5: Processing images through pipeline")
            logger.info(f"Starting batch processing of {len(images)} images")
            
            # Process each image (Requirements 7.2, 7.3)
            total_images = len(images)
            for idx, image_path in enumerate(images, start=1):
                # Generate order ID (0001 to 0100)
                order_id = f"{idx:04d}"
                
                # Skip if image already exists and not in overwrite mode
                if not self.config.overwrite and order_id in existing_images:
                    # Display progress bar
                    percentage = int((idx / total_images) * 100)
                    bar_length = 40
                    filled_length = int(bar_length * idx // total_images)
                    bar = '█' * filled_length + '-' * (bar_length - filled_length)
                    
                    print(f"\r[{bar}] {idx}/{total_images} ({percentage}%) - Order {order_id}", end="", flush=True)
                    print(f"\r  ⊙ {order_id}: Skipped (already exists)" + " " * 50)
                    
                    logger.info(f"Order {order_id}: Skipped (already exists)")
                    self.successful_orders.append(order_id)
                    continue
                
                # Display progress bar (Requirement 7.2)
                percentage = int((idx / total_images) * 100)
                bar_length = 40
                filled_length = int(bar_length * idx // total_images)
                bar = '█' * filled_length + '-' * (bar_length - filled_length)
                
                print(f"\r[{bar}] {idx}/{total_images} ({percentage}%) - Order {order_id}", end="", flush=True)
                
                # Log progress milestones (every 10 images)
                if idx % 10 == 0:
                    logger.info(f"Progress: {idx}/{total_images} images processed ({percentage}%)")
                
                # Process the image
                success = self.process_single_image(image_path, order_id)
                
                # Display result on new line
                if success:
                    print(f"\r  ✓ {order_id}: Generated successfully" + " " * 50)
                else:
                    # Get the error message for this order
                    error_msg = next((msg for oid, msg in self.failed_orders if oid == order_id), "Unknown error")
                    print(f"\r  ✗ {order_id}: {error_msg}" + " " * 50)
            
            print()  # New line after progress
            
            logger.info(f"Batch processing complete: {len(self.successful_orders)} successful, {len(self.failed_orders)} failed")
            
        except KeyboardInterrupt:
            # User interrupted - save progress before exiting
            print("\n\n⚠ Process interrupted by user")
            logger.warning("Process interrupted by user - saving progress...")
            # Re-raise to be caught by outer handler
            raise
            
        except Exception as e:
            # Handle fatal errors
            logger.critical("=" * 60)
            logger.critical("FATAL ERROR - Execution terminated")
            logger.critical("=" * 60)
            logger.critical(f"Fatal error during execution: {str(e)}", exc_info=True)
            print(f"\n✗ Fatal error: {str(e)}")
            return ProcessingReport(
                total=0,
                successful=0,
                failed=0,
                errors=[("FATAL", str(e))]
            )
        
        finally:
            # Always save dataset with whatever we've processed so far
            if self.dataset_builder._orders:  # Only save if we have some data
                logger.info("Phase 6: Generating dataset JSON file")
                print("Generating dataset.json...", end=" ", flush=True)
                dataset_path = self.config.output_dir / "dataset.json"
                self.dataset_builder.save(dataset_path)
                print("✓")
                logger.info(f"Dataset saved successfully to {dataset_path} with {len(self.dataset_builder._orders)} orders")
        
        # Display final summary report (Requirement 7.4, 8.5)
        print()
        successful_count = len(self.successful_orders)
        failed_count = len(self.failed_orders)
        
        logger.info("=" * 60)
        logger.info("Execution Summary")
        logger.info("=" * 60)
        logger.info(f"Total images: {total_images}")
        logger.info(f"Successful: {successful_count}")
        logger.info(f"Failed: {failed_count}")
        
        print("Summary:")
        print("=" * 50)
        print(f"Total: {total_images}")
        print(f"Successful: {successful_count}")
        print(f"Failed: {failed_count}")
        
        # Display failed orders if any (Requirement 8.5)
        if self.failed_orders:
            logger.warning(f"Processing completed with {failed_count} failures")
            print()
            print("Failed orders:")
            for order_id, error_msg in self.failed_orders:
                print(f"  - {order_id}: {error_msg}")
                logger.error(f"Failed order summary - {order_id}: {error_msg}")
        else:
            logger.info("All images processed successfully!")
        
        print()
        print(f"Output saved to: {self.config.output_dir}/")
        logger.info(f"Output directory: {self.config.output_dir}/")
        logger.info("=" * 60)
        
        # Return processing report
        return ProcessingReport(
            total=total_images,
            successful=successful_count,
            failed=failed_count,
            errors=self.failed_orders
        )



def main():
    """Main entry point for the command-line interface.
    
    This function:
    - Parses command-line arguments
    - Loads configuration from environment
    - Runs the receipt synthesizer
    - Handles top-level exceptions with user-friendly messages
    
    Requirements: 7.1
    """
    # Set up argument parser
    parser = argparse.ArgumentParser(
        prog="receipt_synthesizer",
        description="Receipt Image Synthesizer - Convert English receipts to Chinese synthetic receipts",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python src/receipt_synthesizer.py
  python src/receipt_synthesizer.py --source original_data --output synthetic_data
  
Environment Variables:
  GEMINI_API_KEY    Google Gemini API key (required)
  MODEL_NAME        Gemini model name (default: gemini-2.0-flash-exp)
  SOURCE_DIR        Source directory for original images (default: original_data)
  OUTPUT_DIR        Output directory for synthetic images (default: synthetic_data)
        """
    )
    
    parser.add_argument(
        "--source",
        type=str,
        help="Source directory containing original images (overrides SOURCE_DIR env var)"
    )
    
    parser.add_argument(
        "--output",
        type=str,
        help="Output directory for synthetic images and dataset (overrides OUTPUT_DIR env var)"
    )
    
    parser.add_argument(
        "--overwrite",
        action="store_true",
        help="Overwrite existing images (default: skip existing images for resume support)"
    )
    
    parser.add_argument(
        "--version",
        action="version",
        version="Receipt Image Synthesizer v1.0"
    )
    
    # Parse arguments
    args = parser.parse_args()
    
    try:
        # Load configuration from environment
        config = load_config()
        
        # Override with command-line arguments if provided
        if args.source:
            config.source_dir = Path(args.source)
        
        if args.output:
            config.output_dir = Path(args.output)
        
        if args.overwrite:
            config.overwrite = True
        
        # Initialize and run the synthesizer
        synthesizer = ReceiptSynthesizer(config)
        report = synthesizer.run()
        
        # Exit with appropriate code
        if report.failed > 0:
            sys.exit(1)  # Partial failure
        else:
            sys.exit(0)  # Success
            
    except ConfigurationError as e:
        # Configuration errors (missing API key, etc.)
        print(f"\n✗ Configuration Error: {str(e)}", file=sys.stderr)
        print("\nPlease ensure you have:", file=sys.stderr)
        print("  1. Created a .env file with GEMINI_API_KEY", file=sys.stderr)
        print("  2. Or set GEMINI_API_KEY in your environment", file=sys.stderr)
        print("\nSee .env.example for reference.", file=sys.stderr)
        sys.exit(2)
        
    except FileNotFoundError as e:
        # File/directory not found errors
        print(f"\n✗ File Error: {str(e)}", file=sys.stderr)
        print("\nPlease check that:", file=sys.stderr)
        print("  - The source directory exists and contains images", file=sys.stderr)
        print("  - You have read/write permissions", file=sys.stderr)
        sys.exit(3)
        
    except KeyboardInterrupt:
        # User interrupted the process - but data should already be saved by run()
        logger.info("Process interrupted by user - exiting")
        sys.exit(130)
        
    except Exception as e:
        # Unexpected errors
        print(f"\n✗ Unexpected Error: {str(e)}", file=sys.stderr)
        print("\nThis is an unexpected error. Please check:", file=sys.stderr)
        print("  - Your internet connection", file=sys.stderr)
        print("  - Your API key is valid", file=sys.stderr)
        print("  - The log files for more details", file=sys.stderr)
        logger.critical(f"Unexpected error in main: {str(e)}", exc_info=True)
        sys.exit(1)


def configure_logging():
    """Configure the logging system with appropriate format and handlers.
    
    This function sets up:
    - Console handler for INFO and above (user-facing messages)
    - File handler for DEBUG and above (detailed logs)
    - Appropriate formatting for each handler
    
    Requirements: 2.4, 3.5, 8.1, 8.4
    """
    # Create logs directory if it doesn't exist
    log_dir = Path("logs")
    log_dir.mkdir(exist_ok=True)
    
    # Create root logger
    root_logger = logging.getLogger()
    root_logger.setLevel(logging.DEBUG)
    
    # Remove any existing handlers
    root_logger.handlers.clear()
    
    # Console handler - INFO and above
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(logging.INFO)
    console_format = logging.Formatter(
        "[%(asctime)s] [%(levelname)s] %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S"
    )
    console_handler.setFormatter(console_format)
    
    # File handler - DEBUG and above
    log_file = log_dir / f"receipt_synthesizer_{Path(sys.argv[0]).stem}.log"
    file_handler = logging.FileHandler(log_file, mode='a', encoding='utf-8')
    file_handler.setLevel(logging.DEBUG)
    file_format = logging.Formatter(
        "[%(asctime)s] [%(levelname)s] [%(name)s:%(funcName)s:%(lineno)d] %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S"
    )
    file_handler.setFormatter(file_format)
    
    # Add handlers to root logger
    root_logger.addHandler(console_handler)
    root_logger.addHandler(file_handler)
    
    logger.info(f"Logging configured - log file: {log_file}")


if __name__ == "__main__":
    # Configure logging system
    configure_logging()
    
    main()
