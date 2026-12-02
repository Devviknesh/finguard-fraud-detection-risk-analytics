# FinGuard — Security Architecture & Threat Model

## 1. Implemented Security Controls

1. **Password Hashing:** `argon2-cffi` (`PasswordHasher(time_cost=2, memory_cost=65536, parallelism=2)`) with per-user cryptographic salts.
2. **Authentication & Token Strategy:**
   - Short-lived HS256 JWTs (`JWT_ACCESS_TOKEN_EXPIRE_MINUTES=30`).
   - Issued both as an `HttpOnly` cookie (`finguard_access_token`) and returned in memory for SPA `Authorization: Bearer` headers.
   - **Trade-off Documented:** Cross-origin deployments (Vercel frontend `*.vercel.app` + Render backend `*.onrender.com`) often experience third-party `SameSite=None` cookie blocking in privacy-hardened browsers. Keeping the short-lived token in **JavaScript memory** (React state/module variable, **never** `localStorage` or `sessionStorage`) preserves cross-origin reliability while eliminating persistent XSS token theft from `localStorage`. On page reload in same-site setups, `/auth/me` restores the session via the `HttpOnly` cookie.
3. **Server-Side RBAC:** FastAPI `require_roles(...)` dependencies enforce permissions on every protected endpoint (`admin`, `analyst`, `auditor`).
4. **Demo Account Hardening:** Public demo accounts (`is_demo=True`) are blocked by `enforce_non_demo_user` from creating/modifying users, changing passwords, or altering global risk thresholds/weights, and demo simulations are capped (`MAX_DEMO_SIMULATIONS=250`).
5. **Input Validation & Parameterized ORM:** Pydantic v2 schemas validate all payloads; SQLAlchemy 2.0 parameterized queries prevent SQL injection.
6. **Abuse Controls & Security Headers:** Sliding-window rate limiting on `/auth/login`, `/auth/demo-login`, `/transactions/simulate`, `/transactions/export`, and `/alerts/export`. Middleware sets `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy`, `Permissions-Policy`, and `Cache-Control: no-store` on API responses.
7. **Restricted CORS & Secret Hygiene:** Allowed origins configured via `CORS_ORIGINS`; `.env` is gitignored and `.env.example` holds placeholders only.

## 2. Lightweight Threat Model

| Threat Category | Attack Vector | Mitigation in FinGuard | Residual Risk / Limitation |
|---|---|---|---|
| **Authentication Abuse** | Brute-force or credential stuffing against `/auth/login` | Sliding-window rate limit (10 attempts/min/IP+email), Argon2id slow hashing, failed login audit logging | In-memory rate limiter is per-process and resets on container restart; no MFA/CAPTCHA |
| **Unauthorized Access / Privilege Escalation** | Auditor calling `PATCH /alerts/{id}/status` or Analyst calling `GET /audit-logs` directly via API | Server-side `require_roles` dependency returns `403 Forbidden`; UI hiding is strictly secondary | Compromised non-demo admin token could alter rules until 30-min token expiry |
| **Data Leakage** | Sensitive fields (passwords, JWTs) in logs or future-data leakage in ML | Audit service excludes secrets; `risk_engine` enforces `occurred_at < tx.occurred_at`; synthetic data only | No field-level encryption at rest in SQLite fallback |
| **Injection Attacks** | SQL injection via search/filter parameters; CSV formula/XSS | SQLAlchemy parameterized queries; React auto-escaping | Standard CSV export assumes trusted internal analyst spreadsheet tooling |
| **Model & Demo Abuse** | Flooding `/simulate` or relying on heuristic score as fraud certainty | Simulation rate limit (30/min) + demo cap (250); explicit UI & API heuristic disclaimers | Unsupervised Isolation Forest flags statistical outliers (1.39% synthetic FPR) |

## 3. Portfolio vs. Production Banking Distinction

FinGuard is a portfolio prototype—not a production core-banking platform. A production bank deployment would additionally require hardware security modules (HSM) / KMS secret management, enterprise SSO + MFA (OIDC/SAML), distributed Redis rate limiting, cryptographic/WORM audit log storage, PII encryption & masking, and formal independent model validation.
