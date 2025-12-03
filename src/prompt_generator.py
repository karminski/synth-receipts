"""
Prompt Generator component for the Receipt Image Synthesizer.

This module wraps the RecipePromptGenerator and provides structured
order data extraction from generated prompts.
"""

import re
import logging
from pathlib import Path
from typing import Optional, Tuple

from recipe_prompt_generator import RecipePromptGenerator
from models import OrderData, FoodItem


logger = logging.getLogger(__name__)


class PromptGenerator:
    """Wrapper around RecipePromptGenerator that extracts structured data.
    
    This class generates prompts for receipt image synthesis and parses
    the generated text to extract structured order information.
    """
    
    def __init__(self, recipe_file_path: Optional[Path] = None):
        """Initialize the prompt generator.
        
        Args:
            recipe_file_path: Optional path to recipe list file.
                            If None, uses default path.
        """
        self.recipe_generator = RecipePromptGenerator(
            str(recipe_file_path) if recipe_file_path else None
        )
        logger.info("PromptGenerator initialized")
    
    def generate(self, order_id: str) -> Tuple[str, OrderData]:
        """Generate a prompt and extract structured order data.
        
        Args:
            order_id: The order identifier (e.g., "0001")
            
        Returns:
            Tuple of (prompt_text, order_data)
            
        Raises:
            ValueError: If prompt parsing fails or required fields are missing
            Exception: If RecipePromptGenerator raises an exception
        """
        try:
            logger.debug(f"Generating prompt for order {order_id}")
            
            # Generate the prompt using RecipePromptGenerator
            prompt_text = self.recipe_generator.generate_prompt(order_id)
            
            # Parse the prompt to extract structured data
            order_data = self._parse_prompt(prompt_text, order_id)
            
            logger.info(f"Successfully generated prompt for order {order_id}")
            return prompt_text, order_data
            
        except Exception as e:
            # Log error before re-raising
            logger.error(f"Failed to generate prompt for order {order_id}: {str(e)}")
            raise Exception(f"Failed to generate prompt for order {order_id}: {str(e)}") from e
    
    def _parse_prompt(self, prompt_text: str, order_id: str) -> OrderData:
        """Parse prompt text to extract structured order data.
        
        Args:
            prompt_text: The generated prompt text
            order_id: The order identifier
            
        Returns:
            OrderData object with extracted information
            
        Raises:
            ValueError: If required fields cannot be extracted
        """
        logger.debug(f"Parsing prompt for order {order_id}")
        
        # Extract phone number (format: XXX****YYYY)
        phone_match = re.search(r'手机号:\s*(\d{3}\*{4}\d{4})', prompt_text)
        if not phone_match:
            logger.error(f"Could not extract phone number from prompt for order {order_id}")
            raise ValueError(f"Could not extract phone number from prompt")
        phone_number = phone_match.group(1)
        
        # Extract food list section (between "餐品:" and "总计:")
        food_section_match = re.search(r'餐品:\s*(.+?),\s*总计:', prompt_text, re.DOTALL)
        if not food_section_match:
            logger.error(f"Could not extract food list from prompt for order {order_id}")
            raise ValueError(f"Could not extract food list from prompt")
        food_section = food_section_match.group(1).strip()
        
        # Parse individual food items (format: "菜名  ￥价格")
        # The food items are separated by \n in the string
        food_items = []
        food_lines = food_section.split('\\n')
        
        for line in food_lines:
            line = line.strip()
            if not line:
                continue
                
            # Match pattern: "菜名  ￥价格"
            item_match = re.match(r'(.+?)\s+￥(\d+)', line)
            if item_match:
                name = item_match.group(1).strip()
                price = int(item_match.group(2))
                food_items.append(FoodItem(name=name, price=price))
        
        if not food_items:
            logger.error(f"Could not extract any food items from prompt for order {order_id}")
            raise ValueError(f"Could not extract any food items from prompt")
        
        # Extract total price (format: ￥XX)
        total_match = re.search(r'总计:\s*￥(\d+)', prompt_text)
        if not total_match:
            logger.error(f"Could not extract total price from prompt for order {order_id}")
            raise ValueError(f"Could not extract total price from prompt")
        total_price = int(total_match.group(1))
        
        logger.debug(f"Successfully parsed {len(food_items)} food items for order {order_id}")
        
        # Create and return OrderData
        return OrderData(
            order_id=order_id,
            phone_number=phone_number,
            food_items=food_items,
            total_price=total_price
        )
