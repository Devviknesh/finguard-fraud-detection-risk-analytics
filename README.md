# FinGuard — Banking Transaction Fraud Detection & Risk Analytics System

> **Intelligent Transaction Monitoring, Fraud Detection & Financial Risk Management.**

[![CI](https://github.com/Devviknesh/finguard-fraud-detection-risk-analytics/actions/workflows/ci.yml/badge.svg)](https://github.com/Devviknesh/finguard-fraud-detection-risk-analytics/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

FinGuard is an end-to-end, production-inspired portfolio application demonstrating **banking transaction monitoring, explainable rule-based fraud scoring, unsupervised ML anomaly detection, role-based investigation workflows, and internal control auditability**.

- **Live Web Application:** https://finguard-fraud-detection-risk-analy.vercel.app
- **Live FastAPI Backend:** https://finguard-api-vdxl.onrender.com
- **Swagger / OpenAPI Docs:** https://finguard-api-vdxl.onrender.com/docs
- **GitHub Repository:** https://github.com/Devviknesh/finguard-fraud-detection-risk-analytics

> **Note on Free-Tier Cold Starts:** Hosted on Render Free + Neon Free Postgres; initial requests after 15 minutes of inactivity may take ~30–50 seconds while the backend instance wakes up.

> **Synthetic Data & Educational Disclaimer:** All customers, accounts, transactions, alerts, and evaluation metrics in FinGuard are generated from a deterministic **synthetic financial dataset** (`seed=42`, INR currency). FinGuard does not use real customer PII, perform live payment blocking, or claim compliance with RBI, AML, KYC, PCI DSS, GDPR, or ISO 27001.

---

## Business Problem & Proposed Solution

- **Business Problem:** Financial institutions face rapidly escalating fraud across digital rails (UPI, IMPS, cards, net banking) while needing to balance fraud detection against false-positive analyst fatigue, explain automated risk flags to auditors, and enforce internal controls like segregation of duties.
- **Proposed Solution:** FinGuard combines a **transparent 0–100 heuristic rule engine** (primary decision mechanism with per-factor evidence) with a **chronologically trained Scikit-learn Isolation Forest** (supplementary behavioural anomaly signal), integrated into an analyst investigation console with server-side RBAC and an append-only audit trail.

---

## Key Features

- **Executive Risk Dashboard:** Dynamic KPIs (Total Transactions, Flagged Exposure Value, High/Critical counts, Open Fraud Alerts, Confirmed Synthetic Fraud), IST daily volume & flagged trends, risk distribution, channel & city breakdowns, and date/risk filters.
- **Transaction Monitoring & Details:** Searchable, sortable, paginated ledger across 10,600+ synthetic transactions with multi-criteria filters, authorized CSV export, and per-transaction causal baseline comparisons.
- **Explainable Risk-Scoring Engine (0–100):** 8 configurable heuristic rules (`HIGH_AMOUNT_DEVIATION`, `HIGH_FREQUENCY_VELOCITY`, `UNFAMILIAR_LOCATION`, `NEW_OR_UNFAMILIAR_DEVICE`, `UNUSUAL_TIME`, `REPEATED_FAILED_ATTEMPTS`, `UNUSUAL_MERCHANT_CATEGORY`, `IMPLAUSIBLE_TRAVEL`) evaluated strictly against prior history (`occurred_at < tx.occurred_at`) to guarantee zero future-data leakage.
- **Lightweight Machine Learning:** Chronologically trained Scikit-learn `IsolationForest` (70/30 split) exposing normalized anomaly scores, flags, confusion matrices, and documented limitations.
- **Interactive Transaction Simulator:** Real-time demo console with 5 one-click fraud scenarios showing immediate score breakdowns, ML results, and automatic Fraud Alert escalation.
- **Fraud Alert Investigation Workflow:** Lifecycle states (`OPEN`, `UNDER_REVIEW`, `CONFIRMED_FRAUD`, `FALSE_POSITIVE`, `RESOLVED`), resolution reasons, and analyst investigation notes.
- **Customer Risk Profiles:** Spending averages, known devices, common cities, channel mix, and alert history for 520 fictional Indian customers.
- **RBAC & Append-Only Audit Trail:** Server-side role separation across **Administrator**, **Risk Analyst**, and read-only **Auditor** (`403` enforced on unauthorized API calls) plus searchable audit logs.
- **Reports & Settings:** Downloadable CSV exports, printable Executive Risk Report, light/dark mode, and configurable rule weights/thresholds (safely locked for public demo users).

---

## Screenshots (Captured from Working Application)

| Landing Page | Executive Dashboard |
|---|---|
| ![FinGuard Landing](docs/screenshots/01-landing.png) | ![Executive Dashboard](docs/screenshots/02-dashboard.png) |

| Transaction Monitoring | Transaction Detail & Explainability |
|---|---|
| ![Transaction Monitoring](docs/screenshots/03-transactions.png) | ![Transaction Detail](docs/screenshots/04-transaction-detail.png) |

| Interactive Transaction Simulator | Fraud Alert Investigation |
|---|---|
| ![Transaction Simulator](docs/screenshots/05-simulator-critical.png) | ![Fraud Alerts](docs/screenshots/06-alerts-investigation.png) |

| Risk & ML Evaluation | Audit Logs (Admin / Auditor) |
|---|---|
| ![Risk and ML Analytics](docs/screenshots/07-analytics-ml.png) | ![Audit Logs](docs/screenshots/08-audit-logs.png) |

---

## System Architecture

```mermaid
flowchart LR
    U["User Browser\n(Admin / Risk Analyst / Auditor)"] -->|HTTPS| FE["React + TypeScript SPA\n(Vite, Tailwind CSS, Recharts)"]
    FE -->|REST JSON / CSV\nJWT + HttpOnly Cookie| API["FastAPI REST API (/api/v1)\nAuth, RBAC, Validation, Rate Limiter"]
    subgraph Backend["Modular Monolith Services"]
        AUTH["Auth & Users"]
        TX["Transactions & Simulator"]
        RISK["Explainable Rule Engine\n(0-100 Causal Scoring)"]
        ML["Isolation Forest ML\n(Supplementary Signal)"]
        ALERT["Fraud Alerts & Notes"]
        ANALYTICS["Analytics & Reporting"]
        AUDIT["Append-Only Audit Logs"]
    end
    API --> Backend
    Backend -->|SQLAlchemy 2.0 ORM| DB[("PostgreSQL (Neon)\n/ SQLite Fallback")]
```

---

## Database ER Diagram

```mermaid
erDiagram
    USERS ||--o{ FRAUD_ALERTS : "assigned_to"
    USERS ||--o{ INVESTIGATION_NOTES : "writes"
    USERS ||--o{ AUDIT_LOGS : "performs"
    CUSTOMERS ||--o{ ACCOUNTS : "owns"
    CUSTOMERS ||--o{ TRANSACTIONS : "initiates"
    CUSTOMERS ||--o{ FRAUD_ALERTS : "linked_to"
    ACCOUNTS ||--o{ TRANSACTIONS : "debited_or_credited"
    TRANSACTIONS ||--|| RISK_ASSESSMENTS : "evaluated_by"
    TRANSACTIONS ||--o| FRAUD_ALERTS : "escalates_to"
    RISK_ASSESSMENTS ||--o{ RISK_FACTORS : "explained_by"
    FRAUD_ALERTS ||--o{ INVESTIGATION_NOTES : "documented_with"
```

See [docs/DATABASE_DESIGN.md](docs/DATABASE_DESIGN.md) for full column and constraint specifications.

---

## Technology Stack

- **Frontend:** React 18, TypeScript, Vite, Tailwind CSS, Recharts, Lucide React, React Router, TanStack Query
- **Backend:** Python 3.11, FastAPI, Pydantic v2, SQLAlchemy 2.0, Alembic, PostgreSQL (`psycopg`) / SQLite fallback
- **Security:** Argon2id (`argon2-cffi`), PyJWT (short-lived HS256 JWT + HttpOnly cookie), server-side RBAC, sliding-window rate limiting, restricted CORS, security headers
- **Analytics & ML:** Pandas, NumPy, Scikit-learn (`IsolationForest`, `StandardScaler`), Faker (`en_IN`)
- **Testing & CI:** Pytest, Ruff, Vitest, Playwright, GitHub Actions
- **Deployment Target:** Vercel (Frontend), Render (Backend), Neon (PostgreSQL)

---

## Fraud Detection & ML Evaluation (Synthetic Data Results)

All metrics below are computed on a **chronological 70/30 train/test split** of FinGuard's deterministic synthetic dataset (**520 customers, 646 accounts, 10,606 transactions, 2.63% synthetic fraud rate**, 3,182 test transactions):

| Metric | Rule Engine (≥ 60 Threshold) | Isolation Forest (Unsupervised) |
|---|---:|---:|
| **Precision** | 77.94% | 61.26% |
| **Recall / Fraud Detection Rate** | 58.89% | 75.56% |
| **F1 Score** | 67.09% | 67.66% |
| **False Positive Rate (FPR)** | 0.49% | 1.39% |
| **Confusion Matrix (TP / FP / TN / FN)** | 53 / 15 / 3,077 / 37 | 68 / 43 / 3,049 / 22 |

> **Note:** Risk scores (0–100) are heuristic prioritization indicators, not calibrated probabilities of fraud. See [docs/RISK_ENGINE.md](docs/RISK_ENGINE.md) and [docs/MODEL_EVALUATION.md](docs/MODEL_EVALUATION.md).

---

## Local Setup & Quickstart

### 1. Clone & Configure Environment
```bash
git clone https://github.com/Devviknesh/finguard-fraud-detection-risk-analytics.git
cd finguard-fraud-detection-risk-analytics
cp .env.example .env
```

### 2. Backend Setup, Migrations & Synthetic Seeding
```bash
cd backend
python -m venv .venv
# Windows: .venv\Scripts\activate  |  macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
alembic upgrade head
python scripts/seed_db.py
uvicorn app.main:app --reload --port 8000
```
API Swagger docs are available at `http://127.0.0.1:8000/docs` and ReDoc at `http://127.0.0.1:8000/redoc`.

### 3. Frontend Setup
```bash
cd frontend
npm install
npm run dev
```
Open `http://localhost:5173`. Use the one-click **Portfolio Reviewer Demo Access** buttons on `/login` (`Risk Analyst`, `Auditor`, or `Admin Preview`).

---

## Running Tests

```bash
# Backend unit & RBAC integration tests + linter
backend/.venv/Scripts/pytest.exe tests/backend -v
backend/.venv/Scripts/ruff.exe check backend/app backend/scripts tests/backend

# Frontend typecheck, unit tests & production build
cd frontend && npm run lint && npm test && npm run build

# Playwright end-to-end tests
cd tests/e2e && npm install && npx playwright install chromium && npx playwright test
```

---

## Documentation Index

- [Architecture Overview](docs/ARCHITECTURE.md)
- [Database Design](docs/DATABASE_DESIGN.md)
- [Explainable Risk Engine](docs/RISK_ENGINE.md)
- [ML Model Evaluation](docs/MODEL_EVALUATION.md)
- [Digital Risk Alignment & Control Matrix](docs/RISK_CONTROL_MATRIX.md)
- [Security & Threat Model](docs/SECURITY.md)
- [REST API Reference](docs/API_REFERENCE.md)
- [Cloud Deployment Guide](docs/DEPLOYMENT.md)
- [Testing Guide](docs/TESTING.md)
- [Interview Guide (26 Q&A)](docs/INTERVIEW_GUIDE.md)
- [5-Minute Live Demo Script](docs/DEMO_SCRIPT.md)

---

## Project Limitations & Future Improvements

- **Limitations:** Uses synthetic data only; in-memory single-process rate limiter; no MFA/SSO; application-level append-only audit logs without cryptographic WORM storage; no relational graph features for coordinated mule rings.
- **Future Improvements:** Distributed Redis rate limiting & feature caching, maker-checker approval workflow for risk rule updates, graph-based entity linking, and OIDC/MFA authentication.

## License

Released under the [MIT License](LICENSE).
