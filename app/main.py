"""Koyeb Live Rollout Dashboard -- FastAPI backend."""

from __future__ import annotations

import hashlib
import os
import platform
import socket
import time
from datetime import datetime, timezone
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import FileResponse, JSONResponse

# Change these two constants (or override via Koyeb env vars) during your live rollout demo.
DEFAULT_VERSION = "v2.0.0"
DEFAULT_THEME = "emerald"  # Options in UI: indigo, emerald, amber, rose

START_TIME = time.monotonic()
REQUEST_COUNTER = 0
UNHEALTHY_UNTIL: float = 0.0

STATIC_DIR = Path(__file__).resolve().parent / "static"

app = FastAPI(
    title="Koyeb Live Rollout Dashboard",
    description="Lightweight demo app showcasing Koyeb deployments, secrets, health checks, and zero-downtime rollouts.",
    version=DEFAULT_VERSION,
)


def _get_version() -> str:
    return os.getenv("APP_VERSION", DEFAULT_VERSION)


def _get_theme() -> str:
    return os.getenv("APP_THEME", DEFAULT_THEME)


def _mask_secret(value: str | None) -> dict:
    if not value:
        return {"configured": False, "preview": "Not set (optional)", "length": 0}
    length = len(value)
    if length <= 6:
        preview = "*" * length
    else:
        preview = f"{value[:3]}{'*' * min(8, length - 5)}{value[-2:]}"
    return {"configured": True, "preview": preview, "length": length}


def _is_healthy() -> bool:
    if UNHEALTHY_UNTIL == 0.0:
        return True
    return time.monotonic() >= UNHEALTHY_UNTIL


def _instance_id() -> str:
    cloud_id = os.getenv("RENDER_INSTANCE_ID") or os.getenv("KOYEB_INSTANCE_ID")
    if cloud_id:
        return cloud_id[:16]
    return socket.gethostname()


def _platform_info() -> tuple[str, str, str]:
    """Return (provider_label, region_or_cluster, service_name)."""
    if os.getenv("RENDER"):
        region = os.getenv("RENDER_REGION") or "render-cloud"
        service = os.getenv("RENDER_SERVICE_NAME", "koyeb-rollout-demo")
        return ("Render", region, service)
    if os.getenv("KOYEB_REGION"):
        return ("Koyeb", os.getenv("KOYEB_REGION", "koyeb"), os.getenv("KOYEB_SERVICE_NAME", "web"))
    return ("Local", "local", "web")


@app.get("/", include_in_schema=False)
async def index():
    return FileResponse(STATIC_DIR / "index.html")


@app.get("/health")
async def health():
    healthy = _is_healthy()
    payload = {
        "status": "healthy" if healthy else "unhealthy",
        "version": _get_version(),
        "instance_id": _instance_id(),
        "region": os.getenv("KOYEB_REGION", "local"),
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
    }
    return JSONResponse(status_code=200 if healthy else 503, content=payload)


@app.post("/api/health/toggle")
async def toggle_health(unhealthy_seconds: int = 30):
    """Toggle simulated unhealthy state for testing Koyeb health checks (auto-recovers)."""
    global UNHEALTHY_UNTIL
    bounded = max(5, min(unhealthy_seconds, 120))
    if _is_healthy():
        UNHEALTHY_UNTIL = time.monotonic() + bounded
        return {
            "healthy": False,
            "auto_recovers_in_seconds": bounded,
            "message": f"/health will return HTTP 503 for {bounded}s unless restored earlier.",
        }
    UNHEALTHY_UNTIL = 0.0
    return {"healthy": True, "auto_recovers_in_seconds": 0, "message": "/health restored to HTTP 200."}


@app.get("/api/info")
async def info():
    global REQUEST_COUNTER
    REQUEST_COUNTER += 1

    uptime = round(time.monotonic() - START_TIME, 1)
    secret_val = os.getenv("DEMO_API_SECRET")
    provider, region, service_name = _platform_info()
    git_commit = (os.getenv("RENDER_GIT_COMMIT") or "")[:7] or "local"

    return {
        "provider": provider,
        "app_name": os.getenv("KOYEB_APP_NAME") or os.getenv("RENDER_SERVICE_NAME") or "koyeb-rollout-demo",
        "service_name": service_name,
        "version": _get_version(),
        "theme": _get_theme(),
        "environment": os.getenv("DEMO_ENV", "production" if (os.getenv("RENDER") or os.getenv("KOYEB_REGION")) else "local"),
        "region": region,
        "instance_id": _instance_id(),
        "git_commit": git_commit,
        "hostname": socket.gethostname(),
        "uptime_seconds": uptime,
        "request_count": REQUEST_COUNTER,
        "healthy": _is_healthy(),
        "python_version": platform.python_version(),
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "secret_status": _mask_secret(secret_val),
        "deployment_note": os.getenv(
            "DEPLOYMENT_NOTE",
            f"Deployed from GitHub via {provider}" if provider != "Local" else "Running locally (Docker/Render-ready)",
        ),
    }


@app.post("/api/stress")
async def stress(duration_ms: int = 600):
    """Run a bounded CPU workload so Koyeb dashboard CPU & latency graphs react visibly."""
    bounded_ms = max(50, min(duration_ms, 2500))
    start = time.perf_counter()
    iterations = 0
    digest = b"koyeb-demo"
    while (time.perf_counter() - start) * 1000 < bounded_ms:
        digest = hashlib.sha256(digest).digest()
        iterations += 1
    elapsed_ms = round((time.perf_counter() - start) * 1000, 1)
    return {
        "status": "completed",
        "elapsed_ms": elapsed_ms,
        "iterations": iterations,
        "instance_id": _instance_id(),
        "region": os.getenv("KOYEB_REGION", "local"),
    }


@app.get("/api/headers")
async def inspect_headers(request: Request):
    """Return safe reverse-proxy & edge routing headers (omits auth/cookie headers)."""
    hidden = {"authorization", "cookie", "set-cookie", "x-api-key"}
    filtered = {
        k: ("<redacted>" if k.lower() in hidden else v)
        for k, v in request.headers.items()
    }
    return {
        "client_host": request.client.host if request.client else "unknown",
        "url_scheme": request.url.scheme,
        "headers": filtered,
    }
