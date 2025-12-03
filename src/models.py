"""
Data models and core types for the Receipt Image Synthesizer.

This module defines the dataclasses used throughout the application for
structured data representation.
"""

from dataclasses import dataclass, field
from pathlib import Path
from typing import List, Optional, Tuple


@dataclass
class FoodItem:
    """Represents a single food item in an order.
    
    Attributes:
        name: The name of the food item in Chinese
        price: The price of the item in yuan (integer)
    """
    name: str
    price: int


@dataclass
class OrderData:
    """Represents structured order information.
    
    Attributes:
        order_id: The order identifier (e.g., "0001")
        phone_number: The customer's phone number (masked format)
        food_items: List of food items in the order
        total_price: The total price of the order in yuan
    """
    order_id: str
    phone_number: str
    food_items: List[FoodItem]
    total_price: int


@dataclass
class Config:
    """Application configuration.
    
    Attributes:
        api_key: Google Gemini API key
        source_dir: Directory containing original images
        output_dir: Directory for synthetic images and dataset
        recipe_file: Optional path to recipe list file
        model_name: Gemini model name to use
        overwrite: Whether to overwrite existing images (default: False)
        timeout: Request timeout in seconds (default: 300)
    """
    api_key: str
    source_dir: Path
    output_dir: Path
    recipe_file: Optional[Path] = None
    model_name: str = "gemini-2.0-flash-exp"
    overwrite: bool = False
    timeout: int = 300


@dataclass
class ProcessingReport:
    """Summary report of the processing execution.
    
    Attributes:
        total: Total number of images to process
        successful: Number of successfully processed images
        failed: Number of failed images
        errors: List of (order_id, error_message) tuples for failed orders
    """
    total: int
    successful: int
    failed: int
    errors: List[Tuple[str, str]] = field(default_factory=list)
