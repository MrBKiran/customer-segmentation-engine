"""Rule-based quartile baseline, K-Means over k=2..8, DBSCAN check."""
from itertools import combinations

import numpy as np
from sklearn.cluster import DBSCAN, KMeans
from sklearn.metrics import adjusted_rand_score, silhouette_score

SEEDS = (0, 1, 2, 3, 4)


def quartile_groups(table):
    score = lambda s: np.ceil(s.rank(method="first", pct=True) * 4)
    total = score(-table["recency_days"]) + score(table["frequency"]) + score(table["monetary"])
    return np.digitize(total.to_numpy(), [5.5, 8.5, 10.5])


def evaluate_k(Z, k):
    runs = [KMeans(k, n_init=10, random_state=s).fit(Z) for s in SEEDS]
    best = min(runs, key=lambda m: m.inertia_)
    return best, {
        "k": k,
        "silhouette": float(silhouette_score(Z, best.labels_, sample_size=min(len(Z), 5000), random_state=0)),
        "min_cluster_size": int(np.bincount(best.labels_).min()),
        "seed_ari": float(np.mean([adjusted_rand_score(a.labels_, b.labels_) for a, b in combinations(runs, 2)])),
    }


def fit(Z, ks=range(2, 9)):
    """Best silhouette among stable k>=3 (two groups are too coarse to act on)."""
    if len(np.unique(Z.round(8), axis=0)) < 8:
        raise ValueError("Insufficient variation: fewer than 8 distinct customer profiles to cluster.")
    results = [evaluate_k(Z, k) for k in ks]
    usable = [(m, r) for m, r in results
              if r["k"] >= 3 and r["seed_ari"] >= 0.9 and r["min_cluster_size"] >= 0.03 * len(Z)]
    model, _ = max(usable or results, key=lambda t: t[1]["silhouette"])
    return model, [r for _, r in results]


def dbscan_noise(Z, eps=0.5, min_samples=10):
    labels = DBSCAN(eps=eps, min_samples=min_samples).fit_predict(Z)
    return {"eps": eps, "clusters": int(len(set(labels) - {-1})), "noise_share": float((labels == -1).mean())}
