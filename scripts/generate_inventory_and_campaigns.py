"""Generate inventory.csv and campaigns.csv consistent with products.csv and transactions.csv."""

import csv
import random
from collections import defaultdict
from datetime import date, timedelta
from pathlib import Path

RAW_DIR = Path(__file__).resolve().parent.parent / "data" / "raw"
PRODUCTS_PATH = RAW_DIR / "products.csv"
TRANSACTIONS_PATH = RAW_DIR / "transactions.csv"
INVENTORY_OUTPUT = RAW_DIR / "inventory.csv"
CAMPAIGNS_OUTPUT = RAW_DIR / "campaigns.csv"

WAREHOUSES = [
    "Northeast DC",
    "Midwest DC",
    "South DC",
    "West Coast DC",
    "Pacific NW DC",
]

DISCOUNT_OPTIONS = [10, 15, 20, 25]


def load_csv(path: Path) -> list[dict]:
    with path.open("r", encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def build_inventory(
    products: list[dict],
    txn_units_by_product: dict[str, int],
    rng: random.Random,
) -> tuple[list[dict], dict[str, str]]:
    rows = []
    warehouse_by_product: dict[str, str] = {}

    for idx, product in enumerate(products, start=1):
        pid = product["product_id"]
        warehouse = WAREHOUSES[(idx - 1) % len(WAREHOUSES)]
        warehouse_by_product[pid] = warehouse

        annual_units = max(80, txn_units_by_product.get(pid, 150))
        monthly_avg = annual_units / 12.0
        reorder_point = max(40, int(round(monthly_avg * 1.4)))

        # Create realistic mix of Ready, Low Cover, and At Risk stock levels
        roll = rng.random()
        if roll < 0.72:
            stock_level = int(round(reorder_point * rng.uniform(1.35, 3.2)))
            status = "Ready"
        elif roll < 0.88:
            stock_level = int(round(reorder_point * rng.uniform(1.0, 1.24)))
            status = "Low Cover"
        else:
            stock_level = max(12, int(round(reorder_point * rng.uniform(0.35, 0.92))))
            status = "At Risk"

        rows.append(
            {
                "inventory_id": f"INV-{idx:03d}",
                "product_id": pid,
                "warehouse": warehouse,
                "stock_level": stock_level,
                "reorder_point": reorder_point,
                "stock_status": status,
                "last_updated": "2026-12-14",
            }
        )

    return rows, warehouse_by_product


def build_campaigns(
    products: list[dict],
    transactions: list[dict],
    warehouse_by_product: dict[str, str],
    rng: random.Random,
) -> list[dict]:
    txns_by_product: dict[str, list[dict]] = defaultdict(list)
    for txn in transactions:
        txns_by_product[txn["product_id"]].append(txn)

    # Pick 30 distinct products with solid transaction histories for campaigns
    ranked_products = sorted(
        products,
        key=lambda p: len(txns_by_product[p["product_id"]]),
        reverse=True,
    )
    selected_products = ranked_products[:30]

    campaigns = []
    for idx, product in enumerate(selected_products, start=1):
        pid = product["product_id"]
        discount_pct = rng.choice(DISCOUNT_OPTIONS)
        warehouse = warehouse_by_product[pid]
        margin = float(product["profit_margin"])

        if idx <= 18:
            # Completed historical campaigns in 2026
            month_start = date(2026, rng.randint(1, 10), rng.randint(1, 14))
            end_date = month_start + timedelta(days=14)
            status = "Completed"
        elif idx <= 24:
            # Currently active Q4 campaigns spanning Dec 2026
            month_start = date(2026, 12, rng.randint(1, 8))
            end_date = month_start + timedelta(days=14)
            status = "Active"
        elif idx <= 28:
            month_start = date(2026, 12, rng.randint(18, 24))
            end_date = month_start + timedelta(days=10)
            status = "Scheduled"
        else:
            month_start = date(2026, 12, 27)
            end_date = date(2027, 1, 10)
            status = "Draft"

        start_str = month_start.isoformat()
        end_str = end_date.isoformat()

        if status in {"Completed", "Active"}:
            matching_txns = [
                t
                for t in txns_by_product[pid]
                if start_str <= t["date"] <= end_str
            ]
            units_sold = sum(int(t["quantity"]) for t in matching_txns)
            campaign_sales = round(
                sum(float(t["purchase_amount"]) for t in matching_txns), 2
            )
            net_margin_ratio = max(0.08, (margin - discount_pct * 0.45) / 100.0)
            roi = (
                round(1.6 + net_margin_ratio * 6.5 + min(units_sold, 40) * 0.02, 2)
                if units_sold > 0
                else 1.25
            )
            if roi >= 3.4:
                result = "Exceeded Target"
            elif roi >= 2.5:
                result = "On Target"
            else:
                result = "Underperformed"
        else:
            units_sold = 0
            campaign_sales = 0.0
            roi = 0.0
            result = "Pending"

        campaigns.append(
            {
                "campaign_id": f"CMP-{idx:03d}",
                "campaign_name": f"{product['name']} - {discount_pct}% Off",
                "product_id": pid,
                "warehouse": warehouse,
                "discount_pct": discount_pct,
                "start_date": start_str,
                "end_date": end_str,
                "units_sold": units_sold,
                "campaign_sales": f"{campaign_sales:.2f}",
                "roi": f"{roi:.2f}",
                "campaign_result": result,
                "status": status,
            }
        )

    return campaigns


def write_csv(path: Path, fieldnames: list[str], rows: list[dict]) -> None:
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def main() -> None:
    rng = random.Random(42)
    products = load_csv(PRODUCTS_PATH)
    transactions = load_csv(TRANSACTIONS_PATH)

    txn_units_by_product: dict[str, int] = defaultdict(int)
    for txn in transactions:
        txn_units_by_product[txn["product_id"]] += int(txn["quantity"])

    inventory_rows, warehouse_by_product = build_inventory(
        products, txn_units_by_product, rng
    )
    campaign_rows = build_campaigns(
        products, transactions, warehouse_by_product, rng
    )

    write_csv(
        INVENTORY_OUTPUT,
        [
            "inventory_id",
            "product_id",
            "warehouse",
            "stock_level",
            "reorder_point",
            "stock_status",
            "last_updated",
        ],
        inventory_rows,
    )
    write_csv(
        CAMPAIGNS_OUTPUT,
        [
            "campaign_id",
            "campaign_name",
            "product_id",
            "warehouse",
            "discount_pct",
            "start_date",
            "end_date",
            "units_sold",
            "campaign_sales",
            "roi",
            "campaign_result",
            "status",
        ],
        campaign_rows,
    )

    print(f"Generated {len(inventory_rows)} inventory records at {INVENTORY_OUTPUT}")
    print(f"Generated {len(campaign_rows)} campaign records at {CAMPAIGNS_OUTPUT}")


if __name__ == "__main__":
    main()
