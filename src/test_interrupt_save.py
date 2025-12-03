"""
Tests for interrupt handling and JSON saving on early exit.
"""

import pytest
import json
from pathlib import Path
from unittest.mock import Mock, patch, MagicMock
from receipt_synthesizer import ReceiptSynthesizer
from models import Config, OrderData, FoodItem


def test_save_json_on_keyboard_interrupt(tmp_path):
    """Test that JSON is saved when KeyboardInterrupt occurs during processing."""
    # Setup
    source_dir = tmp_path / "source"
    output_dir = tmp_path / "output"
    source_dir.mkdir()
    output_dir.mkdir()
    
    # Create test images
    for i in range(1, 6):
        img_path = source_dir / f"00010{i}.png"
        img_path.write_bytes(b"fake image data")
    
    config = Config(
        api_key="test_key",
        source_dir=source_dir,
        output_dir=output_dir,
        timeout=300
    )
    
    synthesizer = ReceiptSynthesizer(config)
    
    # Mock validate_count to skip the 100-image requirement
    with patch.object(synthesizer.image_loader, 'validate_count', return_value=None):
    
        # Mock the process_single_image to succeed for first 2, then raise KeyboardInterrupt
        call_count = 0
        def mock_process(image_path, order_id):
            nonlocal call_count
            call_count += 1
            
            if call_count <= 2:
                # Simulate successful processing
                order_data = OrderData(
                    order_id=order_id,
                    phone_number="138****1234",
                    food_items=[FoodItem(name="测试菜品", price=30)],
                    total_price=30
                )
                synthesizer.dataset_builder.add_order(order_data, f"{order_id}.png")
                synthesizer.successful_orders.append(order_id)
                return True
            else:
                # Simulate user interrupt
                raise KeyboardInterrupt()
        
        with patch.object(synthesizer, 'process_single_image', side_effect=mock_process):
            # Run should handle KeyboardInterrupt gracefully
            try:
                synthesizer.run()
            except KeyboardInterrupt:
                pass  # Expected
    
    # Verify JSON was saved with the 2 successful orders
    dataset_path = output_dir / "dataset.json"
    assert dataset_path.exists(), "dataset.json should be saved even on interrupt"
    
    with open(dataset_path, 'r', encoding='utf-8') as f:
        data = json.load(f)
    
    assert data["metadata"]["total_orders"] == 2
    assert len(data["orders"]) == 2
    assert data["orders"][0]["order_id"] == "0001"
    assert data["orders"][1]["order_id"] == "0002"


def test_no_json_if_no_data_processed(tmp_path):
    """Test that JSON is not created if no data was processed before interrupt."""
    source_dir = tmp_path / "source"
    output_dir = tmp_path / "output"
    source_dir.mkdir()
    output_dir.mkdir()
    
    # Create test images
    for i in range(1, 3):
        img_path = source_dir / f"00010{i}.png"
        img_path.write_bytes(b"fake image data")
    
    config = Config(
        api_key="test_key",
        source_dir=source_dir,
        output_dir=output_dir,
        timeout=300
    )
    
    synthesizer = ReceiptSynthesizer(config)
    
    # Mock to raise KeyboardInterrupt immediately
    with patch.object(synthesizer, 'process_single_image', side_effect=KeyboardInterrupt()):
        try:
            synthesizer.run()
        except KeyboardInterrupt:
            pass
    
    # Verify JSON was NOT created (no data to save)
    dataset_path = output_dir / "dataset.json"
    assert not dataset_path.exists(), "dataset.json should not be created if no data processed"


def test_save_json_on_partial_failure(tmp_path):
    """Test that JSON includes all successful orders even if some fail."""
    source_dir = tmp_path / "source"
    output_dir = tmp_path / "output"
    source_dir.mkdir()
    output_dir.mkdir()
    
    # Create test images
    for i in range(1, 6):
        img_path = source_dir / f"00010{i}.png"
        img_path.write_bytes(b"fake image data")
    
    config = Config(
        api_key="test_key",
        source_dir=source_dir,
        output_dir=output_dir,
        timeout=300
    )
    
    synthesizer = ReceiptSynthesizer(config)
    
    # Mock validate_count to skip the 100-image requirement
    with patch.object(synthesizer.image_loader, 'validate_count', return_value=None):
        # Mock to succeed on odd numbers, fail on even numbers
        def mock_process(image_path, order_id):
            order_num = int(order_id)
            
            if order_num % 2 == 1:  # Odd numbers succeed
                order_data = OrderData(
                    order_id=order_id,
                    phone_number="138****1234",
                    food_items=[FoodItem(name="测试菜品", price=30)],
                    total_price=30
                )
                synthesizer.dataset_builder.add_order(order_data, f"{order_id}.png")
                synthesizer.successful_orders.append(order_id)
                return True
            else:  # Even numbers fail
                synthesizer.failed_orders.append((order_id, "Test error"))
                return False
        
        with patch.object(synthesizer, 'process_single_image', side_effect=mock_process):
            report = synthesizer.run()
    
    # Verify JSON was saved with only successful orders
    dataset_path = output_dir / "dataset.json"
    assert dataset_path.exists()
    
    with open(dataset_path, 'r', encoding='utf-8') as f:
        data = json.load(f)
    
    # Should have 3 successful orders (0001, 0003, 0005)
    assert data["metadata"]["total_orders"] == 3
    assert len(data["orders"]) == 3
    assert data["orders"][0]["order_id"] == "0001"
    assert data["orders"][1]["order_id"] == "0003"
    assert data["orders"][2]["order_id"] == "0005"
    
    # Verify report
    assert report.successful == 3
    assert report.failed == 2
