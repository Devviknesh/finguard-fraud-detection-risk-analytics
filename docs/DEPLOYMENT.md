# FinGuard — Deployment Guide (Free-Tier Cloud Stack)

## 1. Selected Free-Tier Stack & Verified Limits

- **Database — Neon (Serverless PostgreSQL Free Tier):** 1 GB storage, 100 CU-hours/month, automatic scale-to-zero after 5 minutes of inactivity, **no 30-day database expiration** (unlike Render's free Postgres).
- **Backend — Render (Free Web Service):** 750 free instance-hours/month, 512 MB RAM. Spins down after 15 minutes of inactivity (~50-second cold start on the next request).
- **Frontend — Vercel (Hobby Free Plan):** 100 GB bandwidth/month, automatic GitHub CI/CD previews, SPA rewrite routing via `frontend/vercel.json`.
- **CI — GitHub Actions:** Automated Ruff lint, Alembic migration, Pytest suite, TypeScript typecheck, Vitest, and Vite production build on every push/PR (`.github/workflows/ci.yml`).

## 2. Step-by-Step Cloud Deployment

### Step 1: Provision PostgreSQL on Neon
1. Sign in to [Neon](https://neon.tech) and create a new project (`finguard-prod`).
2. Copy the pooled or direct PostgreSQL connection string (`postgresql://USER:PASSWORD@HOST/neondb?sslmode=require`).

### Step 2: Deploy FastAPI Backend on Render
1. Push this repository to GitHub (`finguard-fraud-detection-risk-analytics`).
2. In [Render](https://render.com), click **New + → Blueprint** (uses `render.yaml`) or **New Web Service**:
   - **Root Directory:** `backend`
   - **Build Command:** `pip install -r requirements.txt`
   - **Start Command:** `alembic upgrade head && python scripts/seed_db.py && uvicorn app.main:app --host 0.0.0.0 --port $PORT`
   - **Health Check Path:** `/health`
3. Set environment variables on Render:
   - `DATABASE_URL`: Neon PostgreSQL URI
   - `JWT_SECRET_KEY`: Random 64-character secret
   - `CORS_ORIGINS`: `https://<your-vercel-domain>.vercel.app`
   - `COOKIE_SECURE`: `true`
   - `COOKIE_SAMESITE`: `none`
   - `ENVIRONMENT`: `production`
   - `ALLOW_PUBLIC_DEMO_LOGIN`: `true`
   - `SEED_DEFAULT_ADMIN_PASSWORD`, `DEMO_ANALYST_PASSWORD`, `DEMO_AUDITOR_PASSWORD`, `DEMO_ADMIN_PASSWORD`: strong custom values

### Step 3: Deploy React Frontend on Vercel
1. In [Vercel](https://vercel.com), import the GitHub repository and set **Root Directory** to `frontend`.
2. Framework Preset: **Vite** (`npm run build`, output `dist`).
3. Add environment variable:
   - `VITE_API_BASE_URL`: `https://<your-render-service>.onrender.com/api/v1`
4. Deploy and copy the resulting `https://*.vercel.app` URL back into Render's `CORS_ORIGINS`.

## 3. Post-Deployment Verification Checklist

- `GET https://<backend>/health` returns `{"status":"ok"}`.
- `GET https://<backend>/ready` returns `{"status":"ready","database":"connected"}`.
- Open `https://<backend>/docs` to verify Swagger UI.
- Open `https://<frontend>` → test Demo Risk Analyst login → verify KPIs, transaction simulation, alert investigation, auditor read-only checks, and mobile layout.
