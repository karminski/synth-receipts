"""
Recipe Prompt Generator

This module generates random recipe prompts for AI image generation.
It creates realistic food order prompts with random dishes, prices, and phone numbers.
"""

import random
from pathlib import Path
from typing import List, Tuple


class RecipePromptGenerator:
    """Generator for creating random recipe prompts."""

    # Line ranges for different categories (1-indexed as in the file)
    DISH_RANGE = (1, 1688)  # 菜品
    STAPLE_RANGE = (1689, 1968)  # 主食
    NON_ALCOHOLIC_RANGE = (2522, 2783)  # 无酒精饮料

    # Price ranges for each category
    DISH_PRICE_RANGE = (8, 50)
    STAPLE_PRICE_RANGE = (1, 15)
    NON_ALCOHOLIC_PRICE_RANGE = (2, 15)

    # Phone number prefixes
    PHONE_PREFIXES = [183, 159, 138, 172, 169]

    # Prompt template
    PROMPT_TEMPLATE = """帮我把小票内容修改为：订单：#{order_id}，手机号: {phone_number}， 餐品: {food_list}, 总计: {total_volume}
保持原有票据的字体大小，打印风格和透视，不要去除掉票据上打马赛克或者模糊的部分，只修改能看到的文本部分，使用中文"""

    def __init__(self, recipe_file_path: str = None):
        """
        Initialize the generator with recipe data.

        Args:
            recipe_file_path: Path to the recipe list file.
                            If None, uses default path relative to this file.
        """
        if recipe_file_path is None:
            # Default path: ../recipe_data/list.md relative to this file
            current_dir = Path(__file__).parent
            recipe_file_path = current_dir.parent / "recipe_data" / "list.md"

        self.recipe_file_path = Path(recipe_file_path)
        self._load_recipes()

    def _load_recipes(self) -> None:
        """Load and parse recipes from the file."""
        if not self.recipe_file_path.exists():
            raise FileNotFoundError(f"Recipe file not found: {self.recipe_file_path}")

        with open(self.recipe_file_path, "r", encoding="utf-8") as f:
            lines = f.readlines()

        # Parse all lines and store by line number (1-indexed)
        self.all_recipes = {}
        for i, line in enumerate(lines, start=1):
            # Clean the line and remove any leading/trailing whitespace
            cleaned = line.strip()
            if cleaned:
                self.all_recipes[i] = cleaned

        # Categorize recipes
        self.dishes = self._get_recipes_in_range(*self.DISH_RANGE)
        self.staples = self._get_recipes_in_range(*self.STAPLE_RANGE)
        self.non_alcoholic = self._get_recipes_in_range(*self.NON_ALCOHOLIC_RANGE)

    def _get_recipes_in_range(self, start: int, end: int) -> List[str]:
        """Get recipes within a specific line range."""
        recipes = []
        for line_num in range(start, end + 1):
            if line_num in self.all_recipes:
                recipes.append(self.all_recipes[line_num])
        return recipes

    def generate_phone_number(self) -> str:
        """
        Generate a random phone number.

        Format: XXX****YYYY
        - XXX: Random prefix from PHONE_PREFIXES
        - ****: Fixed mask
        - YYYY: Random 4 digits

        Returns:
            Formatted phone number string.
        """
        prefix = random.choice(self.PHONE_PREFIXES)
        suffix = random.randint(0, 9999)
        return f"{prefix}****{suffix:04d}"

    def generate_food_list(
        self, num_dishes: int = None, num_staples: int = None, num_drinks: int = None
    ) -> Tuple[str, int]:
        """
        Generate a random food list with prices.

        Args:
            num_dishes: Number of dishes to include (default: random 1-4)
            num_staples: Number of staples to include (default: random 1-2)
            num_drinks: Number of drinks to include (default: random 0-2)

        Returns:
            Tuple of (formatted food list string, total price)
        """
        if num_dishes is None:
            num_dishes = random.randint(1, 4)
        if num_staples is None:
            num_staples = random.randint(1, 2)
        if num_drinks is None:
            num_drinks = random.randint(0, 2)

        food_items = []
        total_price = 0

        # Select dishes
        if self.dishes and num_dishes > 0:
            selected_dishes = random.sample(
                self.dishes, min(num_dishes, len(self.dishes))
            )
            for dish in selected_dishes:
                price = random.randint(*self.DISH_PRICE_RANGE)
                food_items.append((dish, price))
                total_price += price

        # Select staples
        if self.staples and num_staples > 0:
            selected_staples = random.sample(
                self.staples, min(num_staples, len(self.staples))
            )
            for staple in selected_staples:
                price = random.randint(*self.STAPLE_PRICE_RANGE)
                food_items.append((staple, price))
                total_price += price

        # Select non-alcoholic drinks
        if self.non_alcoholic and num_drinks > 0:
            selected_drinks = random.sample(
                self.non_alcoholic, min(num_drinks, len(self.non_alcoholic))
            )
            for drink in selected_drinks:
                price = random.randint(*self.NON_ALCOHOLIC_PRICE_RANGE)
                food_items.append((drink, price))
                total_price += price

        # Format the food list
        food_list_str = self._format_food_list(food_items)

        return food_list_str, total_price

    def _format_food_list(self, food_items: List[Tuple[str, int]]) -> str:
        """
        Format food items into a receipt-style string.

        Args:
            food_items: List of (name, price) tuples.

        Returns:
            Formatted string like "青椒肉丝     ￥22\n宫保鸡丁   ￥25\n"
        """
        lines = []
        for name, price in food_items:
            # Align names and prices nicely
            lines.append(f"{name}  ￥{price}")

        return "\\n".join(lines)

    def generate_prompt(self, order_id: str) -> str:
        """
        Generate a complete prompt for AI image generation.

        Args:
            order_id: The order ID string (can contain letters and numbers).

        Returns:
            Complete prompt string ready for AI.
        """
        phone_number = self.generate_phone_number()
        food_list, total_price = self.generate_food_list()

        prompt = self.PROMPT_TEMPLATE.format(
            order_id=order_id,
            phone_number=phone_number,
            food_list=food_list,
            total_volume=f"￥{total_price}",
        )

        return prompt


def generate_recipe_prompt(order_id: str, recipe_file_path: str = None) -> str:
    """
    Convenience function to generate a recipe prompt.

    Args:
        order_id: The order ID string.
        recipe_file_path: Optional path to recipe file.

    Returns:
        Complete prompt string.
    """
    generator = RecipePromptGenerator(recipe_file_path)
    return generator.generate_prompt(order_id)


# For testing
if __name__ == "__main__":
    print("=" * 60)
    print("Recipe Prompt Generator Test")
    print("=" * 60)

    # Create generator
    generator = RecipePromptGenerator()

    # Test phone number generation
    print("\n--- Phone Number Generation Test ---")
    for i in range(3):
        phone = generator.generate_phone_number()
        print(f"  Phone {i+1}: {phone}")

    # Test food list generation
    print("\n--- Food List Generation Test ---")
    for i in range(2):
        food_list, total = generator.generate_food_list()
        print(f"\n  Food List {i+1}:")
        for item in food_list.split("\\n"):
            print(f"    {item}")
        print(f"  Total: ￥{total}")

    # Test full prompt generation
    print("\n--- Full Prompt Generation Test ---")
    test_orders = ["20241203001", "ABC123XYZ", "ORDER-2024-12-03-001"]

    for order_id in test_orders:
        print(f"\n  Order ID: {order_id}")
        print("-" * 50)
        prompt = generator.generate_prompt(order_id)
        print(prompt)
        print()

    # Test convenience function
    print("\n--- Convenience Function Test ---")
    prompt = generate_recipe_prompt("QUICK-TEST-001")
    print(prompt)

    print("\n" + "=" * 60)
    print("All tests completed!")
    print("=" * 60)
