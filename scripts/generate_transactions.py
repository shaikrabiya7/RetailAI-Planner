"""Generate 10,000 synthetic transactions linked to customers.csv and products.csv."""

import csv
import random
from datetime import date, timedelta
from pathlib import Path

RAW_DIR = Path(__file__).resolve().parent.parent / "data" / "raw"
CUSTOMERS_PATH = RAW_DIR / "customers.csv"
PRODUCTS_PATH = RAW_DIR / "products.csv"
OUTPUT_PATH = RAW_DIR / "transactions.csv"


def load_customers(path: Path) -> list[dict]:
    with path.open("r", encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def load_products(path: Path) -> tuple[list[dict], dict[str, list[dict]]]:
    with path.open("r", encoding="utf-8", newline="") as handle:
        products = list(csv.DictReader(handle))

    by_category: dict[str, list[dict]] = {}
    for product in products:
        by_category.setdefault(product["category"], []).append(product)
    return products, by_category


def generate_transactions(count: int = 10000, seed: int = 42) -> list[dict]:
    rng = random.Random(seed)
    customers = load_customers(CUSTOMERS_PATH)
    products, products_by_category = load_products(PRODUCTS_PATH)

    customer_weights = [max(1, int(c["purchase_frequency"])) for c in customers]
    start_date = date(2026, 1, 1)
    total_days = (date(2026, 12, 14) - start_date).days

    qty_choices = [1, 2, 3, 4, 5, 6]
    qty_weights = [0.45, 0.28, 0.14, 0.07, 0.04, 0.02]
    promo_factors = [1.0, 1.0, 1.0, 0.90, 0.85, 0.80]

    raw_events = []
    for _ in range(count):
        customer = rng.choices(customers, weights=customer_weights, k=1)[0]
        preferred = products_by_category.get(customer["preferred_category"], products)
        product = (
            rng.choice(preferred)
            if rng.random() < 0.65
            else rng.choice(products)
        )

        # Slight seasonal uplift toward Q4 (later days weighted slightly higher)
        day_offset = int((rng.random() ** 0.88) * total_days)
        txn_date = start_date + timedelta(days=day_offset)

        quantity = rng.choices(qty_choices, weights=qty_weights, k=1)[0]
        discount_factor = rng.choice(promo_factors)
        purchase_amount = round(float(product["price"]) * quantity * discount_factor, 2)

        raw_events.append(
            {
                "customer_id": customer["customer_id"],
                "product_id": product["product_id"],
                "date": txn_date.isoformat(),
                "quantity": quantity,
                "purchase_amount": f"{purchase_amount:.2f}",
            }
        )

    raw_events.sort(key=lambda item: item["date"])

    transactions = []
    for idx, event in enumerate(raw_events, start=1):
        transactions.append(
            {
                "transaction_id": f"TXN-{idx:05d}",
                **event,
            }
        )
    return transactions


def main() -> None:
    rows = generate_transactions(count=10000, seed=42)
    fieldnames = [
        "transaction_id",
        "customer_id",
        "product_id",
        "date",
        "quantity",
        "purchase_amount",
    ]
    with OUTPUT_PATH.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)

    print(f"Generated {len(rows)} transactions at {OUTPUT_PATH}")


if __name__ == "__main__":
    main()
