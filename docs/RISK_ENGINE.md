# FinGuard — Explainable Risk-Scoring Engine

## 1. Philosophy & Governance Disclaimer

FinGuard's primary fraud detection mechanism is a **transparent, rule-based heuristic risk engine** (`backend/app/services/risk_engine.py`).

> **Important:** The risk score (0–100) is a **heuristic risk indicator** used to prioritize analyst review—it is **not** a calibrated probability of fraud, and FinGuard never blocks live payments.

## 2. Configurable Rules & Default Weights

| Rule Code | Risk Indicator | Default Points | Core Logic |
|---|---|---:|---|
| `HIGH_AMOUNT_DEVIATION` | Amount significantly above customer average | +25 | Amount ≥ 3.0× prior average (min ₹10,000), or ≥ ₹50,000 fallback when customer has < 3 prior transactions |
| `HIGH_FREQUENCY_VELOCITY` | High transaction frequency | +20 | ≥ 3 transactions in prior 60 minutes OR ≥ 6 transactions in prior 24 hours |
| `UNFAMILIAR_LOCATION` | Unfamiliar transaction location | +15 | City not observed in prior history or registered home city |
| `NEW_OR_UNFAMILIAR_DEVICE` | New or unfamiliar device | +10 | Device ID not present in customer's known devices or prior history |
| `UNUSUAL_TIME` | Unusual transaction time | +10 | Occurred between 00:00–05:00 IST when customer historical night ratio ≤ 15% |
| `REPEATED_FAILED_ATTEMPTS` | Multiple recent failed transactions | +10 | ≥ 2 `FAILED` transactions in the preceding 2 hours |
| `UNUSUAL_MERCHANT_CATEGORY` | Unusual merchant category | +10 | Elevated-risk category (`Crypto & Digital Assets`, `Luxury Jewellery`, `Gambling & Betting`, `Cross-Border Remittance`) or unseen category ≥ ₹15,000 |
| `IMPLAUSIBLE_TRAVEL` | Geographically implausible travel | +25 | Haversine distance ≥ 500 km from prior transaction within 4 hours at ≥ 800 km/h implied speed |

Total points are capped at **100** (`min(100, sum(points))`).

## 3. Risk Categories & Escalation Threshold

- **0–29 (`LOW`)**: Standard processing; no escalation required.
- **30–59 (`MEDIUM`)**: Elevated risk score; monitor subsequent customer activity.
- **60–79 (`HIGH`)**: Refer for Risk Analyst investigation and verification.
- **80–100 (`CRITICAL`)**: Refer immediately for manual fraud investigation.

By default (`v1.0.0`), any transaction scoring **≥ 60** is flagged (`is_flagged = True`) and automatically generates a `FraudAlert` in `OPEN` status. Both rule weights and the global alert threshold are versioned (`RiskConfigVersion`).

## 4. Zero Future-Data Leakage Guarantee

When evaluating any transaction $T$ occurring at timestamp $t$:
- Only transactions belonging to that customer with `occurred_at < t` are included in the historical baseline.
- Both batch seeding (`backend/scripts/seed_db.py`) and live simulation (`simulate_transaction`) call the exact same pure function `evaluate_transaction_rules(...)`, ensuring consistent behaviour across historical backtesting, unit tests, and live demos.
