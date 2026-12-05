# RetainAI — Free Cloud Deployment Guide (Zero Credit Card Required)

This guide deploys RetainAI from your GitHub repository using **100% free tiers with no credit card**:

| Layer | Provider | Free Tier Notes |
|---|---|---|
| **PostgreSQL Database** | **Neon** | Permanent free `1 GB` storage, no card required, scales to zero after 5 min idle |
| **Backend (`api` + `bff`)** | **Render** | Free Python web service (`512 MB` RAM), no card required, spins down after 15 min idle |
| **Frontend (React SPA)** | **Vercel** | Free Hobby static hosting, no card required (`frontend/vercel.json` proxies `/bff/*`) |
| **CI/CD Verification** | **GitHub Actions** | Runs `pytest`, `tsc && vite build`, and `docker compose build + smoke test` on every push |

---

## Step 1: Push Your Code to GitHub
1. Create a new repository on GitHub (e.g., `RetainAI`).
2. Push your local `main` branch:
   ```powershell
   git remote add origin https://github.com/<YOUR_USERNAME>/RetainAI.git
   git push -u origin main
   ```
3. Open the **Actions** tab on GitHub and confirm `RetainAI CI/CD` passes all 3 jobs (`backend-qa`, `frontend-build`, `docker-verify`).

---

## Step 2: Create Free Permanent PostgreSQL on Neon (No Card)
1. Sign up at **neon.tech** using GitHub (no credit card).
2. Create a new project named `retainai`.
3. Click **Connect** and copy your PostgreSQL connection string:
   ```text
   postgresql://neondb_owner:<password>@ep-xxx.aws.neon.tech/neondb?sslmode=require
   ```
4. Change the prefix from `postgresql://` to `postgresql+psycopg2://`:
   ```text
   postgresql+psycopg2://neondb_owner:<password>@ep-xxx.aws.neon.tech/neondb?sslmode=require
   ```

---

## Step 3: Deploy Combined Backend (`src.cloud_app:app`) on Render (No Card)
1. Sign up at **render.com** using GitHub (no credit card).
2. Click **New +** $\rightarrow$ **Blueprint** (or **Web Service**) and select your `RetainAI` repo.
   - Because `render.yaml` is already in the repo, Render automatically fills:
     - **Build Command:** `pip install --no-cache-dir -r requirements-prod.txt`
     - **Start Command:** `alembic upgrade head && uvicorn src.cloud_app:app --host 0.0.0.0 --port $PORT`
     - **Health Check:** `/api/v1/health`
3. When prompted for `DATABASE_URL`, paste your **Neon** `postgresql+psycopg2://...` string.
4. Click **Apply / Deploy** and copy your live Render URL (e.g., `https://retainai-backend.onrender.com`).
5. Copy the auto-generated `RETAINAI_ADMIN_KEY` from Render's **Environment** tab (you will use it to unlock the **Admin Console**!).
6. Verify in your browser: `https://<your-render-url>.onrender.com/api/v1/health` $\rightarrow$ `{"status":"healthy", ...}`. *(First wake after 15m idle takes ~45s.)*

---

## Step 4: Deploy React Frontend on Vercel (No Card)
1. Edit `frontend/vercel.json` and replace `REPLACE_WITH_YOUR_RENDER_URL.onrender.com` with your actual Render domain, then commit & push to `main`.
2. Sign up at **vercel.com** with GitHub (no credit card) $\rightarrow$ **Add New Project** $\rightarrow$ import `RetainAI`.
3. Set **Root Directory** to `frontend` (Framework Preset: `Vite`, Build Command: `npm run build`, Output Directory: `dist`).
4. Click **Deploy**. Open your `https://<app>.vercel.app` URL:
   - **Risk Predictor** & **Prediction History** work immediately (zero secrets in browser JS; `/bff/*` rewrites safely to Render).
   - **Admin Console** unlocks using your `RETAINAI_ADMIN_KEY` from Render!
