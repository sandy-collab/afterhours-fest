# Embarko setup for Afterhours

The app source is prepared for Embarko's Python runtime. The remaining platform setup happens in your Embarko workspace after deployment.

## What this project provides

- **Backend:** `main.py` serves the frontend, JSON APIs, `/healthz`, and the scheduled cleanup route. It reads `PORT` and binds to `0.0.0.0`.
- **Database:** SQLite stores user accounts, sessions, events, and RSVPs. It writes beneath `DATA_DIR` on Embarko so the database survives code redeploys. Embarko does not provision a managed Postgres/MySQL database.
- **Scheduled cleanup:** `embarko.json` calls `/tasks/cleanup-expired-events` every five minutes. The cleanup is idempotent and removes registrations for expired events through the database cascade.
- **Build metadata:** `requirements.txt` marks the project as Python; it contains no third-party packages.
- **Environment:** Embarko supplies `PORT` and persistent `DATA_DIR` to the running app. The current app has no third-party API keys or other required secrets; never add secrets to source files or the deployment archive.

## Deployments, versions, and rollback

Use Embarko's deployment prompt from [the deploy guide](https://embarko.ai/guides/deploy-app-without-github) with this project folder. Keep the app after the first deploy so it does not expire. Redeploy future versions using the same app so the URL stays stable. Embarko records builds and provides rollback controls in the app workspace. Rollback restores code, not an earlier copy of the database, so keep your own data backup.

## Hosting, HTTPS, and domains

Embarko hosts the app and issues HTTPS for its default `*.embarko.app` address. No DNS record is needed for that default address.

To use a custom domain, you must own the domain and have a plan that supports custom domains. After the app is live, add the domain in its Embarko **Domain** settings. Embarko will give you the required DNS record; add that record at your registrar/DNS provider, then complete verification. Embarko provisions and renews the HTTPS certificate after verification. The actual domain and DNS record cannot be put in this source because they depend on your domain and account.

## Environment variables

The app uses these runtime values:

| Variable | Purpose | Set by |
|---|---|---|
| `PORT` | HTTP listen port; defaults to `8000` locally | Embarko runtime |
| `DATA_DIR` | Persistent directory for SQLite | Embarko runtime |

No `.env` file is needed. If you later add an integration that needs a key, put it in the app's Embarko **App setup** environment settings, then apply/redeploy. Do not commit or upload `.env` files.

## Current limits

Embarko's image features such as hosting, deployment history, rollback, and default subdomain are platform services and become available when you deploy. This workspace is not connected to an Embarko account, so it cannot select your app name, add a domain you own, verify DNS, or create an Embarko key. The app code is ready for those steps.
