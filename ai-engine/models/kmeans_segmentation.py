"""K-Means++ clustering model and clustering evaluation metrics."""

from __future__ import annotations

import numpy as np
from scipy.spatial.distance import cdist


class StandardScaler:
    """Z-score feature standardizer."""

    def __init__(self) -> None:
        self.mean_: np.ndarray | None = None
        self.scale_: np.ndarray | None = None

    def fit(self, X: np.ndarray) -> "StandardScaler":
        self.mean_ = np.mean(X, axis=0)
        std = np.std(X, axis=0)
        self.scale_ = np.where(std == 0.0, 1.0, std)
        return self

    def transform(self, X: np.ndarray) -> np.ndarray:
        if self.mean_ is None or self.scale_ is None:
            raise RuntimeError("StandardScaler must be fitted before calling transform.")
        return (X - self.mean_) / self.scale_

    def fit_transform(self, X: np.ndarray) -> np.ndarray:
        return self.fit(X).transform(X)


class KMeansModel:
    """K-Means++ clustering estimator using Euclidean distance and multi-restart optimization."""

    def __init__(
        self,
        n_clusters: int = 4,
        n_init: int = 20,
        max_iter: int = 300,
        tol: float = 1e-6,
        random_state: int = 42,
    ) -> None:
        self.n_clusters = n_clusters
        self.n_init = n_init
        self.max_iter = max_iter
        self.tol = tol
        self.random_state = random_state
        self.cluster_centers_: np.ndarray | None = None
        self.labels_: np.ndarray | None = None
        self.inertia_: float = float("inf")

    def _init_kmeans_pp(self, X: np.ndarray, rng: np.random.Generator) -> np.ndarray:
        n_samples = X.shape[0]
        centers = np.empty((self.n_clusters, X.shape[1]), dtype=np.float64)
        first_idx = int(rng.integers(0, n_samples))
        centers[0] = X[first_idx]

        closest_sq_dist = np.sum((X - centers[0]) ** 2, axis=1)
        for k in range(1, self.n_clusters):
            total_dist = float(np.sum(closest_sq_dist))
            if total_dist <= 0.0:
                next_idx = int(rng.integers(0, n_samples))
            else:
                probs = closest_sq_dist / total_dist
                next_idx = int(rng.choice(n_samples, p=probs))
            centers[k] = X[next_idx]
            new_sq_dist = np.sum((X - centers[k]) ** 2, axis=1)
            closest_sq_dist = np.minimum(closest_sq_dist, new_sq_dist)
        return centers

    def _run_single_fit(
        self, X: np.ndarray, rng: np.random.Generator
    ) -> tuple[np.ndarray, np.ndarray, float]:
        centers = self._init_kmeans_pp(X, rng)
        labels = np.zeros(X.shape[0], dtype=np.int64)

        for _ in range(self.max_iter):
            distances = cdist(X, centers, metric="euclidean")
            labels = np.argmin(distances, axis=1)

            new_centers = np.empty_like(centers)
            for k in range(self.n_clusters):
                members = X[labels == k]
                if len(members) == 0:
                    new_centers[k] = X[int(rng.integers(0, X.shape[0]))]
                else:
                    new_centers[k] = np.mean(members, axis=0)

            shift = float(np.linalg.norm(new_centers - centers))
            centers = new_centers
            if shift <= self.tol:
                break

        final_distances = cdist(X, centers, metric="euclidean")
        labels = np.argmin(final_distances, axis=1)
        inertia = float(np.sum(final_distances[np.arange(X.shape[0]), labels] ** 2))
        return centers, labels, inertia

    def fit(self, X: np.ndarray) -> "KMeansModel":
        rng = np.random.default_rng(self.random_state)
        best_inertia = float("inf")
        best_centers = None
        best_labels = None

        for _ in range(self.n_init):
            centers, labels, inertia = self._run_single_fit(X, rng)
            if inertia < best_inertia:
                best_inertia = inertia
                best_centers = centers
                best_labels = labels

        self.cluster_centers_ = best_centers
        self.labels_ = best_labels
        self.inertia_ = best_inertia
        return self

    def predict_with_distances(self, X: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        if self.cluster_centers_ is None:
            raise RuntimeError("KMeansModel must be fitted before calling predict.")
        distances = cdist(X, self.cluster_centers_, metric="euclidean")
        labels = np.argmin(distances, axis=1)
        return labels, distances


def silhouette_score(X: np.ndarray, labels: np.ndarray) -> float:
    """Compute exact mean silhouette coefficient across all samples."""
    unique_labels = np.unique(labels)
    if len(unique_labels) < 2 or len(unique_labels) >= len(X):
        return 0.0

    dist_matrix = cdist(X, X, metric="euclidean")
    n_samples = X.shape[0]
    scores = np.zeros(n_samples, dtype=np.float64)

    masks = {lbl: labels == lbl for lbl in unique_labels}
    counts = {lbl: int(np.sum(mask)) for lbl, mask in masks.items()}

    for i in range(n_samples):
        own_lbl = labels[i]
        own_count = counts[own_lbl]
        if own_count <= 1:
            scores[i] = 0.0
            continue

        a_i = float(np.sum(dist_matrix[i, masks[own_lbl]]) / (own_count - 1))
        b_i = float("inf")
        for other_lbl, other_mask in masks.items():
            if other_lbl == own_lbl:
                continue
            mean_other = float(np.mean(dist_matrix[i, other_mask]))
            if mean_other < b_i:
                b_i = mean_other

        denom = max(a_i, b_i)
        scores[i] = (b_i - a_i) / denom if denom > 0.0 else 0.0

    return float(np.mean(scores))


def davies_bouldin_score(X: np.ndarray, labels: np.ndarray, centers: np.ndarray) -> float:
    """Compute Davies-Bouldin index (lower indicates better separation)."""
    k = len(centers)
    if k < 2:
        return 0.0

    scatters = np.zeros(k, dtype=np.float64)
    for i in range(k):
        members = X[labels == i]
        scatters[i] = (
            float(np.mean(np.linalg.norm(members - centers[i], axis=1)))
            if len(members) > 0
            else 0.0
        )

    center_dists = cdist(centers, centers, metric="euclidean")
    max_ratios = []
    for i in range(k):
        ratios = []
        for j in range(k):
            if i == j:
                continue
            denom = center_dists[i, j]
            ratios.append((scatters[i] + scatters[j]) / denom if denom > 0 else 0.0)
        max_ratios.append(max(ratios))
    return float(np.mean(max_ratios))


def calinski_harabasz_score(X: np.ndarray, labels: np.ndarray, centers: np.ndarray) -> float:
    """Compute Calinski-Harabasz variance ratio criterion (higher is better)."""
    n_samples = X.shape[0]
    k = len(centers)
    if k < 2 or n_samples <= k:
        return 0.0

    overall_mean = np.mean(X, axis=0)
    between_ss = 0.0
    within_ss = 0.0
    for idx in range(k):
        members = X[labels == idx]
        if len(members) == 0:
            continue
        between_ss += len(members) * float(np.sum((centers[idx] - overall_mean) ** 2))
        within_ss += float(np.sum((members - centers[idx]) ** 2))

    if within_ss <= 0.0:
        return 0.0
    return float((between_ss / (k - 1)) / (within_ss / (n_samples - k)))
