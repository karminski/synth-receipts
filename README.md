# Receipt Image Synthesizer

A Python-based tool that uses Google Gemini API to convert English receipt images into Chinese receipt images with structured dataset output. This tool is designed for generating synthetic training data for AI models that process Chinese receipts.

## Overview

The Receipt Image Synthesizer processes a batch of 100 English receipt images and generates:
- 100 synthetic Chinese receipt images with randomized order information
- A structured JSON dataset containing order details (order ID, phone number, food items, prices)
- Comprehensive processing logs and error reports

The system uses the Google Gemini API's image editing capabilities to transform receipt images while maintaining the original layout and structure.

## Features

- **Batch Processing**: Processes 100 images sequentially with progress tracking
- **Resume Support**: Automatically skips already generated images, allowing you to resume from interruptions
- **Auto-Save on Interrupt**: Automatically saves processed data to JSON when interrupted (Ctrl+C, network failure, etc.)
- **Structured Data Generation**: Creates JSON dataset with order details and image references
- **Error Handling**: Graceful error handling with retry logic and detailed error reporting
- **Progress Display**: Real-time progress bar and status updates
- **Configurable**: Environment-based configuration for API keys, directories, and timeouts
- **Logging**: Comprehensive logging system with both console and file output

## Requirements

- Python 3.8 or higher
- Google Gemini API key
- Internet connection for API calls

## Installation

### 1. Clone or Download the Project

```bash
git clone <repository-url>
cd receipt-image-synthesizer
```

### 2. Install Dependencies

Install all required Python packages using pip:

```bash
pip install -r requirements.txt
```

The following packages will be installed:
- `google-generativeai>=0.3.0` - Google Gemini API SDK
- `python-dotenv>=1.0.0` - Environment variable management
- `Pillow>=10.0.0` - Image processing
- `pytest>=7.4.0` - Testing framework
- `hypothesis>=6.90.0` - Property-based testing
- `pytest-mock>=3.12.0` - Mock support for testing

### 3. Set Up Configuration

Create a `.env` file in the project root directory:

```bash
cp .env.example .env
```

Edit the `.env` file and add your Google Gemini API key:

```bash
GEMINI_API_KEY=your_actual_api_key_here
MODEL_NAME=gemini-2.0-flash-exp
SOURCE_DIR=original_data
OUTPUT_DIR=synthetic_data
REQUEST_TIMEOUT=300
```

**Important**: Never commit your `.env` file to version control. It's already included in `.gitignore`.

### 4. Prepare Source Images

Place exactly 100 PNG images in the `original_data/` directory. The images should be named sequentially (e.g., `000100.png` to `000199.png`).

## Configuration

### Environment Variables

The system can be configured using environment variables in the `.env` file or system environment:

| Variable | Required | Default | Description |
|----------|----------|---------|-------------|
| `GEMINI_API_KEY` | **Yes** | None | Your Google Gemini API key |
| `MODEL_NAME` | No | `gemini-2.0-flash-exp` | Gemini model to use for image editing |
| `SOURCE_DIR` | No | `original_data` | Directory containing original images |
| `OUTPUT_DIR` | No | `synthetic_data` | Directory for synthetic images and dataset |
| `REQUEST_TIMEOUT` | No | `300` | API request timeout in seconds |

### Getting a Gemini API Key

1. Visit [Google AI Studio](https://makersuite.google.com/app/apikey)
2. Sign in with your Google account
3. Click "Create API Key"
4. Copy the key and add it to your `.env` file

## Usage

### Basic Usage

Run the synthesizer with default settings:

```bash
python src/receipt_synthesizer.py
```

### Custom Directories

Override the source and output directories:

```bash
python src/receipt_synthesizer.py --source my_images --output my_output
```

### Resume from Interruption

By default, the system supports resume functionality. If the process is interrupted, simply run the command again and it will skip already generated images:

```bash
python src/receipt_synthesizer.py
# Process interrupted at order 0045
# Run again - will skip orders 0001-0045 and continue from 0046
python src/receipt_synthesizer.py
```

### Overwrite Existing Images

To regenerate all images (overwrite existing ones):

```bash
python src/receipt_synthesizer.py --overwrite
```

### Command-Line Options

```bash
python src/receipt_synthesizer.py --help
```

Available options:
- `--source DIR` - Source directory containing original images (overrides `SOURCE_DIR`)
- `--output DIR` - Output directory for synthetic images (overrides `OUTPUT_DIR`)
- `--overwrite` - Overwrite existing images (default: skip existing images for resume support)
- `--version` - Display version information
- `--help` - Show help message

### Example Output

**First Run:**
```
Receipt Image Synthesizer v1.0
==================================================

Scanning images... Found 100 images ✓
Initializing Gemini API... ✓

Processing images:
[████████████████████████████████████████] 100/100 (100%) - Order 0100
  ✓ 0001: Generated successfully
  ✓ 0002: Generated successfully
  ...
  ✗ 0023: API error - retrying...
  ✓ 0023: Generated successfully (retry 1)
  ...

Generating dataset.json... ✓

Summary:
==================================================
Total: 100
Successful: 98
Failed: 2

Failed orders:
  - 0067: Network timeout after 3 retries
  - 0089: Invalid image format

Output saved to: synthetic_data/
```

**Resume After Interruption:**
```
Receipt Image Synthesizer v1.0
==================================================

Scanning images... Found 100 images ✓
Initializing Gemini API... ✓
Resume mode: Found 45 existing images, will skip them
Loaded 45 orders from existing dataset.json

Processing images:
[████████████████████████████████████████] 100/100 (100%) - Order 0100
  ⊙ 0001: Skipped (already exists)
  ⊙ 0002: Skipped (already exists)
  ...
  ⊙ 0045: Skipped (already exists)
  ✓ 0046: Generated successfully
  ✓ 0047: Generated successfully
  ...

Generating dataset.json... ✓

Summary:
==================================================
Total: 100
Successful: 100
Failed: 0

Output saved to: synthetic_data/
```

**Note**: The system automatically loads existing `dataset.json` in resume mode, preserving all previously processed order data. The final dataset will contain all orders from both the interrupted run and the resumed run.

## Output Structure

After successful execution, the `synthetic_data/` directory will contain:

```
synthetic_data/
├── 0001.png          # Synthetic receipt image
├── 0002.png
├── ...
├── 0100.png
└── dataset.json      # Structured dataset
```

### Dataset JSON Format

The `dataset.json` file contains metadata and an array of order objects:

```json
{
  "metadata": {
    "version": "1.0",
    "created_at": "2024-12-03T10:30:00Z",
    "total_orders": 100,
    "source": "receipt-image-synthesizer"
  },
  "orders": [
    {
      "order_id": "0001",
      "image_filename": "0001.png",
      "phone_number": "183****1234",
      "food_items": [
        {
          "name": "青椒肉丝",
          "price": 22
        },
        {
          "name": "米饭",
          "price": 2
        }
      ],
      "total_price": 24
    }
  ]
}
```

## Troubleshooting

### Common Errors and Solutions

#### 1. Configuration Error: Missing API Key

**Error Message:**
```
✗ Configuration Error: GEMINI_API_KEY not found in environment
```

**Solution:**
- Ensure you have created a `.env` file in the project root
- Verify that `GEMINI_API_KEY` is set in the `.env` file
- Check that the API key is valid (no extra spaces or quotes)
- Alternatively, set the environment variable in your system:
  ```bash
  export GEMINI_API_KEY=your_api_key_here  # Linux/Mac
  set GEMINI_API_KEY=your_api_key_here     # Windows CMD
  ```

#### 2. File Error: Source Directory Not Found

**Error Message:**
```
✗ File Error: Source directory 'original_data' does not exist
```

**Solution:**
- Create the `original_data/` directory: `mkdir original_data`
- Place your 100 PNG images in the directory
- Verify the directory path in your `.env` file or command-line arguments

#### 3. Image Count Validation Failed

**Error Message:**
```
✗ Error: Expected 100 images but found 95
```

**Solution:**
- Ensure exactly 100 PNG images are in the source directory
- Check that all images have the `.png` extension (case-sensitive on some systems)
- Remove any non-image files from the directory

#### 4. API Rate Limit Exceeded

**Error Message:**
```
✗ 0042: API error - Rate limit exceeded
```

**Solution:**
- The system automatically retries with exponential backoff
- If errors persist, wait a few minutes before rerunning
- Consider adding delays between API calls (contact support for high-volume needs)
- Check your API quota in [Google AI Studio](https://makersuite.google.com/)

#### 5. Network Timeout Errors

**Error Message:**
```
✗ 0067: Network timeout after 3 retries
```

**Solution:**
- Check your internet connection
- Verify that you can access `https://generativelanguage.googleapis.com`
- If behind a proxy, configure proxy settings in your environment
- Try running the failed orders again (the system continues with other orders)
- If the model is slow, increase the timeout in `.env`:
  ```bash
  REQUEST_TIMEOUT=300  # Default is 300 seconds (5 minutes)
  ```
- For slower models or large images, you may need to increase this value further

#### 6. Invalid Image Format

**Error Message:**
```
✗ 0089: Invalid image format
```

**Solution:**
- Ensure all images are valid PNG files
- Try opening the problematic image in an image viewer to verify it's not corrupted
- Re-export or convert the image to PNG format
- Check file permissions (read access required)

#### 7. Permission Denied When Saving

**Error Message:**
```
✗ 0015: Image save failed: Permission denied
```

**Solution:**
- Check write permissions for the output directory
- Ensure the output directory is not read-only
- On Windows, check if files are locked by another program
- Try running with appropriate permissions or change the output directory

#### 8. Import Errors

**Error Message:**
```
ModuleNotFoundError: No module named 'google.generativeai'
```

**Solution:**
- Reinstall dependencies: `pip install -r requirements.txt`
- Verify you're using the correct Python environment
- Check Python version: `python --version` (requires 3.8+)
- Try using a virtual environment:
  ```bash
  python -m venv venv
  source venv/bin/activate  # Linux/Mac
  venv\Scripts\activate     # Windows
  pip install -r requirements.txt
  ```

#### 9. Process Interrupted

**Situation:**
The process was interrupted (Ctrl+C, network failure, power outage, etc.) and you want to continue from where it stopped.

**Solution:**
- Simply run the same command again - the system will automatically skip already generated images
- The system checks the output directory for existing images and resumes from the next order
- **Important**: When the process is interrupted, the system automatically saves all successfully processed orders to `dataset.json` before exiting
- This means you won't lose any data even if the process is interrupted mid-way
- **JSON Persistence**: When resuming, the system automatically loads the existing `dataset.json` and preserves all previous order data
- Example:
  ```bash
  # First run - interrupted at order 0045
  python src/receipt_synthesizer.py
  # dataset.json is automatically saved with orders 0001-0044
  
  # Second run - automatically resumes from order 0046
  python src/receipt_synthesizer.py
  # Loads existing dataset.json (orders 0001-0044)
  # Processes orders 0046-0100
  # Final dataset.json contains all orders 0001-0100
  ```
- If you want to regenerate all images instead, use the `--overwrite` flag:
  ```bash
  python src/receipt_synthesizer.py --overwrite
  ```

#### 10. Slow API Response / Timeout Configuration

**Situation:**
The Gemini model is slow and requests are timing out before completion.

**Solution:**
- The default timeout is 300 seconds (5 minutes), which should be sufficient for most cases
- If you're using a slower model or processing large images, increase the timeout in `.env`:
  ```bash
  REQUEST_TIMEOUT=600  # 10 minutes
  ```
- You can set any value in seconds based on your needs
- The system will log the configured timeout on startup:
  ```
  [INFO] Request timeout: 300 seconds
  ```
- Note: Longer timeouts mean the system will wait longer before giving up on a slow request

### Debugging Tips

#### Enable Detailed Logging

Logs are automatically saved to the `logs/` directory with detailed information:

```bash
# View the latest log file
cat logs/receipt_synthesizer_receipt_synthesizer.log  # Linux/Mac
type logs\receipt_synthesizer_receipt_synthesizer.log  # Windows
```

#### Check API Key Validity

Test your API key with a simple script:

```python
import google.generativeai as genai
import os
from dotenv import load_dotenv

load_dotenv()
api_key = os.getenv('GEMINI_API_KEY')

try:
    genai.configure(api_key=api_key)
    model = genai.GenerativeModel('gemini-2.0-flash-exp')
    print("✓ API key is valid")
except Exception as e:
    print(f"✗ API key error: {e}")
```

#### Verify Image Files

Check that your images are valid:

```python
from PIL import Image
from pathlib import Path

source_dir = Path('original_data')
for img_path in source_dir.glob('*.png'):
    try:
        img = Image.open(img_path)
        img.verify()
        print(f"✓ {img_path.name} is valid")
    except Exception as e:
        print(f"✗ {img_path.name}: {e}")
```

#### Test with Fewer Images

For testing purposes, you can modify the validation to accept fewer images by editing `src/image_loader.py` temporarily, or create a test directory with fewer images.

### Getting Help

If you encounter issues not covered here:

1. Check the log files in the `logs/` directory for detailed error information
2. Verify all requirements are installed: `pip list`
3. Ensure your Python version is 3.8 or higher: `python --version`
4. Review the [Google Gemini API documentation](https://ai.google.dev/docs)
5. Check for any system-specific issues (firewall, antivirus, etc.)

## Performance Considerations

- **Processing Time**: Each image takes approximately 2-5 seconds to process via the API
- **Total Time**: Expect 3-8 minutes for 100 images (depending on network speed and API response time)
- **API Rate Limits**: The system includes automatic retry logic with exponential backoff
- **Memory Usage**: Images are processed one at a time to minimize memory consumption

## Development

### Running Tests

Run the test suite:

```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=src

# Run specific test file
pytest src/test_receipt_synthesizer.py

# Run with verbose output
pytest -v
```

### Project Structure

```
receipt-image-synthesizer/
├── .env                          # Configuration (not in git)
├── .env.example                  # Configuration template
├── .gitignore                    # Git ignore rules
├── README.md                     # This file
├── requirements.txt              # Python dependencies
├── src/
│   ├── config_loader.py          # Configuration loading
│   ├── dataset_builder.py        # Dataset JSON generation
│   ├── gemini_client.py          # Gemini API client
│   ├── image_loader.py           # Image scanning and loading
│   ├── image_saver.py            # Image file saving
│   ├── models.py                 # Data models
│   ├── prompt_generator.py       # Prompt generation wrapper
│   ├── receipt_synthesizer.py   # Main orchestrator
│   ├── recipe_prompt_generator.py # Recipe prompt generator
│   ├── test_*.py                 # Test files
│   └── __pycache__/              # Python cache
├── original_data/                # Source images (100 PNG files)
├── synthetic_data/               # Generated output (created automatically)
│   ├── 0001.png - 0100.png      # Synthetic images
│   └── dataset.json              # Structured dataset
├── recipe_data/                  # Recipe data files
│   ├── list.md                   # Food item list
│   └── notes.md                  # Notes
└── logs/                         # Log files (created automatically)
```

## License

[Add your license information here]

## Contributing

[Add contribution guidelines here]

## Acknowledgments

- Google Gemini API for image editing capabilities
- Python community for excellent libraries and tools
