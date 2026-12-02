# FinGuard — System Architecture

## 1. Architectural Pattern

FinGuard uses a **modular monolithic architecture** designed for interview explainability, maintainability, and zero-cost cloud deployment. Rather than introducing unnecessary microservices, message brokers, or distributed caches, all domain modules live inside a cleanly layered FastAPI backend communicating with a relational PostgreSQL (or local SQLite) database.

## 2. High-Level System Diagram

```mermaid
flowchart LR
    U["User Browser\n(Admin / Risk Analyst / Auditor)"] -->|HTTPS| FE["React + TypeScript SPA\n(Vite, Tailwind CSS, Recharts)\nHosted on Vercel"]
    FE -->|REST JSON / CSV\nJWT + HttpOnly Cookie| API["FastAPI REST API (/api/v1)\nAuth, RBAC, Validation, Rate Limiter\nHosted on Render"]
    subgraph Backend["Modular Monolith Services"]
        AUTH["Auth & Users Module"]
        TX["Transactions & Simulator"]
        RISK["Explainable Rule Engine\n(0-100 Causal Scoring)"]
        ML["Isolation Forest ML\n(Scikit-learn Supplementary Signal)"]
        ALERT["Fraud Alerts & Investigation"]
        ANALYTICS["Risk Analytics & Reporting"]
        AUDIT["Append-Only Audit Trail"]
    end
    API --> Backend
    Backend -->|SQLAlchemy 2.0 ORM| DB[("PostgreSQL (Neon)\n/ SQLite Fallback")]
```

## 3. Backend Module Separation

- **`app/api/v1/`**: Versioned HTTP endpoints (`auth`, `users`, `customers`, `transactions`, `alerts`, `analytics`, `audit_logs`, `risk_rules`), request/response validation, and RBAC dependencies.
- **`app/schemas/`**: Strict Pydantic v2 schemas separating external API contracts from database ORM models.
- **`app/services/`**: Domain business logic:
  - `risk_engine.py`: Pure, zero-leakage causal rule evaluation engine (0–100 score, risk level classification, factor evidence).
  - `ml_engine.py`: Chronological Isolation Forest training, joblib persistence, and real-time anomaly scoring.
  - `transaction_service.py`, `alert_service.py`, `customer_service.py`, `analytics_service.py`, `audit_service.py`, `report_service.py`.
- **`app/models/`**: Normalized SQLAlchemy 2.0 ORM models using `Numeric(14, 2)` for currency amounts and UTC `DateTime(timezone=True)` timestamps.
- **`app/core/`**: Configuration (`pydantic-settings`), database session lifecycle, Argon2id + JWT security, rate limiting, and server-side RBAC dependencies.

## 4. Data Flow During Transaction Simulation

1. An authorized user (`analyst` or `admin`) submits a simulated transaction to `POST /api/v1/transactions/simulate`.
2. FastAPI validates input bounds and checks rate limits + demo simulation caps.
3. `risk_engine` loads strictly prior customer transactions (`occurred_at < tx.occurred_at`) and evaluates all enabled rules.
4. `ml_engine` computes the 11 causal features and produces a supplementary Isolation Forest anomaly score and flag.
5. Within a single database transaction, FinGuard persists the `Transaction`, `RiskAssessment`, `RiskFactor` rows, auto-creates a `FraudAlert` if `risk_score >= alert_threshold`, and writes `AuditLog` entries.
