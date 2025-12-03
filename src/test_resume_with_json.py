"""
Tests for resume functionality with JSON dataset loading.
"""

import pytest
import json
from pathlib import Path
from unittest.mock import Mock, patch
from receipt_synthesizer import ReceiptSynthesizer
from dataset_builder import DatasetBuilder
from models import Config, OrderData, FoodItem


def test_load_existing_dataset(tmp_path):
    """Test that DatasetBuilder can load existing dataset from JSON."""
    # Create a test JSON file
    json_path = tmp_path / "dataset.json"
    test_data = {
        "metadata": {
            "version": "1.0",
            "created_at": "2024-12-03T10:00:00Z",
            "total_orders": 2,
            "source": "receipt-image-synthesizer"
        },
        "orders": [
            {
                "order_id": "0001",
                "image_filename": "0001.png",
                "phone_number": "138****1234",
                "food_items": [{"name": "宫保鸡丁", "price": 28}],
                "total_price": 28
            },
            {
                "order_id": "0002",
                "image_filename": "0002.png",
                "phone_number": "139****5678",
                "food_items": [{"name": "麻婆豆腐", "price": 18}],
                "total_price": 18
            }
        ]
    }
    
    with open(json_path, 'w', encoding='utf-8') as f:
        json.dump(test_data, f, ensure_ascii=False, indent=2)
    
    # Load the dataset
    builder = DatasetBuilder()
    loaded_count = builder.load_existing(json_path)
    
    assert loaded_count == 2
    assert len(builder._orders) == 2
    assert builder._orders[0]["order_id"] == "0001"
    assert builder._orders[1]["order_id"] == "0002"
    assert "0001" in builder._order_ids
    assert "0002" in builder._order_ids


def test_load_existing_dataset_no_file(tmp_path):
    """Test that load_existing returns 0 when file doesn't exist."""
    json_path = tmp_path / "nonexistent.json"
    
    builder = DatasetBuilder()
    loaded_count = builder.load_existing(json_path)
    
    assert loaded_count == 0
    assert len(builder._orders) == 0


def test_load_existing_dataset_skip_duplicates(tmp_path):
    """Test that load_existing skips duplicate order IDs."""
    json_path = tmp_path / "dataset.json"
    test_data = {
        "metadata": {"version": "1.0", "created_at": "2024-12-03T10:00:00Z", "total_orders": 2, "source": "test"},
        "orders": [
            {"order_id": "0001", "image_filename": "0001.png", "phone_number": "138****1234", 
             "food_items": [{"name": "菜品1", "price": 20}], "total_price": 20},
            {"order_id": "0002", "image_filename": "0002.png", "phone_number": "139****5678",
             "food_items": [{"name": "菜品2", "price": 30}], "total_price": 30}
        ]
    }
    
    with open(json_path, 'w', encoding='utf-8') as f:
        json.dump(test_data, f, ensure_ascii=False, indent=2)
    
    # Create builder and add order 0001 manually
    builder = DatasetBuilder()
    order1 = OrderData(
        order_id="0001",
        phone_number="138****9999",
        food_items=[FoodItem(name="不同的菜", price=50)],
        total_price=50
    )
    builder.add_order(order1, "0001.png")
    
    # Load existing - should skip 0001, add 0002
    loaded_count = builder.load_existing(json_path)
    
    assert loaded_count == 2  # Loaded 2 from file
    assert len(builder._orders) == 2  # But only 2 total (1 original + 1 new)
    assert builder._orders[0]["order_id"] == "0001"
    assert builder._orders[0]["total_price"] == 50  # Original data preserved
    assert builder._orders[1]["order_id"] == "0002"
    assert builder._orders[1]["total_price"] == 30  # New data added


def test_resume_loads_existing_json(tmp_path):
    """Test that resume mode loads existing dataset.json."""
    source_dir = tmp_path / "source"
    output_dir = tmp_path / "output"
    source_dir.mkdir()
    output_dir.mkdir()
    
    # Create test images
    for i in range(1, 6):
        img_path = source_dir / f"00010{i}.png"
        img_path.write_bytes(b"fake image data")
    
    # Create existing images (simulate previous run)
    for i in range(1, 3):
        img_path = output_dir / f"000{i}.png"
        img_path.write_bytes(b"fake synthetic image")
    
    # Create existing dataset.json
    json_path = output_dir / "dataset.json"
    existing_data = {
        "metadata": {"version": "1.0", "created_at": "2024-12-03T10:00:00Z", "total_orders": 2, "source": "test"},
        "orders": [
            {"order_id": "0001", "image_filename": "0001.png", "phone_number": "138****1234",
             "food_items": [{"name": "菜品1", "price": 20}], "total_price": 20},
            {"order_id": "0002", "image_filename": "0002.png", "phone_number": "139****5678",
             "food_items": [{"name": "菜品2", "price": 30}], "total_price": 30}
        ]
    }
    
    with open(json_path, 'w', encoding='utf-8') as f:
        json.dump(existing_data, f, ensure_ascii=False, indent=2)
    
    config = Config(
        api_key="test_key",
        source_dir=source_dir,
        output_dir=output_dir,
        timeout=300,
        overwrite=False  # Resume mode
    )
    
    synthesizer = ReceiptSynthesizer(config)
    
    # Mock validate_count and process_single_image
    with patch.object(synthesizer.image_loader, 'validate_count', return_value=None):
        def mock_process(image_path, order_id):
            # Only process orders 3, 4, 5
            if order_id in ["0003", "0004", "0005"]:
                order_data = OrderData(
                    order_id=order_id,
                    phone_number="138****9999",
                    food_items=[FoodItem(name=f"菜品{order_id}", price=25)],
                    total_price=25
                )
                synthesizer.dataset_builder.add_order(order_data, f"{order_id}.png")
                synthesizer.successful_orders.append(order_id)
                return True
            return False
        
        with patch.object(synthesizer, 'process_single_image', side_effect=mock_process):
            report = synthesizer.run()
    
    # Verify the final dataset.json contains all 5 orders
    with open(json_path, 'r', encoding='utf-8') as f:
        final_data = json.load(f)
    
    assert final_data["metadata"]["total_orders"] == 5
    assert len(final_data["orders"]) == 5
    
    # Check that old orders are preserved
    order_ids = [order["order_id"] for order in final_data["orders"]]
    assert "0001" in order_ids
    assert "0002" in order_ids
    assert "0003" in order_ids
    assert "0004" in order_ids
    assert "0005" in order_ids
    
    # Verify old data is intact
    order_0001 = next(o for o in final_data["orders"] if o["order_id"] == "0001")
    assert order_0001["total_price"] == 20
    assert order_0001["food_items"][0]["name"] == "菜品1"


def test_resume_without_json_creates_new(tmp_path):
    """Test that resume mode without JSON creates new dataset."""
    source_dir = tmp_path / "source"
    output_dir = tmp_path / "output"
    source_dir.mkdir()
    output_dir.mkdir()
    
    # Create test images
    for i in range(1, 4):
        img_path = source_dir / f"00010{i}.png"
        img_path.write_bytes(b"fake image data")
    
    # Create existing images but NO dataset.json
    for i in range(1, 2):
        img_path = output_dir / f"000{i}.png"
        img_path.write_bytes(b"fake synthetic image")
    
    config = Config(
        api_key="test_key",
        source_dir=source_dir,
        output_dir=output_dir,
        timeout=300,
        overwrite=False
    )
    
    synthesizer = ReceiptSynthesizer(config)
    
    # Mock validate_count and process_single_image
    with patch.object(synthesizer.image_loader, 'validate_count', return_value=None):
        def mock_process(image_path, order_id):
            if order_id in ["0002", "0003"]:
                order_data = OrderData(
                    order_id=order_id,
                    phone_number="138****9999",
                    food_items=[FoodItem(name=f"菜品{order_id}", price=25)],
                    total_price=25
                )
                synthesizer.dataset_builder.add_order(order_data, f"{order_id}.png")
                synthesizer.successful_orders.append(order_id)
                return True
            return False
        
        with patch.object(synthesizer, 'process_single_image', side_effect=mock_process):
            report = synthesizer.run()
    
    # Verify dataset.json only contains new orders (0002, 0003)
    json_path = output_dir / "dataset.json"
    with open(json_path, 'r', encoding='utf-8') as f:
        data = json.load(f)
    
    assert data["metadata"]["total_orders"] == 2
    assert len(data["orders"]) == 2
    order_ids = [order["order_id"] for order in data["orders"]]
    assert "0002" in order_ids
    assert "0003" in order_ids


def test_overwrite_mode_ignores_existing_json(tmp_path):
    """Test that overwrite mode doesn't load existing JSON."""
    source_dir = tmp_path / "source"
    output_dir = tmp_path / "output"
    source_dir.mkdir()
    output_dir.mkdir()
    
    # Create test images
    for i in range(1, 3):
        img_path = source_dir / f"00010{i}.png"
        img_path.write_bytes(b"fake image data")
    
    # Create existing dataset.json
    json_path = output_dir / "dataset.json"
    existing_data = {
        "metadata": {"version": "1.0", "created_at": "2024-12-03T10:00:00Z", "total_orders": 1, "source": "test"},
        "orders": [
            {"order_id": "0001", "image_filename": "0001.png", "phone_number": "138****1234",
             "food_items": [{"name": "旧菜品", "price": 99}], "total_price": 99}
        ]
    }
    
    with open(json_path, 'w', encoding='utf-8') as f:
        json.dump(existing_data, f, ensure_ascii=False, indent=2)
    
    config = Config(
        api_key="test_key",
        source_dir=source_dir,
        output_dir=output_dir,
        timeout=300,
        overwrite=True  # Overwrite mode
    )
    
    synthesizer = ReceiptSynthesizer(config)
    
    # Mock validate_count and process_single_image
    with patch.object(synthesizer.image_loader, 'validate_count', return_value=None):
        def mock_process(image_path, order_id):
            order_data = OrderData(
                order_id=order_id,
                phone_number="138****9999",
                food_items=[FoodItem(name=f"新菜品{order_id}", price=50)],
                total_price=50
            )
            synthesizer.dataset_builder.add_order(order_data, f"{order_id}.png")
            synthesizer.successful_orders.append(order_id)
            return True
        
        with patch.object(synthesizer, 'process_single_image', side_effect=mock_process):
            report = synthesizer.run()
    
    # Verify dataset.json is completely new (no old data)
    with open(json_path, 'r', encoding='utf-8') as f:
        data = json.load(f)
    
    assert data["metadata"]["total_orders"] == 2
    assert len(data["orders"]) == 2
    
    # Verify old data is NOT present
    order_0001 = next(o for o in data["orders"] if o["order_id"] == "0001")
    assert order_0001["total_price"] == 50  # New data, not 99
    assert order_0001["food_items"][0]["name"] == "新菜品0001"  # New data
