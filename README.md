# Afterhours — college fest app

A mobile-friendly college-event app with a worldwide event board, account-based event posting and RSVP storage. It uses Python's standard library and SQLite.

## Run locally

From this folder, run `python main.py` (or `py main.py`) and open `http://127.0.0.1:8000`. The local SQLite file is `events.sqlite3`. Set `DATA_DIR` in your shell before starting the app if you want the database stored elsewhere. On Embarko, the database is stored below its assigned `DATA_DIR`, which persists across redeploys.

## Run with Docker

Docker Compose starts the app and keeps its SQLite database in a named volume:

```sh
docker compose up --build
```

Open `http://localhost:8000`. To use another host port or data directory, copy `.env.example` to `.env`, change `PORT` or `DATA_DIR`, then run Compose again. The app itself listens on port 8000 inside the container. No `.env` file, API key, or external service is needed to start the main screen. `docker compose down` stops the app; the named volume remains so event and account data is preserved.

The container recipe and Compose service are in [Dockerfile](Dockerfile) and [docker-compose.yml](docker-compose.yml). The app is implemented in its own Python, HTML, CSS, and JavaScript files; it does not require a starter framework or third-party packages.

## Deploy a demo to Render

[![Deploy to Render](https://render.com/images/deploy-to-render-button.svg)](https://render.com/deploy?repo=https://github.com/sandy-collab/afterhours-fest)

The Render Blueprint is in [render.yaml](render.yaml). Review and approve the service in your Render account to create a public `.onrender.com` URL. The free service sleeps after 15 minutes without traffic, and its local SQLite data resets on restart; this is suitable for a prototype demo, not durable data storage.

## Quick edits

- Fest title, descriptions, organizer bio, photo and links: `index.html`.
- Countdown date: `festDate` in `script.js` (include the correct time-zone offset).
- Schedule entries: the `schedule` arrays in `script.js`.
- Colors and layout: `styles.css`.
- Official seed events: `seed_events.json`.

## Backend and data

`main.py` serves the site and its JSON API, reads the hosting-assigned `PORT`, and binds to `0.0.0.0`. It stores users, sessions, events and RSVPs in SQLite. On startup it applies the schema and seeds missing events. Student-submitted events are preserved. The `/healthz` endpoint provides a simple API/database health check.

Embarko supports SQLite files stored under `DATA_DIR`; it does not provision managed Postgres or MySQL. The database file is deliberately excluded from the deployment archive so the app creates and seeds it in the persistent data directory. Keep an independent backup of important event/user data.

## Deploy and hosting setup

See [DEPLOYMENT.md](DEPLOYMENT.md) for Embarko setup. Embarko handles HTTPS hosting, the default `*.embarko.app` address, build history and rollback controls. A custom domain requires a domain you own; Embarko provides the DNS record and manages SSL after verification. Domain/DNS changes happen in Embarko, not in this app's source.

The app needs the runtime `PORT` and persistent `DATA_DIR` that Embarko provides. There are no third-party API secrets to configure for the current feature set. Do not put keys in source or the deployment ZIP. The `embarko.json` schedule calls expired-event cleanup every five minutes; event cleanup is safe to call repeatedly.

## Event registration and notifications

Signed-in students can RSVP once per event. The app saves the event, user and registration time and shows the saved venue on the student's account. If the visitor grants notification permission, the browser may display an immediate confirmation including the event location. This is not a future reminder or the organizer's ticketing system; use each official event link for tickets/admission. Expired events and their RSVPs are removed after the final event date.

## Prototype submission checklist

- Keep the GitHub repository public and include this project source.
- Include `docker-compose.yml`; the main screen is served on host port 8000 by default.
- The app starts without secrets or a `.env` file. `.env.example` documents the optional host port and local data directory.
- The project contains more than 300 lines of app code written for this prototype.
- Prepare a public or unlisted demo video of no more than 3 minutes and a text-readable PDF pitch deck covering the problem and solution, intended users and market size, service dependencies and fallback plan, and launch plan. Those submission assets and the optional live link are delivered separately.

Some event and fest copy is sample content. Check the linked organizer pages for the latest dates and venue details before attending.
