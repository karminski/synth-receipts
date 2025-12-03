"""
Tests for resume functionality (skip existing images).
"""

import pytest
from pathlib import Path
from unittest.mock import Mock, patch, MagicMock
from receipt_synthesizer import ReceiptSynthesizer
from models import Config


def test_check_existing_images_empty_directory(tmp_path):
    """Test that _check_existing_images returns empty set when no images exist."""
    config = Config(
        api_key="test_key",
        source_dir=tmp_path / "source",
        output_dir=tmp_path / "output",
        overwrite=False
    )
    
    synthesizer = ReceiptSynthesizer(config)
    existing = synthesizer._check_existing_images()
    
    assert existing == set()


def test_check_existing_images_with_files(tmp_path):
    """Test that _check_existing_images correctly identifies existing images."""
    output_dir = tmp_path / "output"
    output_dir.mkdir()
    
    # Create some fake image files
    (output_dir / "0001.png").touch()
    (output_dir / "0002.png").touch()
    (output_dir / "0005.png").touch()
    (output_dir / "0010.png").touch()
    
    # Create some non-matching files that should be ignored
    (output_dir / "test.png").touch()
    (output_dir / "12345.png").touch()  # 5 digits, should be ignored
    (output_dir / "abc.png").touch()
    (output_dir / "dataset.json").touch()
    
    config = Config(
        api_key="test_key",
        source_dir=tmp_path / "source",
        output_dir=output_dir,
        overwrite=False
    )
    
    synthesizer = ReceiptSynthesizer(config)
    existing = synthesizer._check_existing_images()
    
    # Should only find the 4-digit order IDs
    assert existing == {"0001", "0002", "0005", "0010"}


def test_config_overwrite_default():
    """Test that overwrite defaults to False."""
    config = Config(
        api_key="test_key",
        source_dir=Path("source"),
        output_dir=Path("output")
    )
    
    assert config.overwrite is False


def test_config_overwrite_explicit():
    """Test that overwrite can be set explicitly."""
    config = Config(
        api_key="test_key",
        source_dir=Path("source"),
        output_dir=Path("output"),
        overwrite=True
    )
    
    assert config.overwrite is True


@patch('receipt_synthesizer.ImageLoader')
@patch('receipt_synthesizer.PromptGenerator')
@patch('receipt_synthesizer.GeminiClient')
@patch('receipt_synthesizer.ImageSaver')
@patch('receipt_synthesizer.DatasetBuilder')
def test_skip_existing_images_in_run(
    mock_dataset_builder,
    mock_image_saver,
    mock_gemini_client,
    mock_prompt_generator,
    mock_image_loader,
    tmp_path
):
    """Test that run() skips existing images when overwrite=False."""
    # Setup
    output_dir = tmp_path / "output"
    output_dir.mkdir()
    
    # Create existing images
    (output_dir / "0001.png").touch()
    (output_dir / "0002.png").touch()
    
    config = Config(
        api_key="test_key",
        source_dir=tmp_path / "source",
        output_dir=output_dir,
        overwrite=False
    )
    
    # Mock image loader to return 3 images
    mock_loader_instance = mock_image_loader.return_value
    mock_loader_instance.scan_images.return_value = [
        Path("img1.png"),
        Path("img2.png"),
        Path("img3.png")
    ]
    mock_loader_instance.validate_count.return_value = None
    
    # Mock image saver
    mock_saver_instance = mock_image_saver.return_value
    mock_saver_instance.ensure_output_dir.return_value = None
    mock_saver_instance.save.return_value = Path("0003.png")
    
    # Mock prompt generator
    mock_prompt_instance = mock_prompt_generator.return_value
    from models import OrderData, FoodItem
    mock_prompt_instance.generate.return_value = (
        "test prompt",
        OrderData(
            order_id="0003",
            phone_number="123****5678",
            food_items=[FoodItem(name="测试", price=10)],
            total_price=10
        )
    )
    
    # Mock Gemini client
    mock_gemini_instance = mock_gemini_client.return_value
    mock_gemini_instance.edit_image.return_value = b"fake_image_data"
    
    # Mock dataset builder
    mock_builder_instance = mock_dataset_builder.return_value
    mock_builder_instance.add_order.return_value = None
    mock_builder_instance.save.return_value = None
    
    # Run
    synthesizer = ReceiptSynthesizer(config)
    report = synthesizer.run()
    
    # Verify that only order 0003 was processed (0001 and 0002 were skipped)
    # The Gemini API should only be called once for order 0003
    assert mock_gemini_instance.edit_image.call_count == 1
    
    # All 3 orders should be marked as successful (2 skipped + 1 processed)
    assert report.successful == 3
    assert report.failed == 0


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
