# Implementation Plan

- [x] 1. Set up project structure and dependencies
  - Create requirements.txt with all dependencies (google-generativeai, python-dotenv, Pillow, pytest, hypothesis, pytest-mock)
  - Create .env.example file with placeholder API key and configuration
  - Create .gitignore to exclude .env and synthetic_data directory
  - _Requirements: 6.5_

- [x] 2. Implement data models and core types
  - Create OrderData and FoodItem dataclasses for structured order information
  - Create Config dataclass for application configuration
  - Create ProcessingReport dataclass for execution summary
  - _Requirements: 5.1, 5.3_

- [x] 3. Implement ImageLoader component
  - Write scan_images() method to find and sort PNG files in source directory
  - Write validate_count() method to verify exactly 100 images exist
  - Handle directory not found errors
  - _Requirements: 1.1, 1.2, 1.4_

- [ ]* 3.1 Write property test for ImageLoader
  - **Property 1: Image count consistency**
  - **Validates: Requirements 1.3**

- [ ]* 3.2 Write property test for image sorting
  - **Property: Filename sorting order**
  - **Validates: Requirements 1.2**

- [x] 4. Implement PromptGenerator component
  - Create wrapper class around RecipePromptGenerator
  - Write generate() method that returns both prompt text and OrderData
  - Parse prompt text to extract structured data (order_id, phone_number, food_items, total_price)
  - Handle RecipePromptGenerator exceptions
  - _Requirements: 2.1, 2.2, 2.4_

- [ ]* 4.1 Write property test for prompt completeness
  - **Property 3: Prompt completeness**
  - **Validates: Requirements 2.3**

- [ ]* 4.2 Write property test for order data consistency
  - **Property 5: Order data consistency**
  - **Validates: Requirements 5.1**

- [x] 5. Implement GeminiClient component
  - Initialize Gemini API client with API key
  - Write edit_image() method to upload image and prompt to Gemini API
  - Implement _retry_with_backoff() method with exponential backoff (max 3 retries)
  - Handle API errors (rate limits, network errors, invalid responses)
  - _Requirements: 3.1, 3.2, 3.3, 3.4, 3.5, 8.2, 8.3_

- [ ]* 5.1 Write unit tests for retry logic
  - Test retry count and backoff timing
  - Test successful retry after failures
  - Test exhausted retries scenario
  - _Requirements: 3.4, 8.3_

- [x] 6. Implement ImageSaver component
  - Write ensure_output_dir() method to create synthetic_data directory if needed
  - Write save() method to save image bytes to file with order ID naming format
  - Verify file write success
  - Handle file I/O errors
  - _Requirements: 4.1, 4.2, 4.3, 4.4, 4.5, 8.4_

- [ ]* 6.1 Write property test for file naming format
  - **Property 6: File naming format**
  - **Validates: Requirements 4.2**

- [x] 7. Implement DatasetBuilder component
  - Write add_order() method to accumulate order records
  - Write to_dict() method to convert to JSON-serializable dictionary with metadata
  - Write save() method to serialize to JSON with UTF-8 encoding and 2-space indentation
  - _Requirements: 5.2, 5.3, 5.4, 5.5_

- [ ]* 7.1 Write property test for JSON structure validity
  - **Property 7: JSON structure validity**
  - **Validates: Requirements 5.3**

- [ ]* 7.2 Write property test for dataset-image correspondence
  - **Property 4: Dataset-image correspondence**
  - **Validates: Requirements 4.2, 5.3**

- [x] 8. Implement configuration loading
  - Write load_config() function to read .env file using python-dotenv
  - Read GEMINI_API_KEY, MODEL_NAME, SOURCE_DIR, OUTPUT_DIR from environment
  - Validate required configuration (API key must exist)
  - Provide default values for optional configuration
  - _Requirements: 6.1, 6.2, 6.3, 6.4_

- [ ]* 8.1 Write unit tests for configuration loading
  - Test .env file loading
  - Test system environment fallback
  - Test missing API key error
  - Test default values
  - _Requirements: 6.1, 6.2, 6.3, 6.4_

- [x] 9. Implement main ReceiptSynthesizer orchestrator
  - Write __init__() to initialize all components (ImageLoader, PromptGenerator, GeminiClient, ImageSaver, DatasetBuilder)
  - Write process_single_image() method to handle one image through the full pipeline
  - Implement error handling and logging for each step
  - Track successful and failed orders
  - _Requirements: 8.1, 8.4_

- [ ]* 9.1 Write property test for error isolation
  - **Property 8: Error isolation**
  - **Validates: Requirements 8.1**

- [x] 10. Implement main run() method and progress display
  - Write run() method to execute full pipeline: scan → validate → process all → save dataset
  - Display startup message with program name and version
  - Display progress bar with current order ID and completion percentage
  - Display error messages with order ID and details
  - Generate and display final summary report (total, successful, failed, error list)
  - _Requirements: 7.1, 7.2, 7.3, 7.4, 8.5_

- [ ]* 10.1 Write unit tests for progress display
  - Test progress message format
  - Test error message format
  - Test summary report generation
  - _Requirements: 7.2, 7.3, 7.4_

- [x] 11. Implement command-line interface
  - Create main entry point with argparse for command-line arguments
  - Support --source, --output, --help flags
  - Call load_config() and ReceiptSynthesizer.run()
  - Handle top-level exceptions and display user-friendly error messages
  - _Requirements: 7.1_

- [ ]* 11.1 Write integration tests
  - Create small test dataset (5 images)
  - Mock Gemini API responses
  - Test full pipeline execution
  - Verify output files and dataset.json
  - _Requirements: All_

- [x] 12. Implement logging system
  - Configure Python logging module with appropriate format
  - Add INFO logs for progress milestones
  - Add WARNING logs for retries and recoverable errors
  - Add ERROR logs for failed orders
  - Add CRITICAL logs for fatal errors
  - _Requirements: 2.4, 3.5, 8.1, 8.4_

- [x] 13. Add order ID uniqueness validation
  - Write validation to ensure all generated order IDs are unique
  - Add check in DatasetBuilder before adding orders
  - _Requirements: 1.3_

- [ ]* 13.1 Write property test for order ID uniqueness
  - **Property 2: Order ID uniqueness**
  - **Validates: Requirements 1.3**

- [x] 14. Final checkpoint - Ensure all tests pass
  - Run all unit tests and property tests
  - Verify test coverage for core functionality
  - Fix any failing tests
  - Ask the user if questions arise

- [x] 15. Create documentation
  - Write README.md with installation instructions, usage examples, and configuration guide
  - Document command-line options
  - Add troubleshooting section for common errors
  - _Requirements: 6.5, 7.1_
