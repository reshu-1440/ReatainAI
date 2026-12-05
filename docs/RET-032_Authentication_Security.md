# RetainAI — API Key Authentication & Security (`RET-032`)

**Document ID:** `RET-032` | **Sprint:** 5 | **Implementation:** `src/api/security.py`, `src/api/main.py` | **Status:** Completed  

## 1. Key Generation & Storage Security

- **Key Generation:** `ret_` + `secrets.token_urlsafe(32)` returned **once** at `POST /api/v1/admin/api-keys`.
- **Storage at Rest:** Raw API keys are **never** stored in the database. Only a `key_prefix` (first 12 chars) and a 64-character `HMAC-SHA256` hex digest (`key_hash`, keyed by `API_KEY_HASH_SECRET`) are persisted.
- **Admin Separation:** `/api/v1/admin/*` endpoints require `X-Admin-Key` verified via `hmac.compare_digest` against `RETAINAI_ADMIN_KEY`, isolated from client prediction keys.
- **Revocation:** `DELETE /api/v1/admin/api-keys/{id}` marks `is_active = False` and records `revoked_at`; verified that subsequent calls with the revoked key immediately return HTTP `401`.
- **Rate Limiting:** `SlidingWindowRateLimiter` tracks per-key request timestamps over a 60-second window and returns HTTP `429` when `RATE_LIMIT_PER_MINUTE` is exceeded.
- **Log Hygiene:** Logs record `method`, `path`, `status`, `client_id`, and `latency_ms`—never API keys or raw customer records.
