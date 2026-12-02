from datetime import datetime, timezone
import json
from pathlib import Path
from typing import Any, Dict, List, Tuple

import joblib
import numpy as np
from sklearn.ensemble import IsolationForest
from sklearn.metrics import confusion_matrix, f1_score, precision_score, recall_score
from sklearn.preprocessing import StandardScaler

ARTIFACTS_DIR = Path(__file__).resolve().parents[1] / "ml_artifacts"
MODEL_PATH = ARTIFACTS_DIR / "isolation_forest.joblib"
METRICS_PATH = ARTIFACTS_DIR / "model_metrics.json"

FEATURE_ORDER: List[str] = [
    "amount_log",
    "amount_to_hist_avg_ratio",
    "tx_count_1h",
    "tx_count_24h",
    "minutes_since_prev_tx",
    "hour_ist",
    "is_new_device",
    "is_unfamiliar_location",
    "is_unfamiliar_merchant_cat",
    "failed_count_2h",
    "travel_speed_kmh",
]

_cached_bundle: Dict[str, Any] | None = None


def _features_to_array(feature_dicts: List[Dict[str, float]]) -> np.ndarray:
    return np.array([[float(d.get(k, 0.0)) for k in FEATURE_ORDER] for d in feature_dicts], dtype=np.float64)


def train_and_evaluate_isolation_forest(
    feature_dicts: List[Dict[str, float]],
    ground_truth_labels: List[bool],
    rule_flagged_predictions: List[bool],
    contamination: float = 0.04,
    random_state: int = 42,
) -> Dict[str, Any]:
    """
    Chronological train/test split (70% train / 30% test) with zero future-data leakage.
    Trains StandardScaler + IsolationForest without passing ground-truth labels into model training.
    """
    ARTIFACTS_DIR.mkdir(parents=True, exist_ok=True)
    n_total = len(feature_dicts)
    split_idx = int(n_total * 0.70)

    X_all = _features_to_array(feature_dicts)
    y_all = np.array(ground_truth_labels, dtype=int)
    rule_all = np.array(rule_flagged_predictions, dtype=int)

    X_train = X_all[:split_idx]
    X_test = X_all[split_idx:]
    y_test = y_all[split_idx:]
    rule_test = rule_all[split_idx:]

    scaler = StandardScaler()
    X_train_scaled = scaler.fit_transform(X_train)
    X_test_scaled = scaler.transform(X_test)

    iso_forest = IsolationForest(
        n_estimators=200,
        contamination=contamination,
        max_samples="auto",
        random_state=random_state,
        n_jobs=-1,
    )
    iso_forest.fit(X_train_scaled)

    # IsolationForest returns -1 for anomaly, 1 for normal
    raw_preds = iso_forest.predict(X_test_scaled)
    y_pred_ml = np.where(raw_preds == -1, 1, 0)

    def compute_metrics(y_true: np.ndarray, y_pred: np.ndarray) -> Tuple[Dict[str, float], Dict[str, int]]:
        tn, fp, fn, tp = confusion_matrix(y_true, y_pred, labels=[0, 1]).ravel()
        prec = float(precision_score(y_true, y_pred, zero_division=0))
        rec = float(recall_score(y_true, y_pred, zero_division=0))
        f1 = float(f1_score(y_true, y_pred, zero_division=0))
        fpr = float(fp / (fp + tn)) if (fp + tn) > 0 else 0.0
        fdr = rec  # fraud detection rate == recall / true positive rate
        return (
            {
                "precision": round(prec, 4),
                "recall": round(rec, 4),
                "f1_score": round(f1, 4),
                "false_positive_rate": round(fpr, 4),
                "fraud_detection_rate": round(fdr, 4),
            },
            {"tp": int(tp), "fp": int(fp), "tn": int(tn), "fn": int(fn)},
        )

    ml_metrics, ml_cm = compute_metrics(y_test, y_pred_ml)
    rule_metrics, rule_cm = compute_metrics(y_test, rule_test)

    bundle = {
        "scaler": scaler,
        "model": iso_forest,
        "feature_order": FEATURE_ORDER,
        "contamination": contamination,
        "trained_at": datetime.now(timezone.utc).isoformat(),
    }
    joblib.dump(bundle, MODEL_PATH)

    global _cached_bundle
    _cached_bundle = bundle

    fraud_rate = round(float(y_all.mean()) * 100.0, 2) if n_total > 0 else 0.0
    metrics_payload = {
        "model_name": "Scikit-learn Isolation Forest (Unsupervised Anomaly Detection)",
        "dataset_label": "Synthetic Banking Transaction Dataset (Chronological 70/30 Split)",
        "total_samples": int(n_total),
        "train_samples": int(split_idx),
        "test_samples": int(n_total - split_idx),
        "fraud_rate_percent": fraud_rate,
        "isolation_forest_metrics": ml_metrics,
        "rule_engine_metrics": rule_metrics,
        "confusion_matrix": ml_cm,
        "rule_confusion_matrix": rule_cm,
        "feature_names": FEATURE_ORDER,
        "model_limitations": [
            "Trained and evaluated exclusively on synthetic financial transactions; metrics do not represent real-world banking accuracy.",
            "Isolation Forest is sensitive to the configured contamination hyperparameter and global feature scaling.",
            "Unsupervised anomaly detection flags statistical outliers, including legitimate unusual behaviour (false positives).",
            "Does not capture complex relational fraud rings across multiple mule accounts without graph features.",
        ],
        "why_isolation_forest": (
            "In real banking environments, confirmed fraud labels arrive weeks after transactions via chargebacks or investigations "
            "and represent a tiny fraction of volume. Isolation Forest detects behavioural anomalies without requiring large volumes "
            "of labelled fraud data, making it well-suited as a supplementary signal alongside an explainable rule-based risk engine."
        ),
        "evaluated_at": datetime.now(timezone.utc).isoformat(),
    }
    METRICS_PATH.write_text(json.dumps(metrics_payload, indent=2), encoding="utf-8")
    return metrics_payload


def _load_bundle() -> Dict[str, Any] | None:
    global _cached_bundle
    if _cached_bundle is not None:
        return _cached_bundle
    if MODEL_PATH.exists():
        _cached_bundle = joblib.load(MODEL_PATH)
        return _cached_bundle
    return None


def score_single_transaction_ml(feature_dict: Dict[str, float]) -> Tuple[float, bool]:
    """Return normalized anomaly score in [0, 1] (higher = more anomalous) and boolean anomaly flag."""
    bundle = _load_bundle()
    if bundle is None:
        return 0.0, False
    scaler: StandardScaler = bundle["scaler"]
    model: IsolationForest = bundle["model"]
    arr = _features_to_array([feature_dict])
    scaled = scaler.transform(arr)
    # decision_function: positive = normal, negative = anomaly
    raw_decision = float(model.decision_function(scaled)[0])
    pred = int(model.predict(scaled)[0])
    # Map decision_function roughly from [-0.35, +0.35] -> [1.0, 0.0] clamped
    normalized = max(0.0, min(1.0, 0.5 - raw_decision))
    return round(normalized, 4), pred == -1


def score_batch_ml(feature_dicts: List[Dict[str, float]]) -> List[Tuple[float, bool]]:
    bundle = _load_bundle()
    if bundle is None or not feature_dicts:
        return [(0.0, False) for _ in feature_dicts]
    scaler: StandardScaler = bundle["scaler"]
    model: IsolationForest = bundle["model"]
    arr = _features_to_array(feature_dicts)
    scaled = scaler.transform(arr)
    decisions = model.decision_function(scaled)
    preds = model.predict(scaled)
    results: List[Tuple[float, bool]] = []
    for d, p in zip(decisions, preds):
        norm = max(0.0, min(1.0, 0.5 - float(d)))
        results.append((round(norm, 4), int(p) == -1))
    return results


def load_saved_model_metrics() -> Dict[str, Any]:
    if METRICS_PATH.exists():
        return json.loads(METRICS_PATH.read_text(encoding="utf-8"))
    return {
        "model_name": "Scikit-learn Isolation Forest (Not Yet Trained)",
        "dataset_label": "Synthetic Banking Transaction Dataset",
        "total_samples": 0,
        "train_samples": 0,
        "test_samples": 0,
        "fraud_rate_percent": 0.0,
        "isolation_forest_metrics": {
            "precision": 0.0,
            "recall": 0.0,
            "f1_score": 0.0,
            "false_positive_rate": 0.0,
            "fraud_detection_rate": 0.0,
        },
        "rule_engine_metrics": {
            "precision": 0.0,
            "recall": 0.0,
            "f1_score": 0.0,
            "false_positive_rate": 0.0,
            "fraud_detection_rate": 0.0,
        },
        "confusion_matrix": {"tp": 0, "fp": 0, "tn": 0, "fn": 0},
        "rule_confusion_matrix": {"tp": 0, "fp": 0, "tn": 0, "fn": 0},
        "feature_names": FEATURE_ORDER,
        "model_limitations": ["Model artifacts have not been generated yet. Run database seeding."],
        "why_isolation_forest": "Isolation Forest detects behavioural anomalies without requiring extensive labelled fraud data.",
        "evaluated_at": datetime.now(timezone.utc).isoformat(),
    }
