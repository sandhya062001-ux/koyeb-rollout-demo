# Koyeb Live Rollout Dashboard

A lightweight FastAPI demo application built to explore **Koyeb** concepts in practice:
- **Git-to-Docker deployment** on Koyeb microVMs
- **Health checks** (`/health`) protecting traffic during rollouts
- **Encrypted Secrets & Environment Variables** (`DEMO_API_SECRET`, `APP_VERSION`, `APP_THEME`)
- **Zero-downtime rolling updates** monitored live from the browser

## Endpoints
| Endpoint | Purpose |
|---|---|
| `GET /` | Live Rollout Dashboard UI |
| `GET /health` | Health check (`200` healthy / `503` when simulated unhealthy) |
| `POST /api/health/toggle` | Toggle simulated unhealthy `/health` (auto-recovers) |
| `GET /api/info` | Runtime metadata, Koyeb region/instance ID, uptime, masked secret status |
| `POST /api/stress` | Safe bounded SHA-256 CPU burst (`50–2500ms`) for metrics observation |
| `GET /api/headers` | Inspect edge reverse-proxy headers forwarded by Koyeb |

## Run Locally
```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

## 3:00 PM Live Demo Runbook (5–7 Minutes)
1. **Open the live Koyeb URL** and walk through the 4 KPI cards (`Version`, `Region`, `Instance ID`, `Uptime`) + the **Secrets** card showing `DEMO_API_SECRET` configured securely without being hardcoded.
2. **Start Live Poll (1s)** inside the *Zero-Downtime Rollout Monitor* card.
3. **Trigger a live rollout:** update `DEFAULT_VERSION` to `"v2.0.0"` and `DEFAULT_THEME` to `"emerald"` in `app/main.py`, then `git commit` + `git push`.
4. **Watch Koyeb console + Dashboard side-by-side:** Koyeb builds the new Docker image, waits for `/health` = `200`, swaps traffic, and the dashboard logs `ROLLOUT DETECTED: v1.0.0 -> v2.0.0` with **0 failed requests**.
5. **Show Metrics & Edge Headers:** click *Trigger 800ms CPU Burst* and *Inspect Headers* (`X-Forwarded-Proto: https`) while showing Koyeb Logs & Metrics.
