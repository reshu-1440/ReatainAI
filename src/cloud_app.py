"""Combined single-service cloud ASGI entrypoint for free-tier hosting (Render).

Serves both /api/v1/* and /bff/* inside one lightweight FastAPI process so free
512 MB tiers avoid running two separate sleeping containers while still keeping
API keys strictly server-side.
"""

from __future__ import annotations

import os
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from src.api.config import Settings
from src.api.main import create_app
from src.bff.main import register_bff_routes


def create_cloud_app(custom_settings: Settings | None = None) -> FastAPI:
    """Create combined API + BFF FastAPI app with CORS for external static frontend."""
    cloud_app = create_app(custom_settings=custom_settings)
    allowed_origins = [
        o.strip()
        for o in os.getenv("CORS_ALLOW_ORIGINS", "*").split(",")
        if o.strip()
    ]
    cloud_app.add_middleware(
        CORSMiddleware,
        allow_origins=allowed_origins,
        allow_credentials=False,
        allow_methods=["GET", "POST", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=["Content-Type", "Authorization", "X-API-Key", "X-Admin-Key"],
    )

    settings = cloud_app.state.settings
    register_bff_routes(
        target_app=cloud_app,
        admin_key=settings.admin_key,
        env=settings.env,
        asgi_app=cloud_app,
    )
    return cloud_app


app = create_cloud_app()
