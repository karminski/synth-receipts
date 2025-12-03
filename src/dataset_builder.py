"""
DatasetBuilder component for constructing and serializing the dataset JSON file.

This module provides functionality to accumulate order records and generate
a structured JSON dataset file with metadata.
"""

import json
import logging
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Any

from models import OrderData


logger = logging.getLogger(__name__)


class DatasetBuilder:
    """Builds and serializes the dataset JSON file.
    
    This class accumulates order records during processing and provides
    methods to serialize them into a structured JSON format with metadata.
    """
    
    def __init__(self):
        """Initialize the dataset builder with an empty order list."""
        self._orders: List[Dict[str, Any]] = []
        self._order_ids: set = set()  # Track unique order IDs
        logger.info("DatasetBuilder initialized")
    
    def add_order(self, order_data: OrderData, image_filename: str) -> None:
        """Add an order record to the dataset.
        
        Args:
            order_data: The structured order information
            image_filename: The filename of the corresponding synthetic image
            
        Raises:
            ValueError: If the order_id already exists in the dataset
        """
        # Validate order ID uniqueness
        if order_data.order_id in self._order_ids:
            error_msg = f"Duplicate order ID detected: {order_data.order_id}"
            logger.error(error_msg)
            raise ValueError(error_msg)
        
        order_dict = {
            "order_id": order_data.order_id,
            "image_filename": image_filename,
            "phone_number": order_data.phone_number,
            "food_items": [
                {
                    "name": item.name,
                    "price": item.price
                }
                for item in order_data.food_items
            ],
            "total_price": order_data.total_price
        }
        self._orders.append(order_dict)
        self._order_ids.add(order_data.order_id)  # Track the order ID
        logger.debug(f"Added order {order_data.order_id} to dataset (total: {len(self._orders)})")
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert the dataset to a JSON-serializable dictionary with metadata.
        
        Returns:
            A dictionary containing metadata and the orders array
        """
        return {
            "metadata": {
                "version": "1.0",
                "created_at": datetime.utcnow().isoformat() + "Z",
                "total_orders": len(self._orders),
                "source": "receipt-image-synthesizer"
            },
            "orders": self._orders
        }
    
    def load_existing(self, input_path: Path) -> int:
        """Load existing dataset from a JSON file.
        
        This method loads previously saved orders from a JSON file and adds them
        to the current dataset. This is useful for resume functionality where
        we want to preserve previously processed orders.
        
        Args:
            input_path: The path to the existing JSON file
            
        Returns:
            Number of orders loaded from the file
            
        Raises:
            FileNotFoundError: If the input file doesn't exist
            json.JSONDecodeError: If the file is not valid JSON
        """
        if not input_path.exists():
            logger.info(f"No existing dataset found at {input_path}")
            return 0
        
        logger.info(f"Loading existing dataset from {input_path}")
        
        try:
            with open(input_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            # Extract orders from the loaded data
            existing_orders = data.get('orders', [])
            
            # Add each order to the dataset
            for order in existing_orders:
                order_id = order['order_id']
                
                # Skip if we already have this order (avoid duplicates)
                if order_id in self._order_ids:
                    logger.debug(f"Skipping duplicate order {order_id} from existing dataset")
                    continue
                
                # Add the order directly to our internal list
                self._orders.append(order)
                self._order_ids.add(order_id)
            
            loaded_count = len(existing_orders)
            logger.info(f"Loaded {loaded_count} orders from existing dataset")
            return loaded_count
            
        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse JSON from {input_path}: {str(e)}")
            raise
        except Exception as e:
            logger.error(f"Failed to load dataset from {input_path}: {str(e)}")
            raise
    
    def save(self, output_path: Path) -> None:
        """Serialize the dataset to a JSON file.
        
        Args:
            output_path: The path where the JSON file should be saved
        """
        logger.info(f"Saving dataset with {len(self._orders)} orders to {output_path}")
        
        try:
            dataset_dict = self.to_dict()
            
            with open(output_path, 'w', encoding='utf-8') as f:
                json.dump(dataset_dict, f, ensure_ascii=False, indent=2)
            
            logger.info(f"Successfully saved dataset to {output_path}")
            
        except Exception as e:
            logger.error(f"Failed to save dataset to {output_path}: {str(e)}")
            raise
