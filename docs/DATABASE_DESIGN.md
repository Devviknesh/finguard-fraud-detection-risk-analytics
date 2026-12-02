# FinGuard — Database Design

## 1. Design Principles

- **Normalized Relational Schema**: Separates identity (`users`), customer profiles (`customers`, `accounts`), financial events (`transactions`), explainable assessments (`risk_assessments`, `risk_factors`, `risk_rules`, `risk_config_versions`), corrective workflows (`fraud_alerts`, `investigation_notes`), and accountability records (`audit_logs`).
- **Financial Precision**: All monetary amounts (`amount`, `balance`, `typical_monthly_income`) use `NUMERIC(14, 2)` rather than binary floating-point types to avoid rounding drift.
- **Timezone Discipline**: All timestamps are stored in **UTC** (`DateTime(timezone=True)`) and formatted to **IST (`Asia/Kolkata`, UTC+5:30)** in the UI and CSV exports.
- **Database Compatibility**: Managed via **Alembic** migrations supporting both **PostgreSQL (Neon)** in production and **SQLite** as a zero-config local fallback.

## 2. Entity-Relationship Diagram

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

    USERS {
        int id PK
        string email UK
        string full_name
        string password_hash
        string role
        bool is_active
        bool is_demo
        datetime created_at
    }
    CUSTOMERS {
        int id PK
        string customer_code UK
        string full_name
        string city
        string segment
        string risk_tier
        numeric typical_monthly_income
    }
    ACCOUNTS {
        int id PK
        string account_number_masked UK
        int customer_id FK
        string account_type
        numeric balance
        string currency
    }
    TRANSACTIONS {
        int id PK
        string transaction_ref UK
        int customer_id FK
        int account_id FK
        numeric amount
        string channel
        string merchant_category
        string city
        string device_id
        string status
        datetime occurred_at
        bool is_simulated
        bool is_synthetic_fraud
    }
    RISK_ASSESSMENTS {
        int id PK
        int transaction_id FK
        int risk_score
        string risk_level
        string rule_version
        bool is_flagged
        float ml_anomaly_score
        bool ml_is_anomaly
    }
    RISK_FACTORS {
        int id PK
        int assessment_id FK
        string rule_code
        string factor_name
        int points
        text evidence
    }
    FRAUD_ALERTS {
        int id PK
        string alert_ref UK
        int transaction_id FK
        int customer_id FK
        int risk_score
        string status
        int assigned_to_user_id FK
    }
    INVESTIGATION_NOTES {
        int id PK
        int alert_id FK
        int author_user_id FK
        text note_text
        datetime created_at
    }
    AUDIT_LOGS {
        int id PK
        int user_id FK
        string action
        string resource_type
        string resource_id
        text previous_value
        text updated_value
        datetime created_at
    }
```

## 3. Indexing & Integrity

- Composite index on `transactions(customer_id, occurred_at)` accelerates causal historical lookups during live transaction simulation.
- Composite index on `transactions(channel, occurred_at)` accelerates analytical aggregations.
- Unique constraints on `transaction_ref`, `alert_ref`, `customer_code`, `account_number_masked`, and `users.email`.
- Note on `is_synthetic_fraud`: Stored on `transactions` exclusively for offline synthetic dataset verification and chronological ML evaluation; never read by `risk_engine.py` or `ml_engine.py` during scoring.
