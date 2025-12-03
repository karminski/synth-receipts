"""
GeminiClient component for interacting with Google Gemini API.

This module handles image upload, prompt submission, and retry logic
for the Gemini API image editing functionality.
"""

import time
import logging
from pathlib import Path
from typing import Callable, Any

import google.generativeai as genai
from google.api_core import exceptions as google_exceptions


logger = logging.getLogger(__name__)


class GeminiClient:
    """Client for interacting with Google Gemini API for image editing.
    
    This component handles:
    - Initializing the Gemini API client with API key
    - Uploading images and prompts to the API
    - Implementing retry logic with exponential backoff
    - Handling various API errors (rate limits, network errors, etc.)
    """
    
    def __init__(self, api_key: str, model_name: str = "gemini-2.0-flash-exp", timeout: int = 300):
        """Initialize the Gemini API client.
        
        Args:
            api_key: Google Gemini API key
            model_name: Name of the Gemini model to use
            timeout: Request timeout in seconds (default: 300)
            
        Requirements: 3.1, 6.2
        """
        self.api_key = api_key
        self.model_name = model_name
        self.timeout = timeout
        
        # Configure the API
        genai.configure(api_key=api_key)
        
        # Initialize the model
        self.model = genai.GenerativeModel(model_name)
        
        logger.info(f"Initialized Gemini client with model: {model_name}")
        logger.info(f"Request timeout: {timeout} seconds")
        logger.info(f"API key: {api_key[:4]}..." if len(api_key) > 4 else "API key configured")
    
    def edit_image(self, image_path: Path, prompt: str) -> bytes:
        """Upload image and prompt to Gemini API and return edited image.
        
        This method uploads the original image along with the prompt text
        to the Gemini API, which generates a new image based on the prompt.
        The method includes automatic retry logic with exponential backoff.
        
        Args:
            image_path: Path to the original image file
            prompt: Text prompt describing the desired image edits
            
        Returns:
            Bytes of the edited image
            
        Raises:
            FileNotFoundError: If the image file does not exist
            Exception: If API call fails after all retries
            
        Requirements: 3.1, 3.2, 3.3, 3.4
        """
        # Verify image exists
        if not image_path.exists():
            raise FileNotFoundError(f"Image file not found: {image_path}")
        
        logger.info(f"Processing image: {image_path.name}")
        
        # Define the API call as a lambda for retry logic
        def api_call():
            return self._call_gemini_api(image_path, prompt)
        
        # Execute with retry logic
        try:
            result = self._retry_with_backoff(api_call, max_retries=3)
            logger.info(f"Successfully processed image: {image_path.name}")
            return result
        except Exception as e:
            logger.error(f"Failed to process image {image_path.name} after retries: {str(e)}")
            raise
    
    def _call_gemini_api(self, image_path: Path, prompt: str) -> bytes:
        """Make the actual API call to Gemini.
        
        Args:
            image_path: Path to the image file
            prompt: Text prompt for image editing
            
        Returns:
            Bytes of the edited image
            
        Raises:
            Various exceptions from the Gemini API
        """
        # Upload the image file
        uploaded_file = genai.upload_file(path=str(image_path))
        
        # Wait for file processing to complete
        while uploaded_file.state.name == "PROCESSING":
            time.sleep(0.5)
            uploaded_file = genai.get_file(uploaded_file.name)
        
        if uploaded_file.state.name == "FAILED":
            raise Exception(f"File upload failed for {image_path.name}")
        
        # Generate content with the image and prompt
        response = self.model.generate_content(
            [uploaded_file, prompt],
            generation_config=genai.GenerationConfig(
                temperature=0.7,
            ),
            request_options={'timeout': self.timeout}
        )
        
        # Check if response contains image data
        if not response.parts:
            raise Exception("API response does not contain any parts")
        
        # Extract image bytes from response
        # The response should contain the generated image
        for part in response.parts:
            if hasattr(part, 'inline_data') and part.inline_data:
                return part.inline_data.data
        
        # If no image data found, raise error
        raise Exception("API response does not contain image data")
    
    def _retry_with_backoff(
        self, 
        func: Callable[[], Any], 
        max_retries: int = 3
    ) -> Any:
        """Execute a function with exponential backoff retry logic.
        
        This method implements retry logic for handling transient failures
        such as network errors and rate limiting. It uses exponential backoff
        to progressively increase wait time between retries.
        
        Args:
            func: The function to execute
            max_retries: Maximum number of retry attempts (default: 3)
            
        Returns:
            The return value of the function
            
        Raises:
            Exception: If all retries are exhausted
            
        Requirements: 3.4, 8.2, 8.3
        """
        base_delay = 1.0  # Base delay in seconds
        
        for attempt in range(max_retries + 1):
            try:
                # Attempt to execute the function
                return func()
                
            except google_exceptions.ResourceExhausted as e:
                # Rate limit error
                if attempt < max_retries:
                    delay = self._calculate_backoff_delay(attempt, base_delay)
                    logger.warning(
                        f"Rate limit encountered (attempt {attempt + 1}/{max_retries + 1}). "
                        f"Retrying in {delay:.1f} seconds..."
                    )
                    time.sleep(delay)
                else:
                    logger.error(f"Rate limit error after {max_retries + 1} attempts")
                    raise Exception(f"API rate limit exceeded after {max_retries + 1} attempts") from e
                    
            except (
                google_exceptions.ServiceUnavailable,
                google_exceptions.DeadlineExceeded,
                google_exceptions.InternalServerError,
                ConnectionError,
                TimeoutError
            ) as e:
                # Network/service errors
                if attempt < max_retries:
                    delay = self._calculate_backoff_delay(attempt, base_delay)
                    logger.warning(
                        f"Network/service error (attempt {attempt + 1}/{max_retries + 1}): {type(e).__name__}. "
                        f"Retrying in {delay:.1f} seconds..."
                    )
                    time.sleep(delay)
                else:
                    logger.error(f"Network error after {max_retries + 1} attempts: {str(e)}")
                    raise Exception(f"Network error after {max_retries + 1} attempts: {str(e)}") from e
                    
            except google_exceptions.InvalidArgument as e:
                # Invalid request - don't retry
                logger.error(f"Invalid API request: {str(e)}")
                raise Exception(f"Invalid API request: {str(e)}") from e
                
            except Exception as e:
                # Other errors - retry if attempts remain
                if attempt < max_retries:
                    delay = self._calculate_backoff_delay(attempt, base_delay)
                    logger.warning(
                        f"Unexpected error (attempt {attempt + 1}/{max_retries + 1}): {str(e)}. "
                        f"Retrying in {delay:.1f} seconds..."
                    )
                    time.sleep(delay)
                else:
                    logger.error(f"Failed after {max_retries + 1} attempts: {str(e)}")
                    raise
        
        # Should never reach here, but just in case
        raise Exception(f"Failed after {max_retries + 1} attempts")
    
    def _calculate_backoff_delay(self, attempt: int, base_delay: float = 1.0) -> float:
        """Calculate exponential backoff delay.
        
        Formula: base_delay * (2 ^ attempt)
        Example: 1s, 2s, 4s for attempts 0, 1, 2
        
        Args:
            attempt: Current attempt number (0-indexed)
            base_delay: Base delay in seconds
            
        Returns:
            Delay in seconds
        """
        return base_delay * (2 ** attempt)
