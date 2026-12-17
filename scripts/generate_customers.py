"""Generate 1,000 synthetic retail customers into data/raw/customers.csv."""

import csv
import random
from pathlib import Path

OUTPUT_PATH = Path(__file__).resolve().parent.parent / "data" / "raw" / "customers.csv"

LOCATIONS = [
    "New York, NY",
    "Boston, MA",
    "Chicago, IL",
    "Minneapolis, MN",
    "Atlanta, GA",
    "Austin, TX",
    "Miami, FL",
    "Los Angeles, CA",
    "San Francisco, CA",
    "Seattle, WA",
    "Portland, OR",
    "Denver, CO",
]

CATEGORIES = [
    "Beverages",
    "Snacks",
    "Dairy & Chilled",
    "Bakery",
    "Pantry",
]

CATEGORY_WEIGHTS = [0.27, 0.24, 0.19, 0.16, 0.14]

SEGMENT_ARCHETYPES = [
    {"freq_range": (24, 48), "basket_range": (48.0, 95.0), "weight": 0.22},  # Loyalists
    {"freq_range": (12, 26), "basket_range": (38.0, 78.0), "weight": 0.34},  # Deal-seeking families
    {"freq_range": (6, 16), "basket_range": (32.0, 68.0), "weight": 0.26},   # Weekend stock-up
    {"freq_range": (1, 7), "basket_range": (18.0, 46.0), "weight": 0.18},    # Occasionals
]


def generate_customers(count: int = 1000, seed: int = 42) -> list[dict]:
    rng = random.Random(seed)
    weights = [item["weight"] for item in SEGMENT_ARCHETYPES]
    customers = []

    for idx in range(1, count + 1):
        archetype = rng.choices(SEGMENT_ARCHETYPES, weights=weights, k=1)[0]
        age = max(18, min(78, int(rng.gauss(41, 13))))
        location = rng.choice(LOCATIONS)
        frequency = rng.randint(*archetype["freq_range"])
        avg_basket = rng.uniform(*archetype["basket_range"])
        spending = round(frequency * avg_basket * rng.uniform(0.9, 1.1), 2)
        category = rng.choices(CATEGORIES, weights=CATEGORY_WEIGHTS, k=1)[0]

        customers.append(
            {
                "customer_id": f"CUST-{idx:04d}",
                "age": age,
                "location": location,
                "spending": f"{spending:.2f}",
                "purchase_frequency": frequency,
                "preferred_category": category,
            }
        )

    return customers


def main() -> None:
    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    rows = generate_customers(count=1000, seed=42)
    fieldnames = [
        "customer_id",
        "age",
        "location",
        "spending",
        "purchase_frequency",
        "preferred_category",
    ]
    with OUTPUT_PATH.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)

    print(f"Generated {len(rows)} customers at {OUTPUT_PATH}")


if __name__ == "__main__":
    main()
