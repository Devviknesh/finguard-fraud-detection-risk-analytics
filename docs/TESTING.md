# FinGuard — Testing Guide

## 1. Test Coverage Overview

- **Backend Unit & API Integration (`tests/backend/` — Pytest):**
  - `test_risk_engine.py`: Risk-level boundaries (`0–29`, `30–59`, `60–79`, `80–100`), normal baseline scoring `0`, score cap at `100` when all 8 rules fire, new-customer missing-history fallback, and strict zero future-data leakage verification.
  - `test_api.py`: `/health` and `/ready` probes, invalid credentials (`401`), unauthenticated rejection (`401`), end-to-end simulation (normal & critical implausible-travel), transaction detail & filtering & pagination, alert status update + note creation, server-side RBAC enforcement (`403` for Auditor mutations, `403` for Analyst accessing audit logs/rule edits, `403` for Demo Admin altering thresholds/users, `200` for real Admin), CSV exports (`transactions/export`, `alerts/export`), audit trail completeness, input validation (`422`), and analytics endpoints.
- **Frontend Unit Tests (`frontend/src/__tests__/` — Vitest):**
  - Currency (`INR`) and timezone (`IST`) formatting helpers.
- **Browser End-to-End Tests (`tests/e2e/finguard.spec.ts` — Playwright):**
  - Verifies the complete 14-step user journey across Landing, Login, Dashboard, Transaction Filtering, Transaction Detail, Normal & Critical Simulation, Alert Investigation, Analytics & ML Evaluation, CSV Export, Logout, Auditor Audit-Log Verification, Auditor Read-Only Enforcement, Mobile Responsiveness, and zero browser console errors.

## 2. Running Tests Locally

### Backend (Pytest + Ruff)
```bash
cd finguard-fraud-detection-risk-analytics
backend/.venv/Scripts/pytest.exe tests/backend -v
backend/.venv/Scripts/ruff.exe check backend/app backend/scripts tests/backend
```

### Frontend (TypeScript + Vitest + Vite Build)
```bash
cd finguard-fraud-detection-risk-analytics/frontend
npm run lint
npm test
npm run build
```

### Playwright E2E (Against Running Backend + Built Frontend)
```bash
cd finguard-fraud-detection-risk-analytics/tests/e2e
npx playwright test
```
