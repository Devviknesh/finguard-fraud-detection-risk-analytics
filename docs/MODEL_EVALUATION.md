# FinGuard — Machine Learning Model Evaluation

> **Synthetic Data Notice:** All metrics below were computed strictly on FinGuard's deterministic synthetic banking dataset (`seed=42`, 10,606 transactions, 2.63% synthetic fraud rate) using a chronological 70/30 train/test split (`model_metrics.json`). These numbers do not represent real-world bank production accuracy.

## 1. Why Isolation Forest?

In real-world banking and digital risk environments:
1. **Label Scarcity & Delay:** Fraud represents a small minority of transactions (often < 1–3%), and confirmed fraud labels frequently arrive weeks later via customer disputes or chargebacks.
2. **Evolving Patterns:** Fraudsters continuously adapt tactics; supervised classifiers trained only on past fraud labels struggle with novel anomalies.
3. **Role in FinGuard:** `Scikit-learn IsolationForest` operates as an **unsupervised supplementary signal** (`ml_anomaly_score`, `ml_is_anomaly`) alongside the primary explainable rule-based scoring engine.

## 2. Causal Feature Engineering (Zero Leakage)

All 11 features are computed using strictly prior customer transactions (`occurred_at < tx.occurred_at`):
1. `amount_log` (`log1p(amount)`)
2. `amount_to_hist_avg_ratio`
3. `tx_count_1h`
4. `tx_count_24h`
5. `minutes_since_prev_tx`
6. `hour_ist`
7. `is_new_device`
8. `is_unfamiliar_location`
9. `is_unfamiliar_merchant_cat`
10. `failed_count_2h`
11. `travel_speed_kmh`

Ground-truth labels (`is_synthetic_fraud`) are **never** passed to `StandardScaler` or `IsolationForest.fit()`.

## 3. Chronological Evaluation Results (Test Split: 3,182 Transactions)

- **Total Dataset:** 10,606 transactions (520 synthetic customers, 90 days)
- **Train Split (First 70% chronologically):** 7,424 transactions
- **Test Split (Last 30% chronologically):** 3,182 transactions
- **Overall Synthetic Fraud Rate:** 2.63% (279 synthetic fraud cases)

| Metric | Rule Engine (≥ 60 Threshold) | Isolation Forest (Unsupervised) |
|---|---:|---:|
| **Precision** | 77.94% (0.7794) | 61.26% (0.6126) |
| **Recall / Fraud Detection Rate** | 58.89% (0.5889) | 75.56% (0.7556) |
| **F1 Score** | 67.09% (0.6709) | 67.66% (0.6766) |
| **False Positive Rate (FPR)** | 0.49% (0.0049) | 1.39% (0.0139) |
| **True Positives (TP)** | 53 | 68 |
| **False Positives (FP)** | 15 | 43 |
| **True Negatives (TN)** | 3,077 | 3,049 |
| **False Negatives (FN)** | 37 | 22 |

### Interpretation for Digital Risk Consulting

- The **Rule Engine** achieves higher precision (77.94%) and a very low false-positive rate (0.49%), keeping analyst alert fatigue low and providing transparent auditability.
- **Isolation Forest** achieves higher recall / fraud detection rate (75.56% vs 58.89%), catching subtle multi-feature behavioural outliers that fell just below a single rule threshold, at the cost of a higher false-positive rate (1.39%).
- Combining **explainable rules as the primary control** with **ML anomaly flags as supplementary triage context** illustrates a balanced defence-in-depth approach.

## 4. Model Limitations

- Trained and evaluated exclusively on synthetic financial transactions; does not reflect real banking populations.
- Sensitive to the `contamination` hyperparameter and global feature scaling.
- Flags statistical outliers (including benign anomalies such as sudden legitimate travel or high-ticket purchases).
- Lacks graph/relational features needed to detect coordinated mule-account rings.
