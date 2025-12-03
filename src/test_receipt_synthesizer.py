"""
Unit tests for the ReceiptSynthesizer orchestrator.

These tests verify that the orchestrator correctly initializes components
and handles the processing pipeline with proper error isolation.
"""

import sys
import pytest
from pathlib import Path
from unittest.mock import Mock, MagicMock, patch
import tempfile
import shutil

sys.path.insert(0, str(Path(__file__).parent))

from receipt_synthesizer import ReceiptSynthesizer
from models import Config, OrderData, FoodItem


@pytest.fixture
def temp_dirs():
    """Create temporary directories for testing."""
    source_dir = Path(tempfile.mkdtemp())
    output_dir = Path(tempfile.mkdtemp())
    
    yield source_dir, output_dir
    
    # Cleanup
    shutil.rmtree(source_dir, ignore_errors=True)
    shutil.rmtree(output_dir, ignore_errors=True)


@pytest.fixture
def test_config(temp_dirs):
    """Create a test configuration."""
    source_dir, output_dir = temp_dirs
    return Config(
        api_key="test_api_key_12345",
        source_dir=source_dir,
        output_dir=output_dir,
        model_name="gemini-2.0-flash-exp"
    )


def test_init_creates_all_components(test_config):
    """Test that __init__ initializes all required components."""
    synthesizer = ReceiptSynthesizer(test_config)
    
    # Verify all components are initialized
    assert synthesizer.image_loader is not None
    assert synthesizer.prompt_generator is not None
    assert synthesizer.gemini_client is not None
    assert synthesizer.image_saver is not None
    assert synthesizer.dataset_builder is not None
    
    # Verify tracking lists are initialized
    assert synthesizer.successful_orders == []
    assert synthesizer.failed_orders == []
    
    # Verify config is stored
    assert synthesizer.config == test_config


def test_process_single_image_success(test_config, temp_dirs):
    """Test successful processing of a single image through the full pipeline."""
    source_dir, output_dir = temp_dirs
    
    # Create a test image file
    test_image = source_dir / "test.png"
    test_image.write_bytes(b"fake image data")
    
    # Create synthesizer
    synthesizer = ReceiptSynthesizer(test_config)
    
    # Mock the components to avoid actual API calls
    mock_order_data = OrderData(
        order_id="0001",
        phone_number="183****1234",
        food_items=[FoodItem(name="测试菜", price=20)],
        total_price=20
    )
    
    synthesizer.prompt_generator.generate = Mock(
        return_value=("test prompt", mock_order_data)
    )
    synthesizer.gemini_client.edit_image = Mock(
        return_value=b"synthetic image data"
    )
    synthesizer.image_saver.ensure_output_dir()
    
    # Process the image
    result = synthesizer.process_single_image(test_image, "0001")
    
    # Verify success
    assert result is True
    assert "0001" in synthesizer.successful_orders
    assert len(synthesizer.failed_orders) == 0
    
    # Verify all components were called
    synthesizer.prompt_generator.generate.assert_called_once_with("0001")
    synthesizer.gemini_client.edit_image.assert_called_once()
    
    # Verify image was saved
    saved_image = output_dir / "0001.png"
    assert saved_image.exists()


def test_process_single_image_prompt_generation_failure(test_config, temp_dirs):
    """Test that prompt generation failure is handled gracefully."""
    source_dir, _ = temp_dirs
    
    # Create a test image file
    test_image = source_dir / "test.png"
    test_image.write_bytes(b"fake image data")
    
    # Create synthesizer
    synthesizer = ReceiptSynthesizer(test_config)
    
    # Mock prompt generator to raise an exception
    synthesizer.prompt_generator.generate = Mock(
        side_effect=Exception("Prompt generation failed")
    )
    
    # Process the image
    result = synthesizer.process_single_image(test_image, "0001")
    
    # Verify failure was handled
    assert result is False
    assert "0001" not in synthesizer.successful_orders
    assert len(synthesizer.failed_orders) == 1
    assert synthesizer.failed_orders[0][0] == "0001"
    assert "Prompt generation failed" in synthesizer.failed_orders[0][1]


def test_process_single_image_api_failure(test_config, temp_dirs):
    """Test that API call failure is handled gracefully."""
    source_dir, _ = temp_dirs
    
    # Create a test image file
    test_image = source_dir / "test.png"
    test_image.write_bytes(b"fake image data")
    
    # Create synthesizer
    synthesizer = ReceiptSynthesizer(test_config)
    
    # Mock components
    mock_order_data = OrderData(
        order_id="0001",
        phone_number="183****1234",
        food_items=[FoodItem(name="测试菜", price=20)],
        total_price=20
    )
    
    synthesizer.prompt_generator.generate = Mock(
        return_value=("test prompt", mock_order_data)
    )
    synthesizer.gemini_client.edit_image = Mock(
        side_effect=Exception("API call failed")
    )
    
    # Process the image
    result = synthesizer.process_single_image(test_image, "0001")
    
    # Verify failure was handled
    assert result is False
    assert "0001" not in synthesizer.successful_orders
    assert len(synthesizer.failed_orders) == 1
    assert synthesizer.failed_orders[0][0] == "0001"
    assert "API call failed" in synthesizer.failed_orders[0][1]


def test_process_single_image_save_failure(test_config, temp_dirs):
    """Test that image save failure is handled gracefully."""
    source_dir, _ = temp_dirs
    
    # Create a test image file
    test_image = source_dir / "test.png"
    test_image.write_bytes(b"fake image data")
    
    # Create synthesizer
    synthesizer = ReceiptSynthesizer(test_config)
    
    # Mock components
    mock_order_data = OrderData(
        order_id="0001",
        phone_number="183****1234",
        food_items=[FoodItem(name="测试菜", price=20)],
        total_price=20
    )
    
    synthesizer.prompt_generator.generate = Mock(
        return_value=("test prompt", mock_order_data)
    )
    synthesizer.gemini_client.edit_image = Mock(
        return_value=b"synthetic image data"
    )
    synthesizer.image_saver.save = Mock(
        side_effect=Exception("Save failed")
    )
    
    # Process the image
    result = synthesizer.process_single_image(test_image, "0001")
    
    # Verify failure was handled
    assert result is False
    assert "0001" not in synthesizer.successful_orders
    assert len(synthesizer.failed_orders) == 1
    assert synthesizer.failed_orders[0][0] == "0001"
    assert "Save failed" in synthesizer.failed_orders[0][1]


def test_error_isolation_multiple_images(test_config, temp_dirs):
    """Test that failure of one image doesn't prevent processing of others.
    
    This validates Property 8: Error isolation
    Requirements: 8.1
    """
    source_dir, output_dir = temp_dirs
    
    # Create test image files
    for i in range(1, 4):
        test_image = source_dir / f"test{i}.png"
        test_image.write_bytes(b"fake image data")
    
    # Create synthesizer
    synthesizer = ReceiptSynthesizer(test_config)
    
    # Mock components - make the second one fail
    def mock_generate(order_id):
        if order_id == "0002":
            raise Exception("Prompt generation failed for 0002")
        return (
            "test prompt",
            OrderData(
                order_id=order_id,
                phone_number="183****1234",
                food_items=[FoodItem(name="测试菜", price=20)],
                total_price=20
            )
        )
    
    synthesizer.prompt_generator.generate = Mock(side_effect=mock_generate)
    synthesizer.gemini_client.edit_image = Mock(return_value=b"synthetic image data")
    synthesizer.image_saver.ensure_output_dir()
    
    # Process all images
    image1 = source_dir / "test1.png"
    image2 = source_dir / "test2.png"
    image3 = source_dir / "test3.png"
    
    result1 = synthesizer.process_single_image(image1, "0001")
    result2 = synthesizer.process_single_image(image2, "0002")
    result3 = synthesizer.process_single_image(image3, "0003")
    
    # Verify error isolation - first and third succeed, second fails
    assert result1 is True
    assert result2 is False
    assert result3 is True
    
    assert len(synthesizer.successful_orders) == 2
    assert "0001" in synthesizer.successful_orders
    assert "0003" in synthesizer.successful_orders
    
    assert len(synthesizer.failed_orders) == 1
    assert synthesizer.failed_orders[0][0] == "0002"
    
    # Verify successful images were saved
    assert (output_dir / "0001.png").exists()
    assert (output_dir / "0003.png").exists()
    assert not (output_dir / "0002.png").exists()


def test_run_method_full_pipeline(test_config, temp_dirs, capsys):
    """Test the run() method executes the full pipeline with progress display.
    
    Requirements: 7.1, 7.2, 7.3, 7.4, 8.5
    """
    source_dir, output_dir = temp_dirs
    
    # Create exactly 100 test images
    for i in range(100, 200):
        test_image = source_dir / f"{i:06d}.png"
        test_image.write_bytes(b"fake image data")
    
    # Create synthesizer
    synthesizer = ReceiptSynthesizer(test_config)
    
    # Mock components to avoid actual API calls
    def mock_generate(order_id):
        # Make a few fail to test error handling
        if order_id in ["0023", "0067"]:
            raise Exception(f"Mock failure for {order_id}")
        return (
            f"test prompt for {order_id}",
            OrderData(
                order_id=order_id,
                phone_number="183****1234",
                food_items=[FoodItem(name="测试菜", price=20)],
                total_price=20
            )
        )
    
    synthesizer.prompt_generator.generate = Mock(side_effect=mock_generate)
    synthesizer.gemini_client.edit_image = Mock(return_value=b"synthetic image data")
    
    # Run the full pipeline
    report = synthesizer.run()
    
    # Verify the report
    assert report.total == 100
    assert report.successful == 98
    assert report.failed == 2
    assert len(report.errors) == 2
    
    # Verify error details
    error_order_ids = [error[0] for error in report.errors]
    assert "0023" in error_order_ids
    assert "0067" in error_order_ids
    
    # Verify dataset was saved
    dataset_path = output_dir / "dataset.json"
    assert dataset_path.exists()
    
    # Verify console output (Requirements 7.1, 7.2, 7.3, 7.4)
    captured = capsys.readouterr()
    assert "Receipt Image Synthesizer v1.0" in captured.out
    assert "Scanning images..." in captured.out
    assert "Found 100 images" in captured.out
    assert "Processing images:" in captured.out
    assert "Summary:" in captured.out
    assert "Total: 100" in captured.out
    assert "Successful: 98" in captured.out
    assert "Failed: 2" in captured.out
    assert "Failed orders:" in captured.out
    assert "0023:" in captured.out
    assert "0067:" in captured.out


def test_run_method_validation_failure(test_config, temp_dirs, capsys):
    """Test the run() method handles validation failure (not 100 images).
    
    Requirements: 1.4
    """
    source_dir, output_dir = temp_dirs
    
    # Create only 50 test images (should fail validation)
    for i in range(100, 150):
        test_image = source_dir / f"{i:06d}.png"
        test_image.write_bytes(b"fake image data")
    
    # Create synthesizer
    synthesizer = ReceiptSynthesizer(test_config)
    
    # Run the pipeline
    report = synthesizer.run()
    
    # Verify validation failure
    assert report.total == 50
    assert report.successful == 0
    assert report.failed == 50
    assert len(report.errors) == 1
    assert "Image count validation failed" in report.errors[0][1]
    
    # Verify console output shows error
    captured = capsys.readouterr()
    assert "Receipt Image Synthesizer v1.0" in captured.out
    assert "Found 50 images" in captured.out
    assert "Error:" in captured.out
    assert "expected 100" in captured.out


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
