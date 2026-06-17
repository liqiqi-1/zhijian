# AGENTS.md

## Project Overview

This repository is `zhijian-energy-inspection`, a YOLO-based home appliance energy/quality inspection app.

- Frontend: React 19 + TypeScript + Vite, source in `src/`.
- Backend: FastAPI service in `backend/`, wrapping an Ultralytics YOLO model.
- Model artifact: `best.pt` at the project root. Treat it as a required binary artifact.
- Deployment assets: Docker/Caddy/Nginx/Windows deployment scripts under `deploy/`.

## Repository Layout

- `src/App.tsx`: Main React UI and client-side detection workflow.
- `src/main.tsx`: React root and error boundary.
- `src/styles.css`: Global UI styling and responsive layout.
- `backend/main.py`: FastAPI app, CORS setup, `/health`, and `/api/detect`.
- `backend/model_service.py`: YOLO model loading, inference, status/summary generation, annotated image output.
- `backend/requirements.txt`: Python runtime dependencies.
- `vite.config.ts`: Vite dev/preview proxy for `/api` and `/health` to `127.0.0.1:8000`.
- `start-fixed.ps1`: Windows watchdog script that keeps the frontend on port `5173` and backend on port `8000`.
- `start-dev.ps1`: Convenience script that opens separate PowerShell windows for the frontend and backend.
- `Dockerfile` and `docker-compose.yml`: Backend container packaging.
- `netlify.toml`: Frontend build and SPA redirect config.

## Do Not Edit Generated Or Runtime Files

Avoid modifying these unless the user explicitly asks:

- `node_modules/`
- `dist/`
- `.venv/`
- `backend/__pycache__/`
- `*.log`
- `best.pt`

Do not replace or delete `best.pt`; backend startup depends on it.

## Development Commands

Use the existing scripts from `package.json`:

```powershell
npm run dev
npm run dev:watch
npm run build
npm run preview
npm run api
```

Frontend development is fixed to port `5173`:

```powershell
npm run dev
```

Preview is fixed to port `4173`:

```powershell
npm run preview
```

For persistent local full-stack development on Windows, prefer the watchdog script:

```powershell
npm run dev:watch
```

`dev:watch` runs `start-fixed.ps1`, checks every 15 seconds, and restarts services if either port stops listening:

- frontend: `http://127.0.0.1:5173`
- backend: `http://127.0.0.1:8000`

Logs written by the watchdog flow:

- `service-watchdog.log`
- `dev-server.log`
- `api-server.log`

For local full-stack development with visible windows, `start-dev.ps1` starts both:

```powershell
.\start-dev.ps1
```

Backend-only direct command:

```powershell
.\.venv\Scripts\python.exe -m uvicorn backend.main:app --host 0.0.0.0 --port 8000
```

Frontend dev server proxies `/api` and `/health` to the backend, so local frontend code can call relative API paths when `VITE_API_BASE_URL` is unset.

Do not change the local frontend port away from `5173` unless the user explicitly asks. `vite.config.ts` and `package.json` both use `strictPort` so port conflicts fail loudly instead of silently moving to another port.

## Validation

After frontend changes, run:

```powershell
npm run build
```

After backend changes, at minimum run the API and check:

```powershell
curl http://127.0.0.1:8000/health
```

Expected successful model state includes:

```json
{"modelLoaded": true}
```

For detection changes, test `POST /api/detect` with an image upload. The endpoint only accepts `image/*` uploads and enforces `MAX_UPLOAD_BYTES`.

## Frontend Conventions

- Keep React code in TypeScript with `strict` compiler settings.
- Prefer existing component patterns in `src/App.tsx` before introducing new abstractions.
- Use `lucide-react` icons for UI actions.
- Keep UI controls accessible with clear button labels, disabled states, and stable layouts.
- Detection records are stored client-side in IndexedDB using database `zhijian-inspection` and store `records`; legacy localStorage key is `zhijian-detection-records`.
- `SourceType`, `DetectionStatus`, API response types, filtering, and record persistence currently live in `src/App.tsx`; keep type changes synchronized with backend responses.

## Backend Conventions

- Keep FastAPI routes small and push model/inference behavior into `backend/model_service.py`.
- Preserve the `/health` contract because Docker health checks and deployment docs rely on it.
- Preserve the `/api/detect` response shape used by the frontend:
  - `id`
  - `fileName`
  - `createdAt`
  - `status`
  - `confidence`
  - `durationMs`
  - `detections`
  - `summary`
  - `image`
- Do not load the model per request; `model_service` is instantiated once at import time.
- Keep upload validation in `backend/main.py` and image/model validation in `backend/model_service.py`.

## Environment And Deployment

Backend environment:

```text
ALLOWED_ORIGINS=https://your-netlify-site.netlify.app
MAX_UPLOAD_BYTES=10485760
```

Frontend production environment:

```text
VITE_API_BASE_URL=https://api.your-domain.com
```

Production CORS should list exact frontend origins. Do not use `ALLOWED_ORIGINS=*` in production.

Docker Compose binds the API to `127.0.0.1:8000`; expose it publicly through Caddy or Nginx using files in `deploy/`.

## Encoding And Chinese Text

Several current source strings appear to contain mojibake. Before editing Chinese UI copy or backend Chinese summaries:

- Confirm the file is being read and written as UTF-8.
- Do not copy corrupted text into new code.
- If fixing text, update the full affected string intentionally and verify the page renders readable Chinese.
- Keep user-facing Chinese terminology consistent across navigation, status labels, summaries, and tables.

## Editing Guidance

- Keep changes narrowly scoped to the requested behavior.
- Do not refactor unrelated UI, API, deployment, or storage logic while fixing a small issue.
- Preserve existing deployment files unless the task is specifically about deployment.
- Prefer structured browser/API/file APIs over ad hoc string parsing.
- If modifying document files, do not directly overwrite original text; show changes as revisions using purple text color and strikethrough formatting.
