# Windows Server Deployment

Use this path when the backend runs on Windows Server instead of Linux Docker.

## 1. Copy project files

Place the project on the server, for example:

```powershell
C:\zhijian-energy-inspection
```

The folder must include:

- `backend\`
- `best.pt`
- `deploy\windows\`
- `.env.backend.example`

## 2. Configure backend environment

Copy and edit the backend environment file:

```powershell
Copy-Item .env.backend.example .env.backend
notepad .env.backend
```

Set the real frontend URL:

```text
ALLOWED_ORIGINS=https://your-netlify-site.netlify.app
MAX_UPLOAD_BYTES=10485760
```

## 3. Install and start the FastAPI backend

Run PowerShell as Administrator:

```powershell
Set-ExecutionPolicy -Scope Process Bypass
.\deploy\windows\install-api-task.ps1
```

Check local health:

```powershell
curl.exe http://127.0.0.1:8000/health
```

The response must include:

```json
"modelLoaded": true
```

## 4. Open Windows Firewall

```powershell
.\deploy\windows\open-firewall.ps1
```

Also confirm the Alibaba Cloud security group allows inbound TCP `80` and `443`.

## 5. Configure HTTPS with Caddy

Point DNS for `api.your-domain.com` to the ECS public IP first.

Then run PowerShell as Administrator:

```powershell
.\deploy\windows\install-caddy.ps1 -ApiDomain api.your-domain.com
```

Check public health:

```powershell
curl.exe https://api.your-domain.com/health
```

## 6. Configure Netlify

Set this environment variable in Netlify:

```text
VITE_API_BASE_URL=https://api.your-domain.com
```

Redeploy the frontend after setting it.

## Operations

Restart backend:

```powershell
Restart-ScheduledTask -TaskName ZhijianYoloApi
```

View backend task state:

```powershell
Get-ScheduledTask -TaskName ZhijianYoloApi
```

Restart Caddy:

```powershell
Restart-Service caddy
```
