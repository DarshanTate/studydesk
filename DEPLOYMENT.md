# CourseTube free-tier deployment

This version retains local Docker Compose. Use the root `.env` only for local use, and enter cloud secrets directly in the provider dashboards. No cloud deployment has been executed or verified.

## Order
1. Push this project to a private GitHub repository. Never commit `.env` or credential exports. If updating an existing local project, retain your local `.env`, `.git`, and Docker volumes; merge the files rather than deleting the project.
2. Create a Neon Free project, obtain the **direct** (not pooled) connection string. Use `DATABASE_URL` with the `postgresql+asyncpg` driver and `DB_SSL=true`. The backend handles `sslmode` and `channel_binding` URL parameters; the TLS certificate and hostname are verified. A new database starts empty; migrations create tables, not your old courses.
3. Create an Upstash Redis Free database, copy its native Redis TCP URL (`rediss://default:PASSWORD@HOST:6379`), not REST URL/token. Select nearby regions if possible. Do not enable paid upgrades. ARQ polls every 15s by default in the production example; even idle polling consumes commands, so watch quota usage.
4. Render: New > Web Service > connect GitHub > Docker > Free. Root directory `backend`; Dockerfile path `./Dockerfile.render` relative to root directory; leave Docker command blank; health check `/ready`. Enter the values from `.env.production.example` in Render Environment. Generate a new JWT secret. Temporarily set FRONTEND_URL and PUBLIC_API_URL to the intended Vercel production hostname, then correct them after Vercel assigns it. You may leave Google credentials blank until OAuth setup. Render supplies PORT. Deploy.
5. Vercel: import the same GitHub repo; root `frontend`, framework Next.js, default npm install and build commands, Hobby plan for personal noncommercial use. Production environment variables: `BACKEND_URL=https://YOUR-RENDER-SERVICE.onrender.com` (no /api/v1), `NEXT_PUBLIC_JOB_POLLING=true`. Deploy. Copy the stable production Vercel domain (not preview URL). Update Render FRONTEND_URL and PUBLIC_API_URL accordingly, without trailing slash. Redeploy if needed.
6. Google Cloud: Google Auth Platform > Branding (app name Study Desk, support/developer email), Audience (External for personal Gmail; testing and add test users as appropriate), Data Access (openid, email, profile only), Clients > Create Client > Web application. Add the exact redirect URI `https://YOUR-PROJECT.vercel.app/api/v1/auth/google/callback` and optionally `http://localhost:3000/api/v1/auth/google/callback` for local testing. Origins if desired: corresponding origins without paths (not required for the server-side redirect flow). Put client ID and secret in Render only. Redeploy. In local development use the local .env with localhost FRONTEND_URL and PUBLIC_API_URL. Existing password accounts cannot automatically link a Google identity; use original method.

## Modified files
- `backend/Dockerfile.render`, `backend/start_render.py`: migration, single Uvicorn and ARQ processes; termination handling.
- `backend/app/db/base.py`: Neon URL, verified TLS, small pool.
- `backend/app/core/redis_config.py`: native Redis TLS settings.
- `backend/app/workers/worker.py`: configurable polling/concurrency; startup reconciliation flags orphaned jobs without ARQ records for retry, not guaranteed automatic resume.
- `backend/app/main.py`: proxied readiness, no-store, Google configuration and identity handling.
- `frontend/next.config.mjs`: backend rewrite.
- `frontend/app/[[...path]]/page.tsx`: startup status, initial readiness gate, optional polling for generation instead of SSE on Vercel.
- `.env.production.example`: production settings; `.gitignore` and Docker ignore files updated.

## Later testing
- Render `/ready` returns `{ "ok": true }`; logs show migrations, Uvicorn, ARQ startup.
- Vercel `/api/v1/ready` returns same JSON. Login, refresh, logout, Google OAuth state/callback cookies and profile must work on actual stable domain.
- Generate a short public captioned video and check job progress, worker logs, timestamps, quiz, persistence, cache and retries. Test after cold start; inspect RAM, Redis commands, quotas and database compute usage.
- No keep-alive bots. Render may stop jobs when idle/restarting; keep generation page open for demo. Interrupted jobs can wait for ARQ lock expiration; full checkpoint/resume is not implemented. Free limits and provider behavior can change. Cloud IP caption extraction may fail. Do not treat this as production-scale or guaranteed zero cost. Public signup can consume API quotas; use only as a small demo and monitor usage.
