"""
Unit tests for the DatasetBuilder component.
"""

import json
import tempfile
from pathlib import Path
import pytest

from dataset_builder import DatasetBuilder
from models import OrderData, FoodItem


def test_add_order():
    """Test adding orders to the dataset builder."""
    builder = DatasetBuilder()
    
    order1 = OrderData(
        order_id="0001",
        phone_number="183****1234",
        food_items=[
            FoodItem(name="青椒肉丝", price=22),
            FoodItem(name="米饭", price=2)
        ],
        total_price=24
    )
    
    builder.add_order(order1, "0001.png")
    
    dataset = builder.to_dict()
    assert len(dataset["orders"]) == 1
    assert dataset["orders"][0]["order_id"] == "0001"
    assert dataset["orders"][0]["image_filename"] == "0001.png"
    assert dataset["orders"][0]["phone_number"] == "183****1234"
    assert len(dataset["orders"][0]["food_items"]) == 2
    assert dataset["orders"][0]["total_price"] == 24


def test_to_dict_structure():
    """Test the structure of the generated dictionary."""
    builder = DatasetBuilder()
    
    order = OrderData(
        order_id="0001",
        phone_number="183****1234",
        food_items=[FoodItem(name="青椒肉丝", price=22)],
        total_price=22
    )
    
    builder.add_order(order, "0001.png")
    dataset = builder.to_dict()
    
    # Check metadata structure
    assert "metadata" in dataset
    assert "version" in dataset["metadata"]
    assert "created_at" in dataset["metadata"]
    assert "total_orders" in dataset["metadata"]
    assert "source" in dataset["metadata"]
    
    # Check metadata values
    assert dataset["metadata"]["version"] == "1.0"
    assert dataset["metadata"]["total_orders"] == 1
    assert dataset["metadata"]["source"] == "receipt-image-synthesizer"
    assert dataset["metadata"]["created_at"].endswith("Z")
    
    # Check orders structure
    assert "orders" in dataset
    assert isinstance(dataset["orders"], list)


def test_save_json_file():
    """Test saving the dataset to a JSON file."""
    builder = DatasetBuilder()
    
    order = OrderData(
        order_id="0001",
        phone_number="183****1234",
        food_items=[
            FoodItem(name="青椒肉丝", price=22),
            FoodItem(name="米饭", price=2)
        ],
        total_price=24
    )
    
    builder.add_order(order, "0001.png")
    
    # Save to temporary file
    with tempfile.TemporaryDirectory() as tmpdir:
        output_path = Path(tmpdir) / "dataset.json"
        builder.save(output_path)
        
        # Verify file exists
        assert output_path.exists()
        
        # Verify file content
        with open(output_path, 'r', encoding='utf-8') as f:
            loaded_data = json.load(f)
        
        assert loaded_data["metadata"]["total_orders"] == 1
        assert len(loaded_data["orders"]) == 1
        assert loaded_data["orders"][0]["order_id"] == "0001"


def test_multiple_orders():
    """Test adding multiple orders."""
    builder = DatasetBuilder()
    
    for i in range(1, 4):
        order = OrderData(
            order_id=f"{i:04d}",
            phone_number=f"183****{i:04d}",
            food_items=[FoodItem(name=f"菜品{i}", price=10 + i)],
            total_price=10 + i
        )
        builder.add_order(order, f"{i:04d}.png")
    
    dataset = builder.to_dict()
    assert dataset["metadata"]["total_orders"] == 3
    assert len(dataset["orders"]) == 3
    
    # Verify order sequence
    for i, order in enumerate(dataset["orders"], start=1):
        assert order["order_id"] == f"{i:04d}"
        assert order["image_filename"] == f"{i:04d}.png"


def test_json_formatting():
    """Test that JSON is saved with proper formatting."""
    builder = DatasetBuilder()
    
    order = OrderData(
        order_id="0001",
        phone_number="183****1234",
        food_items=[FoodItem(name="青椒肉丝", price=22)],
        total_price=22
    )
    
    builder.add_order(order, "0001.png")
    
    with tempfile.TemporaryDirectory() as tmpdir:
        output_path = Path(tmpdir) / "dataset.json"
        builder.save(output_path)
        
        # Read raw file content
        with open(output_path, 'r', encoding='utf-8') as f:
            content = f.read()
        
        # Verify 2-space indentation (check for common patterns)
        assert '  "metadata"' in content
        assert '  "orders"' in content
        
        # Verify Chinese characters are preserved (not escaped)
        assert "青椒肉丝" in content


def test_duplicate_order_id_raises_error():
    """Test that adding an order with a duplicate order_id raises ValueError."""
    builder = DatasetBuilder()
    
    order1 = OrderData(
        order_id="0001",
        phone_number="183****1234",
        food_items=[FoodItem(name="青椒肉丝", price=22)],
        total_price=22
    )
    
    order2 = OrderData(
        order_id="0001",  # Duplicate order_id
        phone_number="183****5678",
        food_items=[FoodItem(name="宫保鸡丁", price=25)],
        total_price=25
    )
    
    # First order should succeed
    builder.add_order(order1, "0001.png")
    
    # Second order with duplicate ID should raise ValueError
    with pytest.raises(ValueError, match="Duplicate order ID detected: 0001"):
        builder.add_order(order2, "0001_duplicate.png")
    
    # Verify only the first order was added
    dataset = builder.to_dict()
    assert len(dataset["orders"]) == 1
    assert dataset["orders"][0]["order_id"] == "0001"
    assert dataset["orders"][0]["phone_number"] == "183****1234"


def test_unique_order_ids_succeed():
    """Test that adding orders with unique order_ids succeeds."""
    builder = DatasetBuilder()
    
    for i in range(1, 6):
        order = OrderData(
            order_id=f"{i:04d}",
            phone_number=f"183****{i:04d}",
            food_items=[FoodItem(name=f"菜品{i}", price=10 + i)],
            total_price=10 + i
        )
        builder.add_order(order, f"{i:04d}.png")
    
    dataset = builder.to_dict()
    assert len(dataset["orders"]) == 5
    
    # Verify all order IDs are unique
    order_ids = [order["order_id"] for order in dataset["orders"]]
    assert len(order_ids) == len(set(order_ids))
