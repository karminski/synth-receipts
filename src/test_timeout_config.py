"""
Tests for timeout configuration.
"""

import pytest
import os
from pathlib import Path
from unittest.mock import patch, MagicMock
from config_loader import load_config
from gemini_client import GeminiClient
from models import Config


def test_config_default_timeout():
    """Test that Config has default timeout of 300 seconds."""
    config = Config(
        api_key="test_key",
        source_dir=Path("source"),
        output_dir=Path("output")
    )
    
    assert config.timeout == 300


def test_config_custom_timeout():
    """Test that Config accepts custom timeout value."""
    config = Config(
        api_key="test_key",
        source_dir=Path("source"),
        output_dir=Path("output"),
        timeout=600
    )
    
    assert config.timeout == 600


@patch.dict(os.environ, {
    'GEMINI_API_KEY': 'test_key',
    'REQUEST_TIMEOUT': '600'
})
def test_load_config_reads_timeout_from_env():
    """Test that load_config reads REQUEST_TIMEOUT from environment."""
    config = load_config()
    
    assert config.timeout == 600


@patch.dict(os.environ, {
    'GEMINI_API_KEY': 'test_key'
}, clear=True)
def test_load_config_uses_default_timeout():
    """Test that load_config uses default timeout when not specified."""
    config = load_config()
    
    assert config.timeout == 300


@patch.dict(os.environ, {
    'GEMINI_API_KEY': 'test_key',
    'REQUEST_TIMEOUT': 'invalid'
})
def test_load_config_handles_invalid_timeout():
    """Test that load_config handles invalid timeout value gracefully."""
    config = load_config()
    
    # Should fall back to default
    assert config.timeout == 300


@patch('gemini_client.genai')
def test_gemini_client_accepts_timeout(mock_genai):
    """Test that GeminiClient accepts and stores timeout parameter."""
    mock_genai.configure = MagicMock()
    mock_genai.GenerativeModel = MagicMock()
    
    client = GeminiClient(api_key="test_key", model_name="test-model", timeout=600)
    
    assert client.timeout == 600


@patch('gemini_client.genai')
def test_gemini_client_default_timeout(mock_genai):
    """Test that GeminiClient uses default timeout of 300 seconds."""
    mock_genai.configure = MagicMock()
    mock_genai.GenerativeModel = MagicMock()
    
    client = GeminiClient(api_key="test_key", model_name="test-model")
    
    assert client.timeout == 300


@patch('gemini_client.genai')
def test_gemini_client_passes_timeout_to_api(mock_genai):
    """Test that GeminiClient passes timeout to API call."""
    # Setup mocks
    mock_genai.configure = MagicMock()
    mock_model = MagicMock()
    mock_genai.GenerativeModel.return_value = mock_model
    
    # Mock file upload
    mock_file = MagicMock()
    mock_file.state.name = "ACTIVE"
    mock_genai.upload_file.return_value = mock_file
    mock_genai.get_file.return_value = mock_file
    
    # Mock response
    mock_part = MagicMock()
    mock_part.inline_data.data = b"fake_image_data"
    mock_response = MagicMock()
    mock_response.parts = [mock_part]
    mock_model.generate_content.return_value = mock_response
    
    # Create client with custom timeout
    client = GeminiClient(api_key="test_key", timeout=600)
    
    # Call edit_image
    from pathlib import Path
    test_image = Path("test.png")
    
    # Create a temporary test file
    test_image.write_bytes(b"fake image")
    
    try:
        result = client.edit_image(test_image, "test prompt")
        
        # Verify generate_content was called with timeout in request_options
        call_args = mock_model.generate_content.call_args
        assert 'request_options' in call_args.kwargs
        assert call_args.kwargs['request_options']['timeout'] == 600
        
    finally:
        # Cleanup
        if test_image.exists():
            test_image.unlink()


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
