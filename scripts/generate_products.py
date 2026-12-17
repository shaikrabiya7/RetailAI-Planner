"""Generate 100 synthetic retail products into data/raw/products.csv."""

import csv
import random
from pathlib import Path

OUTPUT_PATH = Path(__file__).resolve().parent.parent / "data" / "raw" / "products.csv"

CATEGORY_CATALOG = {
    "Beverages": {
        "price_range": (2.49, 16.99),
        "margin_range": (0.30, 0.44),
        "items": [
            "Sparkling Citrus 12pk",
            "Cold Brew Coffee 6pk",
            "Artisan Dark Roast Beans",
            "Unsweetened Almond Milk 64oz",
            "Ginger Root Kombucha 16oz",
            "Valencian Orange Juice 52oz",
            "Matcha Green Tea Latte 4pk",
            "Electrolyte Berry Hydration 6pk",
            "Mountain Spring Water 24pk",
            "Vanilla Oat Creamer 32oz",
            "Hibiscus Iced Tea 12pk",
            "Espresso Double Shot 4pk",
            "Coconut Water Pure 1L",
            "Tart Cherry Nectar 32oz",
            "Organic Lemonade 64oz",
            "Decaf Medium Roast Pods 12ct",
            "Blood Orange Soda 8pk",
            "Peach White Tea 6pk",
            "Protein Cold Shake Chocolate 4pk",
            "Tonic Water Botanical 6pk",
        ],
    },
    "Snacks": {
        "price_range": (2.79, 11.99),
        "margin_range": (0.34, 0.48),
        "items": [
            "Kettle Sea Salt Chips 8oz",
            "Blue Corn Tortilla Chips 12oz",
            "Roasted Salted Almonds 10oz",
            "White Cheddar Popcorn 6oz",
            "Dark Chocolate Pretzel Bites",
            "Spicy Jalapeno Kettle Chips",
            "Honey Mustard Pretzel Twists",
            "Everything Bagel Pita Chips",
            "Trail Mix Cranberry Cashew",
            "Garlic Hummus Dip 10oz",
            "Sweet Potato Crinkle Chips",
            "Aged Cheddar Cheese Crisps",
            "Roasted Chickpea Crunch BBQ",
            "Salted Caramel Rice Cakes",
            "Chili Lime Plantain Chips",
            "Classic Guacamole Tub 8oz",
            "Peanut Butter Filled Pretzels",
            "Wasabi Soy Rice Crackers",
            "Mixed Berry Fruit Strips 10ct",
            "Smokehouse Beef Jerky 3oz",
        ],
    },
    "Dairy & Chilled": {
        "price_range": (2.99, 13.49),
        "margin_range": (0.26, 0.38),
        "items": [
            "Organic Whole Milk 1G",
            "Greek Yogurt Vanilla 32oz",
            "Pasture Raised Eggs 12ct",
            "Cultured Sea Salt Butter 8oz",
            "Aged Sharp Cheddar Block 8oz",
            "Fresh Mozzarella Ball 8oz",
            "2% Reduced Fat Milk Half-Gallon",
            "Probiotic Kefir Strawberry 32oz",
            "Whipped Cream Cheese Tub 8oz",
            "Crumbled Feta Cheese 6oz",
            "Shredded Mexican Blend 8oz",
            "Organic Half & Half 32oz",
            "Plain Skyr Icelandic Yogurt 24oz",
            "Sour Cream All Natural 16oz",
            "Sliced Provolone Deli Pack",
            "Cottage Cheese Small Curd 16oz",
            "Parmesan Reggiano Wedge 5oz",
            "Plant-Based Oat Yogurt 24oz",
            "Heavy Whipping Cream 16oz",
            "Gouda Aged Cheese Slices 7oz",
        ],
    },
    "Bakery": {
        "price_range": (2.99, 14.99),
        "margin_range": (0.36, 0.52),
        "items": [
            "Artisan Sourdough Loaf",
            "Multigrain Seeded Boule",
            "Butter Croissants 4ct",
            "Cinnamon Raisin Bagels 6ct",
            "Brioche Hamburger Buns 6ct",
            "French Baguette Crispy",
            "Blueberry Muffins Bakery 4ct",
            "Everything Sourdough Bagels 6ct",
            "Rosemary Olive Oil Focaccia",
            "Chocolate Chip Cookies 12ct",
            "Whole Wheat Sandwich Loaf",
            "Cinnamon Swirl Coffee Cake",
            "Rustic Ciabatta Rolls 6ct",
            "Lemon Poppyseed Loaf Cake",
            "Pita Pocket Bread 6ct",
            "Gluten-Free Multiseed Bread",
            "Apple Turnover Pastries 4ct",
            "Garlic Naan Flatbread 4ct",
            "Oatmeal Walnut Cookies 10ct",
            "English Muffins Original 6ct",
        ],
    },
    "Pantry": {
        "price_range": (1.99, 21.99),
        "margin_range": (0.29, 0.42),
        "items": [
            "Organic Marinara Sauce 24oz",
            "Bronze-Cut Spaghetti 16oz",
            "Extra Virgin Olive Oil 500ml",
            "Fire-Roasted Salsa Medium 16oz",
            "Jasmine White Rice 2lb",
            "Rolled Old-Fashioned Oats 32oz",
            "Creamy Peanut Butter Natural 16oz",
            "Wildflower Raw Honey 12oz",
            "San Marzano Crushed Tomatoes 28oz",
            "Organic Black Beans 15oz",
            "Low-Sodium Chicken Broth 32oz",
            "Quinoa Tri-Color Grain 16oz",
            "Maple Syrup Grade A 12oz",
            "Almond Flour Blanched 16oz",
            "Balsamic Vinegar Modena 250ml",
            "Chunk Light Tuna in Water 4pk",
            "Coconut Milk Unsweetened 13.5oz",
            "Spicy Chili Crisp Jar 7oz",
            "Penne Rigate Whole Wheat 16oz",
            "Granola Honey Almond Cluster 12oz",
        ],
    },
}


def generate_products(seed: int = 42) -> list[dict]:
    rng = random.Random(seed)
    products = []
    idx = 1

    for category, spec in CATEGORY_CATALOG.items():
        for name in spec["items"]:
            raw_price = rng.uniform(*spec["price_range"])
            # Snap to clean retail endings (.49 or .99)
            price = round(int(raw_price) + rng.choice([0.49, 0.99]), 2)
            target_margin = rng.uniform(*spec["margin_range"])
            cost_price = round(price * (1.0 - target_margin), 2)
            profit_margin = round(((price - cost_price) / price) * 100.0, 2)

            products.append(
                {
                    "product_id": f"PROD-{idx:03d}",
                    "name": name,
                    "category": category,
                    "price": f"{price:.2f}",
                    "cost_price": f"{cost_price:.2f}",
                    "profit_margin": f"{profit_margin:.2f}",
                }
            )
            idx += 1

    return products


def main() -> None:
    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    rows = generate_products(seed=42)
    fieldnames = [
        "product_id",
        "name",
        "category",
        "price",
        "cost_price",
        "profit_margin",
    ]
    with OUTPUT_PATH.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)

    print(f"Generated {len(rows)} products at {OUTPUT_PATH}")


if __name__ == "__main__":
    main()
