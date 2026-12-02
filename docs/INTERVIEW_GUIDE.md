# FinGuard — Digital Risk Consulting & Technical Interview Guide

## 1. 30-Second Introduction

> "I built **FinGuard**, a full-stack banking transaction fraud detection and digital risk analytics prototype using FastAPI, React, TypeScript, PostgreSQL, and Scikit-learn. It evaluates 10,600+ synthetic Indian banking transactions across channels like UPI, IMPS, and cards using an explainable 0–100 rule-based engine paired with an unsupervised Isolation Forest model, complete with a live transaction simulator, fraud alert investigation workflow, server-side RBAC, and an append-only audit trail."

## 2. Two-Minute Project Explanation

> "In financial risk consulting, automated fraud detection systems often fail either because they are black boxes that auditors cannot explain, or because they lack proper internal controls like segregation of duties and audit trails. I designed **FinGuard** to solve both challenges in a realistic, interview-ready prototype.
>
> On the backend, FinGuard runs a modular FastAPI REST API backed by SQLAlchemy, Alembic, and PostgreSQL (with SQLite for local fallback). Every transaction is evaluated strictly chronologically against prior customer history—preventing future-data leakage—across eight configurable heuristic rules such as spend deviation, velocity bursts, unfamiliar devices/locations, late-night IST activity, repeated failed attempts, high-risk merchant categories, and geographically implausible travel. Each flagged transaction generates structured, human-readable factor evidence and automatically opens a Fraud Alert when it exceeds the configurable threshold.
>
> Alongside the rules, a Scikit-learn Isolation Forest trained chronologically on 11 causal behavioural features acts as a supplementary anomaly signal, catching subtle outliers without needing large volumes of labelled real-world fraud data.
>
> On the governance side, FinGuard enforces server-side RBAC across three roles—Administrator, Risk Analyst, and read-only Auditor—logs security and investigation events in an append-only audit trail, and separates demo privileges so reviewers can explore safely without modifying global configuration."

## 3. 26 Technical & Digital Risk Consulting Questions & Answers

### Architecture & Engineering
1. **Why was this project built?**
   To demonstrate end-to-end engineering capability combined with practical digital risk management controls: detective monitoring, preventive RBAC, corrective investigations, model governance, and auditability.
2. **What business problem does FinGuard solve?**
   Banks must detect anomalous transactions across high-velocity channels (like UPI and IMPS) without overwhelming fraud operations with false positives or deploying unexplainable black-box models that fail internal audit scrutiny.
3. **How does the application work end-to-end?**
   Users authenticate via Argon2id + short-lived JWTs; the React SPA queries `/api/v1` endpoints for KPIs, transactions, customer profiles, alerts, and ML metrics; simulated or seeded transactions pass through the causal rule engine and Isolation Forest, storing risk assessments, factor evidence, alerts, and audit logs in PostgreSQL/SQLite.
4. **Why was FastAPI selected over Flask or Django?**
   FastAPI provides native Pydantic v2 request/response validation, automatic OpenAPI/Swagger documentation (`/docs`), clean dependency injection for server-side RBAC, and high performance with Python's ML/data stack (Pandas, NumPy, Scikit-learn).
5. **Why was PostgreSQL selected?**
   PostgreSQL offers strict relational integrity (foreign keys, unique constraints), exact `NUMERIC(14,2)` decimal precision for financial amounts, timezone-aware UTC timestamps, and reliable indexing—with Neon providing a free serverless cloud host.
6. **Why choose a modular monolith instead of microservices?**
   A modular monolith avoids premature operational overhead (service discovery, Kafka, distributed transactions) while keeping clear domain boundaries (`auth`, `risk_engine`, `ml_engine`, `alerts`, `audit`, `analytics`), making it easy to maintain and explain.
7. **Why use `NUMERIC(14, 2)` instead of `FLOAT` for currency?**
   Binary floating-point numbers introduce representation errors (e.g., `0.1 + 0.2 != 0.3`). Fixed-point `NUMERIC` preserves exact paisa/rupee precision.
8. **How are timestamps handled across backend and frontend?**
   All timestamps are stored in UTC (`DateTime(timezone=True)`) in the database and formatted to IST (`Asia/Kolkata`, UTC+5:30) in the UI and CSV exports.

### Risk Scoring & Machine Learning
9. **How are FinGuard risk scores calculated?**
   Each transaction is evaluated against 8 configurable rules (weights +10 to +25) using only prior customer transactions (`occurred_at < tx.occurred_at`). Points are summed and capped at 100, mapped to Low (0–29), Medium (30–59), High (60–79), and Critical (80–100).
10. **Is the 0–100 score a probability of fraud?**
    No. It is explicitly documented as a **heuristic risk indicator** used to prioritize investigation queues, not a calibrated probability.
11. **Why is rule-based detection explainable?**
    Every point in the total score traces directly to a named rule, its weight, and the exact quantitative evidence observed at transaction time (e.g., "Amount ₹85,000 is 5.2× prior average ₹16,300: +25").
12. **How does the engine handle new customers with little or no history?**
    Fallback logic applies conservative thresholds (e.g., ≥ ₹50,000 for `HIGH_AMOUNT_DEVIATION`, home city baseline for `UNFAMILIAR_LOCATION`, and skipping device/category novelty penalties until baseline history exists).
13. **How do you prevent future-data leakage?**
    Both batch seeding and live simulation filter history strictly by `occurred_at < tx.occurred_at`, and ML training uses a chronological 70/30 split rather than a random shuffle.
14. **How does Isolation Forest work?**
    It builds an ensemble of random decision trees that recursively partition feature space. Anomalies, being few and isolated in sparse regions, require fewer splits (shorter average path length from root to leaf), yielding a lower decision function score.
15. **Why is Isolation Forest suitable for banking fraud prototyping?**
    Confirmed fraud labels in banking arrive weeks late via chargebacks and are severely imbalanced. Unsupervised anomaly detection identifies unusual behaviour without requiring extensive labelled fraud datasets.
16. **Why keep Isolation Forest as a supplementary signal rather than the primary score?**
    Tree-based anomaly scores lack simple, regulator-friendly additive point explanations. Using rules as the primary score and ML as a supplementary triage badge preserves explainability while improving anomaly recall (75.56% vs 58.89% on our synthetic test split).
17. **What do false positives and false negatives mean in fraud monitoring?**
    A **False Positive (FP)** flags a legitimate transaction—creating customer friction and analyst workload. A **False Negative (FN)** misses an actual fraud case—creating direct financial loss exposure.
18. **How is model effectiveness evaluated in FinGuard?**
    Using a held-out chronological test split (3,182 transactions) measuring Precision, Recall (Fraud Detection Rate), F1 Score, False Positive Rate (FPR), and the full 2×2 Confusion Matrix (`TP`, `FP`, `TN`, `FN`).

### Digital Risk Consulting, Governance & Security
19. **How does FinGuard relate to digital risk consulting?**
    It implements the classic preventive–detective–corrective control lifecycle: RBAC & validation (preventive), rule/ML monitoring (detective), alert triage & resolution (corrective), and audit logs + false-positive metrics (evidence & effectiveness).
20. **How does role-based access control (RBAC) work?**
    Every protected API endpoint uses FastAPI `Depends(require_roles(...))` server-side checks. Even if a user bypasses the React UI, an Auditor calling `PATCH /alerts/{id}/status` or an Analyst calling `GET /audit-logs` receives HTTP `403 Forbidden`.
21. **How is segregation of duties demonstrated?**
    Analysts investigate alerts and simulate transactions, Admins configure rules and manage users, and Auditors inspect transactions, investigations, and audit logs in strictly read-only mode.
22. **Why do audit logs matter in financial risk systems?**
    Audit logs provide non-repudiation evidence of who changed alert statuses, exported sensitive reports, or modified risk thresholds—essential for internal audit and incident forensics.
23. **How are public demo accounts secured against abuse?**
    Demo users carry `is_demo=True`, blocking credential changes, user creation, and global threshold modifications (`403 Forbidden`), while simulations are rate-limited and capped (`MAX_DEMO_SIMULATIONS=250`).
24. **Why store JWTs in JS memory + HttpOnly cookies instead of `localStorage`?**
    Tokens in `localStorage` are vulnerable to theft by any XSS payload. Storing tokens in memory + `HttpOnly` cookie mitigates persistent storage theft while still supporting cross-origin Vercel–Render deployments.
25. **What are FinGuard's main security and compliance limitations?**
    It uses synthetic data only, lacks MFA/SSO, uses single-process in-memory rate limiting rather than Redis, has application-level (not WORM/cryptographic) audit logs, and is not a certified RBI/AML/PCI DSS system.
26. **How would FinGuard scale in a real bank?**
    Replace SQLite/single-node DB with partitioned PostgreSQL + read replicas, move ingestion to streaming event queues (Kafka/Flink) with sub-100ms feature stores (Redis), add graph analytics for mule networks, integrate OIDC+MFA, and enforce maker-checker approvals on rule changes.
