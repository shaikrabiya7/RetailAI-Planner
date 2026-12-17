"""Generate regional_sales.csv with realistic regional and seasonal patterns."""

import csv
import random
from collections import defaultdict
from pathlib import Path

RAW_DIR = Path(__file__).resolve().parent.parent / "data" / "raw"
PRODUCTS_PATH = RAW_DIR / "products.csv"
OUTPUT_PATH = RAW_DIR / "regional_sales.csv"

REGION_CITIES = {
    "Northeast": ["New York, NY", "Boston, MA"],
    "Midwest": ["Chicago, IL", "Minneapolis, MN"],
    "South": ["Atlanta, GA", "Austin, TX", "Miami, FL"],
    "West Coast": ["Los Angeles, CA", "San Francisco, CA"],
    "Pacific NW": ["Seattle, WA", "Portland, OR"],
}

REGION_VOLUME_MULT = {
    "Northeast": 1.24,
    "West Coast": 1.18,
    "Midwest": 1.02,
    "South": 1.08,
    "Pacific NW": 0.90,
}

REGION_CATEGORY_AFFINITY = {
    "Northeast": {"Beverages": 1.20, "Bakery": 1.18, "Snacks": 1.05, "Dairy & Chilled": 1.00, "Pantry": 1.02},
    "Midwest": {"Pantry": 1.22, "Bakery": 1.15, "Dairy & Chilled": 1.08, "Snacks": 1.04, "Beverages": 0.94},
    "South": {"Beverages": 1.25, "Snacks": 1.18, "Dairy & Chilled": 1.02, "Pantry": 1.00, "Bakery": 0.95},
    "West Coast": {"Dairy & Chilled": 1.18, "Snacks": 1.15, "Beverages": 1.12, "Bakery": 1.05, "Pantry": 0.98},
    "Pacific NW": {"Beverages": 1.22, "Bakery": 1.16, "Dairy & Chilled": 1.10, "Pantry": 1.04, "Snacks": 0.96},
}

# Monthly seasonal curve (Jan..Dec 2026)
SEASONALITY_BY_CATEGORY = {
    "Beverages":       [0.82, 0.84, 0.94, 1.02, 1.12, 1.22, 1.28, 1.24, 1.06, 1.04, 1.18, 1.34],
    "Snacks":          [0.86, 0.92, 0.95, 0.98, 1.08, 1.14, 1.18, 1.15, 1.08, 1.14, 1.30, 1.42],
    "Dairy & Chilled": [0.94, 0.95, 0.98, 1.00, 1.04, 1.06, 1.05, 1.04, 1.02, 1.04, 1.15, 1.22],
    "Bakery":          [0.88, 0.90, 0.96, 1.02, 1.00, 0.96, 0.94, 0.95, 1.04, 1.14, 1.36, 1.48],
    "Pantry":          [1.06, 1.02, 0.98, 0.94, 0.92, 0.90, 0.90, 0.92, 1.02, 1.12, 1.28, 1.35],
}


def load_products(path: Path) -> list[dict]:
    with path.open("r", encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def generate_regional_sales(seed: int = 42) -> list[dict]:
    rng = random.Random(seed)
    products = load_products(PRODUCTS_PATH)
    rows = []

    city_pairs = [
        (region, city)
        for region, cities in REGION_CITIES.items()
        for city in cities
    ]

    # Assign 30 products per city (strided across all 100 products so every SKU has multi-region coverage)
    for city_idx, (region, city) in enumerate(city_pairs):
        start = (city_idx * 9) % len(products)
        city_products = [
            products[(start + offset) % len(products)]
            for offset in range(30)
        ]

        region_mult = REGION_VOLUME_MULT[region]
        category_affinity = REGION_CATEGORY_AFFINITY[region]

        for month in range(1, 13):
            month_date = f"2026-{month:02d}-01"
            for product in city_products:
                category = product["category"]
                price = float(product["price"])
                seasonal_mult = SEASONALITY_BY_CATEGORY[category][month - 1]
                affinity_mult = category_affinity[category]

                # Add subtle summer lift in South & warm-weather boost
                if region == "South" and month in (6, 7, 8) and category == "Beverages":
                    seasonal_mult *= 1.12

                base_units = rng.randint(45, 110)
                sales_quantity = max(
                    12,
                    int(round(base_units * region_mult * affinity_mult * seasonal_mult * rng.uniform(0.92, 1.08))),
                )
                # Occasional regional promotional price blend
                effective_price = price * rng.uniform(0.93, 1.0)
                revenue = round(sales_quantity * effective_price, 2)

                rows.append(
                    {
                        "region": region,
                        "city": city,
                        "product_id": product["product_id"],
                        "date": month_date,
                        "sales_quantity": sales_quantity,
                        "revenue": f"{revenue:.2f}",
                    }
                )

    rows.sort(key=lambda r: (r["date"], r["region"], r["city"], r["product_id"]))
    return rows


def main() -> None:
    rows = generate_regional_sales(seed=42)
    fieldnames = [
        "region",
        "city",
        "product_id",
        "date",
        "sales_quantity",
        "revenue",
    ]
    with OUTPUT_PATH.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)

    print(f"Generated {len(rows)} regional sales records at {OUTPUT_PATH}")


if __name__ == "__main__":
    main()
