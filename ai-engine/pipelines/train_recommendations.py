"""Item-based collaborative filtering pipeline using transactions, products, customers, and inventory CSVs."""

from __future__ import annotations

import json
import math
from pathlib import Path

import joblib
import numpy as np
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[2]
RAW_DIR = PROJECT_ROOT / "data" / "raw"
PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"
MODEL_PATH = PROJECT_ROOT / "ai-engine" / "models" / "product_cf_model.joblib"
METRICS_PATH = PROJECT_ROOT / "ai-engine" / "evaluation" / "recommendation_metrics.json"
INTERACTIONS_PATH = PROCESSED_DIR / "user_item_interactions.csv"

SHRINKAGE = 5.0


def load_and_clean_interactions() -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, dict]:
    """Load CSVs, clean invalid records, and build implicit user-item confidence scores."""
    txns = pd.read_csv(RAW_DIR / "transactions.csv")
    products = pd.read_csv(RAW_DIR / "products.csv")
    customers = pd.read_csv(RAW_DIR / "customers.csv")
    inventory = pd.read_csv(RAW_DIR / "inventory.csv")

    raw_txns = len(txns)

    products = products.drop_duplicates(subset=["product_id"]).copy()
    products["product_id"] = products["product_id"].astype(str).str.strip()
    products["price"] = pd.to_numeric(products["price"], errors="coerce").fillna(0.0)
    products["profit_margin"] = pd.to_numeric(products["profit_margin"], errors="coerce").fillna(30.0)

    inventory = inventory.drop_duplicates(subset=["product_id"]).copy()
    inventory["product_id"] = inventory["product_id"].astype(str).str.strip()
    inventory["stock_level"] = pd.to_numeric(inventory["stock_level"], errors="coerce").fillna(0).astype(int)
    products = products.merge(
        inventory[["product_id", "stock_level", "stock_status"]],
        on="product_id",
        how="left",
    )
    products["stock_level"] = products["stock_level"].fillna(0).astype(int)
    products["stock_status"] = products["stock_status"].fillna("Unknown")

    customers = customers.drop_duplicates(subset=["customer_id"]).copy()
    customers["customer_id"] = customers["customer_id"].astype(str).str.strip()

    txns = txns.drop_duplicates(subset=["transaction_id"]).copy()
    txns["customer_id"] = txns["customer_id"].astype(str).str.strip()
    txns["product_id"] = txns["product_id"].astype(str).str.strip()
    txns["date"] = pd.to_datetime(txns["date"], errors="coerce")
    txns["quantity"] = pd.to_numeric(txns["quantity"], errors="coerce").fillna(1).clip(lower=1)
    txns["purchase_amount"] = pd.to_numeric(txns["purchase_amount"], errors="coerce").fillna(0.0).clip(lower=0.0)
    txns = txns.dropna(subset=["date"])

    valid_customers = set(customers["customer_id"])
    valid_products = set(products["product_id"])
    txns = txns[
        txns["customer_id"].isin(valid_customers) & txns["product_id"].isin(valid_products)
    ].copy()

    interactions = (
        txns.groupby(["customer_id", "product_id"], as_index=False)
        .agg(
            total_units=("quantity", "sum"),
            txn_count=("transaction_id", "count"),
            total_spend=("purchase_amount", "sum"),
            last_date=("date", "max"),
        )
    )
    interactions["confidence"] = (1.0 + np.log1p(interactions["total_units"])).round(4)

    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    interactions.to_csv(INTERACTIONS_PATH, index=False)

    cleaning_report = {
        "raw_transactions": raw_txns,
        "cleaned_transactions": len(txns),
        "unique_user_item_pairs": len(interactions),
        "unique_customers": int(interactions["customer_id"].nunique()),
        "unique_products": int(interactions["product_id"].nunique()),
        "sparsity_pct": round(
            (1.0 - len(interactions) / (len(customers) * len(products))) * 100.0, 2
        ),
    }
    return interactions, products, customers, cleaning_report


def compute_item_similarity(R: np.ndarray, shrinkage: float = SHRINKAGE) -> np.ndarray:
    """Compute shrinkage-regularized cosine similarity between all item columns."""
    # R shape: (n_users, n_items)
    norms = np.linalg.norm(R, axis=0, keepdims=True)
    safe_norms = np.where(norms == 0.0, 1.0, norms)
    R_unit = R / safe_norms
    cos_sim = R_unit.T @ R_unit

    binary = (R > 0).astype(np.float64)
    co_counts = binary.T @ binary
    shrink_factor = co_counts / (co_counts + shrinkage)
    sim = cos_sim * shrink_factor
    np.fill_diagonal(sim, 0.0)
    return sim


def score_user_items(user_vec: np.ndarray, sim_matrix: np.ndarray) -> np.ndarray:
    """Compute item-based CF prediction scores for a single user interaction vector."""
    raw_scores = user_vec @ sim_matrix
    denom = (user_vec > 0).astype(np.float64) @ np.abs(sim_matrix)
    scores = np.where(denom > 1e-9, raw_scores / denom, 0.0)
    # Mask already-purchased items so recommendations surface new discovery
    scores = np.where(user_vec > 0, -1.0, scores)
    return scores


def evaluate_holdout(
    interactions: pd.DataFrame,
    user_ids: list[str],
    product_ids: list[str],
) -> dict:
    """Hold out each eligible user's most recent item interaction and evaluate Top-K CF metrics."""
    user_idx_map = {uid: i for i, uid in enumerate(user_ids)}
    prod_idx_map = {pid: j for j, pid in enumerate(product_ids)}

    sorted_inter = interactions.sort_values(
        by=["customer_id", "last_date", "confidence"], ascending=[True, True, True]
    )

    train_rows = []
    test_holdouts: dict[int, int] = {}

    for uid, grp in sorted_inter.groupby("customer_id"):
        u_idx = user_idx_map[uid]
        if len(grp) >= 3:
            train_rows.append(grp.iloc[:-1])
            test_pid = str(grp.iloc[-1]["product_id"])
            test_holdouts[u_idx] = prod_idx_map[test_pid]
        else:
            train_rows.append(grp)

    train_df = pd.concat(train_rows, ignore_index=True)
    R_train = np.zeros((len(user_ids), len(product_ids)), dtype=np.float64)
    for _, row in train_df.iterrows():
        R_train[user_idx_map[row["customer_id"]], prod_idx_map[row["product_id"]]] = float(
            row["confidence"]
        )

    sim_train = compute_item_similarity(R_train)
    popularity_scores = np.sum(R_train > 0, axis=0).astype(np.float64)

    def eval_topk(k: int, use_popularity: bool = False) -> dict:
        hits = 0
        ndcg_sum = 0.0
        recommended_items = set()

        for u_idx, target_p_idx in test_holdouts.items():
            u_vec = R_train[u_idx]
            if use_popularity:
                scores = np.where(u_vec > 0, -1.0, popularity_scores)
            else:
                scores = score_user_items(u_vec, sim_train)

            top_k = np.argsort(scores)[::-1][:k]
            recommended_items.update(int(i) for i in top_k)

            if target_p_idx in top_k:
                hits += 1
                rank = int(np.where(top_k == target_p_idx)[0][0]) + 1
                ndcg_sum += 1.0 / math.log2(rank + 1)

        n_eval = len(test_holdouts) or 1
        hit_rate = hits / n_eval
        precision = hits / (n_eval * k)
        recall = hit_rate  # 1 held-out item per user
        ndcg = ndcg_sum / n_eval
        coverage = len(recommended_items) / len(product_ids)
        return {
            "hit_rate": round(hit_rate * 100.0, 2),
            "precision": round(precision * 100.0, 2),
            "recall": round(recall * 100.0, 2),
            "ndcg": round(ndcg, 4),
            "coverage_pct": round(coverage * 100.0, 2),
        }

    cf_at_5 = eval_topk(5, use_popularity=False)
    cf_at_10 = eval_topk(10, use_popularity=False)
    pop_at_10 = eval_topk(10, use_popularity=True)

    return {
        "evaluated_users": len(test_holdouts),
        "cf_at_5": cf_at_5,
        "cf_at_10": cf_at_10,
        "popularity_baseline_at_10": pop_at_10,
    }


def extract_top_pairs(
    sim_matrix: np.ndarray,
    R_binary: np.ndarray,
    product_ids: list[str],
    product_catalog: dict[str, dict],
    top_n: int = 8,
) -> list[dict]:
    """Extract highest-affinity distinct product pairs learned by collaborative filtering."""
    co_matrix = R_binary.T @ R_binary
    pairs = []
    n_items = len(product_ids)

    for i in range(n_items):
        for j in range(i + 1, n_items):
            score = float(sim_matrix[i, j])
            co_users = int(co_matrix[i, j])
            if score <= 0.0 or co_users < 3:
                continue
            p_a = product_catalog[product_ids[i]]
            p_b = product_catalog[product_ids[j]]
            pairs.append(
                {
                    "product_a_id": p_a["product_id"],
                    "product_a_name": p_a["name"],
                    "product_a_category": p_a["category"],
                    "product_b_id": p_b["product_id"],
                    "product_b_name": p_b["name"],
                    "product_b_category": p_b["category"],
                    "similarity": round(score, 4),
                    "co_buyers": co_users,
                }
            )

    pairs.sort(key=lambda item: item["similarity"], reverse=True)
    return pairs[:top_n]


def train_and_evaluate() -> dict:
    """Run full CF preprocessing, holdout evaluation, full-matrix training, and model export."""
    interactions, products, customers, cleaning_report = load_and_clean_interactions()

    user_ids = sorted(customers["customer_id"].tolist())
    product_ids = sorted(products["product_id"].tolist())
    user_idx_map = {uid: i for i, uid in enumerate(user_ids)}
    prod_idx_map = {pid: j for j, pid in enumerate(product_ids)}

    evaluation = evaluate_holdout(interactions, user_ids, product_ids)

    # Fit final production similarity matrix on all cleaned interactions
    R_full = np.zeros((len(user_ids), len(product_ids)), dtype=np.float64)
    for _, row in interactions.iterrows():
        R_full[user_idx_map[row["customer_id"]], prod_idx_map[row["product_id"]]] = float(
            row["confidence"]
        )

    sim_full = compute_item_similarity(R_full)
    R_binary = (R_full > 0).astype(np.float64)

    product_catalog = {
        str(row["product_id"]): {
            "product_id": str(row["product_id"]),
            "name": str(row["name"]),
            "category": str(row["category"]),
            "price": round(float(row["price"]), 2),
            "profit_margin": round(float(row["profit_margin"]), 2),
            "stock_level": int(row["stock_level"]),
            "stock_status": str(row["stock_status"]),
            "buyer_count": int(np.sum(R_binary[:, prod_idx_map[str(row["product_id"])]])),
        }
        for _, row in products.iterrows()
    }

    customer_catalog = {
        str(row["customer_id"]): {
            "customer_id": str(row["customer_id"]),
            "age": int(row["age"]),
            "location": str(row["location"]),
            "preferred_category": str(row["preferred_category"]),
            "spending": round(float(row["spending"]), 2),
            "purchase_frequency": int(row["purchase_frequency"]),
        }
        for _, row in customers.iterrows()
    }

    top_pairs = extract_top_pairs(sim_full, R_binary, product_ids, product_catalog, top_n=8)

    artifact = {
        "model_type": "Item-Based Collaborative Filtering (Shrinkage Cosine)",
        "version": "1.0.0",
        "shrinkage": SHRINKAGE,
        "user_ids": user_ids,
        "product_ids": product_ids,
        "user_idx_map": user_idx_map,
        "prod_idx_map": prod_idx_map,
        "user_item_matrix": R_full,
        "item_similarity_matrix": sim_full,
        "product_catalog": product_catalog,
        "customer_catalog": customer_catalog,
        "evaluation": evaluation,
        "cleaning_report": cleaning_report,
        "top_pairs": top_pairs,
    }

    MODEL_PATH.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(artifact, MODEL_PATH)

    summary_json = {
        "model_type": artifact["model_type"],
        "evaluation": evaluation,
        "cleaning_report": cleaning_report,
        "top_pairs": top_pairs,
        "model_file": str(MODEL_PATH),
    }
    METRICS_PATH.parent.mkdir(parents=True, exist_ok=True)
    METRICS_PATH.write_text(json.dumps(summary_json, indent=2), encoding="utf-8")
    return summary_json


if __name__ == "__main__":
    result = train_and_evaluate()
    print(json.dumps(result, indent=2))
