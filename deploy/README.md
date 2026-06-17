# Backend Deployment

This project serves the React frontend separately from the FastAPI YOLO backend. Deploy the backend on a CPU Linux server and point the Netlify frontend to the public API URL.

For Windows Server deployment, use `deploy/windows/README.md` instead of the Docker steps below.

If Caddy is not available from the server package repository, use `deploy/nginx-zhijian.conf` as the Nginx fallback. Copy it to `/etc/nginx/sites-available/zhijian`, symlink it into `/etc/nginx/sites-enabled/`, then run `nginx -t && systemctl reload nginx`.

## Server requirements

- Ubuntu 22.04 or 24.04
- 2 vCPU, 4 GB RAM, 20 GB disk minimum
- Public ports 80 and 443 open
- Docker and Docker Compose installed
- A DNS record such as `api.your-domain.com` pointing to the server IP

## Configure backend environment

Copy the example file and set the production frontend origin:

```bash
cp .env.backend.example .env.backend
```

Use a comma-separated list for multiple frontend origins:

```bash
ALLOWED_ORIGINS=https://your-netlify-site.netlify.app
MAX_UPLOAD_BYTES=10485760
```

Do not set `ALLOWED_ORIGINS=*` in production.

## Start the API

Build and start the FastAPI container:

```bash
docker compose up -d --build
```

Check that the model loaded:

```bash
curl -fsS http://127.0.0.1:8000/health
```

The response must include `"modelLoaded":true`.

## Configure HTTPS reverse proxy

Install Caddy, then copy `deploy/Caddyfile` to `/etc/caddy/Caddyfile` and replace `api.your-domain.com` with the real API domain:

```bash
sudo cp deploy/Caddyfile /etc/caddy/Caddyfile
sudo caddy fmt --overwrite /etc/caddy/Caddyfile
sudo systemctl reload caddy
```

Verify the public health endpoint:

```bash
curl -fsS https://api.your-domain.com/health
```

## Configure Netlify frontend

Set this Netlify environment variable before building:

```bash
VITE_API_BASE_URL=https://api.your-domain.com
```

Then redeploy the frontend. The existing `netlify.toml` already publishes `dist`.

## Validation checklist

- `npm run build` succeeds locally.
- `GET https://api.your-domain.com/health` returns `modelLoaded: true`.
- `POST https://api.your-domain.com/api/detect` accepts an image and returns detections.
- A phone on mobile data can open the Netlify URL, grant camera permission, and complete a detection.
- Uploads over `MAX_UPLOAD_BYTES` return HTTP 413 instead of exhausting server memory.

## Rollback

Keep the last working image tag before deploying a new version:

```bash
docker tag zhijian-yolo-api:latest zhijian-yolo-api:rollback
docker compose up -d --build
```

If the new version fails, update `docker-compose.yml` to use `zhijian-yolo-api:rollback` or retag it as `latest`, then restart:

```bash
docker tag zhijian-yolo-api:rollback zhijian-yolo-api:latest
docker compose up -d
```
