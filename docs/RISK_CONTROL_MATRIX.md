# FinGuard — Digital Risk Consulting Alignment & Control Matrix

> **Scope & Educational Disclaimer:** FinGuard is an educational portfolio prototype inspired by enterprise digital risk and financial crime monitoring concepts. It is **not** a certified regulatory compliance product and makes no claim of compliance with RBI, AML, KYC, PCI DSS, GDPR, or ISO 27001.

## 1. Mapping FinGuard Capabilities to Risk Management Concepts

| FinGuard Capability | Control Classification | Digital Risk Management Purpose |
|---|---|---|
| **Transaction Monitoring & Rule Engine** | Detective Control | Continuously inspects transaction streams for anomalous spending, velocity, device, and location indicators. |
| **Authentication & Server-Side RBAC** | Preventive Control | Restricts system entry via Argon2id + JWT and enforces least-privilege API permissions before data mutation. |
| **Segregation of Duties (Admin / Analyst / Auditor)** | Preventive Governance Control | Separates rule configuration (`Admin`), alert investigation (`Analyst`), and independent review (`Auditor`). |
| **Fraud Alert Investigation & Resolution** | Corrective Control | Enables analysts to triage alerts, gather evidence, document decisions, and close confirmed fraud or false positives. |
| **Append-Only Audit Trail** | Accountability & Evidence Mechanism | Captures who performed what action, when (UTC/IST), and before/after state transitions for supervisory review. |
| **0–100 Risk Scoring & Tiering** | Risk-Based Prioritization | Directs finite analyst investigation capacity toward `CRITICAL` and `HIGH` exposures first. |
| **Per-Factor Explanations & Rule Versioning** | Model Governance & Transparency | Ensures every flagged alert has reproducible, human-readable reasoning tied to a versioned rule set. |
| **False-Positive & FPR Tracking** | Control Effectiveness Measure | Quantifies analyst alert fatigue and balances fraud capture against operational investigation cost. |

## 2. Risk & Control Matrix

| Risk ID | Risk Description | Control Objective | Implemented Control | Control Type | Evidence | Residual Risk | Limitations |
|---|---|---|---|---|---|---|---|
| **R-01** | Unauthorized access to sensitive transaction monitoring or investigation workflows | Ensure only authenticated, authorized users access FinGuard APIs | Argon2id password hashing, short-lived JWT + HttpOnly cookie, server-side `require_roles` RBAC dependencies | Preventive | Auth audit logs (`AUTH_LOGIN_SUCCESS`, `AUTH_LOGIN_FAILED`), 401/403 API test assertions | Compromised user credentials if MFA is absent | Single-factor auth in portfolio scope; no external IdP/MFA |
| **R-02** | Privilege abuse / lack of segregation of duties (e.g., an auditor altering alert outcomes or an analyst tampering with audit logs) | Enforce strict role separation between investigation, configuration, and audit review | Server-side role checks blocking Auditors from all write endpoints and Analysts from `/audit-logs` and `/risk-rules` mutations | Preventive | Pytest RBAC integration tests, Playwright E2E role checks | Admin account still holds broad privileges in non-demo mode | Simplified 3-role RBAC without multi-approval maker-checker |
| **R-03** | Public demo abuse (credential tampering, destructive deletes, unbounded data growth) | Keep public portfolio demo safe and isolated | `is_demo` flag blocks credential/rule/user mutations; simulation cap (`MAX_DEMO_SIMULATIONS=250`) and login/export rate limiting | Preventive | `enforce_non_demo_user` HTTP 403 responses, rate limiter sliding window | In-memory rate limiter resets on server restart | Not backed by distributed Redis store in free-tier deployment |
| **R-04** | Undetected high-risk fraudulent transaction patterns (velocity bursts, impossible travel, account takeover) | Detect anomalous transactions promptly with explainable reasoning | 8-rule causal scoring engine (0–100) + automatic `FraudAlert` creation ≥ threshold + Isolation Forest ML signal | Detective | `risk_assessments`, `risk_factors`, `fraud_alerts` tables, chronological evaluation metrics | Novel fraud patterns below rule thresholds or outside feature set | Synthetic dataset; no real-time payment network orchestration or graph analytics |
| **R-05** | Opaque or unexplainable automated risk flags hindering auditability | Provide transparent rationale for every risk decision | Stored `RiskFactor` breakdown (+points & evidence) per assessment, versioned `RiskConfigVersion` | Detective / Governance | Transaction Detail breakdown UI, `risk_factors` records | Heuristic weights require periodic human calibration | Weights are static until updated by an Admin |
| **R-06** | Unresolved or untracked fraud alerts without documented rationale | Ensure timely investigation and verifiable resolution outcomes | Structured alert workflow (`OPEN` → `UNDER_REVIEW` → `CONFIRMED_FRAUD` / `FALSE_POSITIVE` / `RESOLVED`) + notes | Corrective | `fraud_alerts.resolution_reason`, `investigation_notes`, `ALERT_STATUS_UPDATED` audit log | Analyst human error or delayed triage | Simulated investigation without external customer outreach channels |
| **R-07** | Lack of accountability or missing evidence of system/configuration changes | Maintain an inspectable trail of security and risk actions | Append-only `AuditLog` API recording logins, simulations, alert updates, rule edits, and CSV exports | Accountability / Detective | `audit_logs` table searchable by Admin & Auditor | Database administrator with direct DB shell access could alter rows | Application-level append-only only; no cryptographic hash-chaining or WORM storage |
| **R-08** | Future-data leakage distorting fraud detection evaluation | Ensure historical evaluation reflects real-time causal constraints | Strict `occurred_at < tx.occurred_at` filtering in `risk_engine.py` and chronological 70/30 ML train/test split | Governance | Unit test `test_future_transactions_are_excluded_no_leakage` | Synthetic data distribution drift | Synthetic generator uses fixed anchor & seed |

## 3. Conceptual Relationship to Enterprise Risk Domains

- **Fraud Monitoring:** Identifies account takeover, velocity spikes, and anomalous spend before losses compound.
- **Operational Risk:** Tracks internal control execution, false-positive operational workload, and rule change governance.
- **Financial Crime Risk (Conceptual):** Demonstrates foundational red-flag monitoring concepts (unusual cross-border/high-risk category transfers, rapid structuring/probing followed by large transfers, auditability).
