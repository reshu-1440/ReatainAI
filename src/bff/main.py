"""Server-side BFF (Backend-for-Frontend) for RetainAI React UI.

Keeps client X-API-Key strictly on the server side so browser JavaScript
never sees or stores any API secret.
"""

from __future__ import annotations

import os
from typing import Any, Dict

import httpx
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Query, Request, status
from fastapi.responses import JSONResponse


load_dotenv()


def register_bff_routes(
    target_app: FastAPI,
    api_base_url: str | None = None,
    client_api_key: str | None = None,
    admin_key: str | None = None,
    env: str | None = None,
    asgi_app: FastAPI | None = None,
) -> None:
    """Register /bff/* routes onto target_app (standalone BFF or combined cloud app)."""
    resolved_env = (env or os.getenv("RETAINAI_ENV", "development")).lower()
    resolved_api_base = (
        api_base_url or os.getenv("RETAINAI_API_BASE_URL", "http://127.0.0.1:8000")
    ).rstrip("/")
    resolved_client_key = client_api_key or os.getenv("RETAINAI_UI_API_KEY", "")
    resolved_admin_key = admin_key or os.getenv("RETAINAI_ADMIN_KEY", "")

    if resolved_env != "production" and not resolved_admin_key:
        resolved_admin_key = "dev-only-admin-key-do-not-use-in-prod"

    target_app.state.client_api_key = resolved_client_key

    def make_client(timeout: float) -> httpx.AsyncClient:
        if asgi_app is not None:
            return httpx.AsyncClient(
                transport=httpx.ASGITransport(app=asgi_app),
                base_url="http://retainai.internal",
                timeout=timeout,
            )
        return httpx.AsyncClient(timeout=timeout)

    def api_url(path: str) -> str:
        if asgi_app is not None:
            return path
        return f"{resolved_api_base}{path}"

    async def ensure_client_key() -> str:
        """Return configured server-side API key, or provision one using server admin key."""
        if target_app.state.client_api_key:
            return target_app.state.client_api_key

        if not resolved_admin_key:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="BFF client API key is not configured.",
            )

        async with make_client(10.0) as client:
            resp = await client.post(
                api_url("/api/v1/admin/api-keys"),
                headers={"X-Admin-Key": resolved_admin_key},
                json={
                    "client_name": "RetainAI-Web-UI",
                    "contact_email": "ui-bff@retainai.local",
                    "key_label": "ui-bff-key",
                },
            )
            if resp.status_code != 201:
                raise HTTPException(
                    status_code=status.HTTP_502_BAD_GATEWAY,
                    detail="Failed to provision UI API key.",
                )
            target_app.state.client_api_key = resp.json()["raw_api_key"]
            return target_app.state.client_api_key

    @target_app.get("/bff/health", tags=["BFF"])
    async def proxy_health() -> JSONResponse:
        try:
            async with make_client(5.0) as client:
                resp = await client.get(api_url("/api/v1/health"))
            return JSONResponse(status_code=resp.status_code, content=resp.json())
        except httpx.RequestError as exc:
            return JSONResponse(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                content={"status": "offline", "detail": f"Backend unreachable: {exc}"},
            )

    @target_app.post("/bff/predictions", tags=["BFF"])
    async def proxy_predict(request: Request) -> JSONResponse:
        body: Dict[str, Any] = await request.json()
        api_key = await ensure_client_key()
        try:
            async with make_client(15.0) as client:
                resp = await client.post(
                    api_url("/api/v1/predictions"),
                    headers={"X-API-Key": api_key},
                    json=body,
                )
            return JSONResponse(status_code=resp.status_code, content=resp.json())
        except httpx.RequestError as exc:
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail=f"Backend prediction call failed: {exc}",
            ) from exc

    @target_app.get("/bff/predictions", tags=["BFF"])
    async def proxy_history(
        limit: int = Query(default=25, ge=1, le=100),
        offset: int = Query(default=0, ge=0),
    ) -> JSONResponse:
        api_key = await ensure_client_key()
        try:
            async with make_client(10.0) as client:
                resp = await client.get(
                    api_url("/api/v1/predictions"),
                    headers={"X-API-Key": api_key},
                    params={"limit": limit, "offset": offset},
                )
            return JSONResponse(status_code=resp.status_code, content=resp.json())
        except httpx.RequestError as exc:
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail=f"Backend history call failed: {exc}",
            ) from exc

    @target_app.api_route(
        "/bff/admin/{subpath:path}",
        methods=["GET", "POST", "PATCH", "DELETE"],
        tags=["BFF"],
    )
    async def proxy_admin(subpath: str, request: Request) -> JSONResponse:
        """Pass-through admin proxy forwarding caller-supplied admin credentials cleanly."""
        admin_header = request.headers.get("X-Admin-Key")
        if not admin_header:
            auth_header = request.headers.get("Authorization", "")
            if auth_header.lower().startswith("bearer "):
                admin_header = auth_header[7:].strip()
        headers = {"X-Admin-Key": admin_header} if admin_header else {}
        raw_body = await request.body()
        json_body = await request.json() if raw_body else None

        try:
            async with make_client(15.0) as client:
                resp = await client.request(
                    method=request.method,
                    url=api_url(f"/api/v1/admin/{subpath}"),
                    headers=headers,
                    params=dict(request.query_params),
                    json=json_body,
                )
            return JSONResponse(status_code=resp.status_code, content=resp.json())
        except httpx.RequestError as exc:
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail=f"Backend admin request failed: {exc}",
            ) from exc


def create_bff_app(
    api_base_url: str | None = None,
    client_api_key: str | None = None,
    admin_key: str | None = None,
    env: str | None = None,
) -> FastAPI:
    """Create the standalone BFF proxy app forwarding /bff/* requests to FastAPI /api/v1/*."""
    bff = FastAPI(title="RetainAI Frontend BFF", version="1.0.0")
    register_bff_routes(
        target_app=bff,
        api_base_url=api_base_url,
        client_api_key=client_api_key,
        admin_key=admin_key,
        env=env,
    )
    return bff


app = create_bff_app()
