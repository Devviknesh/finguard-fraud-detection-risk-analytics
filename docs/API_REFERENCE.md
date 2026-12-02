# FinGuard — REST API Reference

Base URL: `/api/v1` (Interactive OpenAPI docs at `/docs`, ReDoc at `/redoc`).

## System Health
- `GET /health` — Service liveness probe (`{"status": "ok"}`).
- `GET /ready` — Database readiness probe (`SELECT 1`).

## Authentication (`/api/v1/auth`)
- `POST /api/v1/auth/login` — Email/password login (Argon2id verification, rate-limited 10/min). Issues short-lived JWT + `HttpOnly` cookie.
- `POST /api/v1/auth/demo-login` — Portfolio demo login (`role`: `analyst` | `auditor` | `admin`).
- `POST /api/v1/auth/logout` — Clears session cookie and logs `AUTH_LOGOUT`.
- `GET /api/v1/auth/me` — Returns authenticated user profile.
- `PATCH /api/v1/auth/me/preferences` — Updates UI theme preference (`light` | `dark`).

## Users & RBAC (`/api/v1/users`)
- `GET /api/v1/users` — List registered users (`admin`, `auditor`).
- `POST /api/v1/users` — Create user (non-demo `admin` only).
- `PATCH /api/v1/users/{user_id}` — Update role or active status (non-demo `admin` only).

## Customers (`/api/v1/customers`)
- `GET /api/v1/customers` — Paginated, searchable customer directory (`search`, `risk_tier`, `city`, `segment`).
- `GET /api/v1/customers/{id}` — Basic customer record.
- `GET /api/v1/customers/{id}/risk-profile` — Behavioral profile (average/max spend, known devices, common cities, channels, recent alerts & transactions).

## Transactions (`/api/v1/transactions`)
- `GET /api/v1/transactions` — Searchable, sortable, paginated transaction monitoring list (`search`, `risk_level`, `channel`, `city`, `review_status`, `min_amount`, `max_amount`, `start_date`, `end_date`, `sort_by`, `sort_dir`).
- `GET /api/v1/transactions/export` — CSV export with IST timestamps (rate-limited, audit-logged).
- `POST /api/v1/transactions/simulate` — Evaluates a simulated transaction through the rule engine & Isolation Forest, persists assessment/factors, and creates a `FraudAlert` if `risk_score >= threshold` (`admin`, `analyst` only; `403` for `auditor`).
- `GET /api/v1/transactions/{id}` — Full transaction metadata, risk breakdown, ML score, and related customer transactions.

## Fraud Alerts (`/api/v1/alerts`)
- `GET /api/v1/alerts` — Paginated alert queue (`status`, `risk_level`, `search`).
- `GET /api/v1/alerts/export` — CSV export of fraud alerts and investigation outcomes.
- `GET /api/v1/alerts/{id}` — Alert detail with triggered factors, ML signal, and investigation notes.
- `PATCH /api/v1/alerts/{id}/status` — Update investigation status (`OPEN`, `UNDER_REVIEW`, `CONFIRMED_FRAUD`, `FALSE_POSITIVE`, `RESOLVED`) and `resolution_reason` (`admin`, `analyst` only).
- `POST /api/v1/alerts/{id}/notes` — Append investigation note (`admin`, `analyst` only).

## Analytics (`/api/v1/analytics`)
- `GET /api/v1/analytics/summary` — Executive KPIs (`start_date`, `end_date`, `risk_level`).
- `GET /api/v1/analytics/transactions` — Breakdowns by channel, category, city, top triggered rules, and alert resolutions.
- `GET /api/v1/analytics/risk-distribution` — Counts and INR value by risk tier (`LOW`, `MEDIUM`, `HIGH`, `CRITICAL`).
- `GET /api/v1/analytics/fraud-trends` — Daily IST time series.
- `GET /api/v1/analytics/model-performance` — Real chronological test-split metrics for Isolation Forest and the Rule Engine.

## Administration & Audit (`/api/v1/audit-logs`, `/api/v1/risk-rules`)
- `GET /api/v1/audit-logs` — Searchable append-only audit trail (`admin`, `auditor` only; `403` for `analyst`).
- `GET /api/v1/risk-rules` — List configurable rules and weights.
- `GET /api/v1/risk-rules/config` — Active risk config version and alert threshold.
- `PATCH /api/v1/risk-rules/{id}` — Modify rule weight/status (non-demo `admin` only).
- `PATCH /api/v1/risk-rules/config/threshold` — Version and update global alert threshold (non-demo `admin` only).
