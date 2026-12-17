# 🚀 Deploying FitNova (GitHub → Render)

## 1. Push to GitHub
```bash
cd fitnova
./scripts/publish_to_github.sh https://github.com/<your-username>/fitnova.git
# or manually: git init -b main && git add . && git commit -m "FitNova" && git remote add origin <url> && git push -u origin main
```
GitHub Actions (`.github/workflows/ci-cd.yml`) now runs automatically:
1. **test** – pytest on Python 3.11 and 3.12
2. **docker** – builds the image; on `main` pushes it to `ghcr.io/<you>/fitnova`
3. **deploy-render** – triggers a Render deploy (optional hook)

## 2. Deploy on Render (Blueprint – easiest)
1. Go to <https://dashboard.render.com> → **New → Blueprint** → connect your GitHub repo.
2. Render reads `render.yaml`, creates the web service, generates `SECRET_KEY`, and uses `/healthz` as the health check.
3. `autoDeployTrigger: checksPass` means Render deploys **only after your GitHub Actions tests pass**.
4. Open the `https://fitnova-xxxx.onrender.com` URL once the deploy is live.

### Optional: deploy hook instead of auto-deploy
Render service → **Settings → Deploy Hook** → copy URL → GitHub repo → **Settings → Secrets and variables → Actions → New secret** named `RENDER_DEPLOY_HOOK`.

### ⚠️ Data persistence
Render's **free** plan has an ephemeral disk: the SQLite file resets on each deploy/restart.
For permanent data use a paid plan with a disk (see the commented block in `render.yaml`) and set `DATABASE_PATH=/var/data/fitnova.db`.

## 3. Docker (anywhere)
```bash
docker build -t fitnova .
docker run -p 8000:8000 -e SECRET_KEY=$(openssl rand -hex 32) -v fitnova-data:/app/instance fitnova
# or from GHCR after CI:  docker run -p 8000:8000 ghcr.io/<you>/fitnova:latest
```

## 4. Environment variables
| Variable | Purpose | Default |
|---|---|---|
| `SECRET_KEY` | Session signing (required in production) | dev key |
| `DATABASE_PATH` | SQLite file location | `instance/fitnova.db` |
| `SESSION_COOKIE_SECURE` | `1` = HTTPS-only cookies | off |

## 5. Real photos for backgrounds (optional)
The app ships with generated SVG gym scenes. To use your own photos, drop files into `fitnova/static/img/photos/`:
`hero.jpg` (landing), `auth.jpg` (login/signup side panel), `banner.jpg` (page banners). They appear automatically on top of the SVG fallback. Use photos you own or that have a free licence (e.g. Unsplash/Pexels).

## 6. Regenerating illustrations
Edit poses in `fitnova/services/exercise_data.py` then run `python scripts/generate_assets.py`.
