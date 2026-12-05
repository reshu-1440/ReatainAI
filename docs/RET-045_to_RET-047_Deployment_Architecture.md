# RetainAI — Containerization & Deployment Architecture (`RET-045` to `RET-047`)

**Document IDs:** `RET-045`, `RET-046`, `RET-047` | **Sprint:** 8 | **Status:** Packaged & Config Validated (Live Daemon/Cloud Execution Pending User Environment)  

---

## 1. Containerized Architecture (`docker-compose.yml`)

| Service | Image / Dockerfile | Port | Responsibility |
|---|---|---|---|
| `postgres` | `postgres:16-alpine` | `5432` | Persistent relational storage (`clients`, `api_keys`, `model_versions`, `prediction_records`, `api_usage_logs`) |
| `api` | `Dockerfile.api` | `8000` | Runs `alembic upgrade head` + FastAPI ML serving, auth, metrics & drift endpoints |
| `bff` | `Dockerfile.bff` | `8001` | Server-side BFF injecting `X-API-Key` so browser JS holds zero secrets |
| `frontend` | `frontend/Dockerfile` | `3000:80` | Multi-stage React build served via Nginx + reverse-proxy `/bff/` $\rightarrow$ `http://bff:8001/bff/` |

**Security Controls Verified:**
- `.dockerignore` blocks `.env`, `.git`, `.venv`, `artifacts/*.db`, `mlruns`, and `node_modules` from entering container build contexts.
- `Dockerfile.api` and `Dockerfile.bff` run as non-root user `retainai`.
- Secrets (`API_KEY_HASH_SECRET`, `RETAINAI_ADMIN_KEY`, `POSTGRES_PASSWORD`) are injected exclusively via runtime environment variables.

---

## 2. Cloud Hosting Options & Rollback Strategy (`RET-046`)

| Option | Pros | Cons | Recommendation |
|---|---|---|---|
| **Render / Railway / Fly.io (Managed Containers + Managed Postgres)** | Built-in HTTPS, zero-downtime rolling deploys, easy env vars | Less VPC customization | **Recommended for v1** |
| **AWS ECS Fargate + RDS PostgreSQL** | Enterprise IAM, private subnets, autoscaling | Higher setup & cost | Future enterprise scale |
| **Single Cloud VM + Docker Compose + Caddy/Nginx TLS** | Simple low-cost lift-and-shift | Manual OS patching & backups | Suitable for staging/demo |

- **Rollback Strategy:** Tag Docker images by Git SHA + model version (`retainai-api:1.0.0-<sha>`). Retain prior container image tags and ensure Alembic migrations remain backward-compatible (`expand/contract`) so rolling back to the previous image takes `< 2 minutes`.

---

## 3. Verification Status (`RET-045` / `RET-047`)

- **Verified:** `docker compose config --quiet` passed (`True`), `Dockerfile.api` / `Dockerfile.bff` / `frontend/Dockerfile` / `frontend/nginx.conf` / `requirements-prod.txt` / `.dockerignore` created.
- **Pending User Environment:** During Sprint 8 execution, Docker Desktop Linux Engine (`dockerDesktopLinuxEngine`) was stopped on the host and no cloud provider account credentials were configured. Run the following once Docker Desktop is started to verify live containers:
  ```powershell
  docker compose up --build -d
  ```
  Then open `http://localhost:3000`.
