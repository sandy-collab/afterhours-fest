"""Local web server and SQLite event database for the Afterhours fest app."""

from __future__ import annotations

from datetime import date, datetime
from contextlib import contextmanager
import hashlib
import hmac
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
import mimetypes
from pathlib import Path
import re
import secrets
import sqlite3
from threading import Event, Thread
import time
from datetime import timedelta, timezone
from http.cookies import CookieError, SimpleCookie
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parent
DATA_DIR = Path(os.environ.get("DATA_DIR", ROOT)).resolve()
DATA_DIR.mkdir(parents=True, exist_ok=True)
DB_PATH = DATA_DIR / "events.sqlite3"
HOST = "0.0.0.0"
PORT = int(os.environ.get("PORT", "8000"))
MAX_BODY = 16_384
CATEGORIES = {"stage", "hands", "outside", "other"}
PASSWORD_ITERATIONS = 310_000
SESSION_DAYS = 30
RATE_LIMITS: dict[str, list[float]] = {}


@contextmanager
def connect_db():
    db = sqlite3.connect(DB_PATH, timeout=10)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA foreign_keys = ON")
    try:
        yield db
        db.commit()
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


def initialize_db() -> None:
    with connect_db() as db:
        db.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                email TEXT NOT NULL COLLATE NOCASE UNIQUE,
                display_name TEXT NOT NULL,
                password_salt BLOB NOT NULL,
                password_hash BLOB NOT NULL,
                created_at TEXT NOT NULL
            )
        """)
        db.execute("""
            CREATE TABLE IF NOT EXISTS sessions (
                token_hash TEXT PRIMARY KEY,
                user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                expires_at TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
        """)
        db.execute("""
            CREATE TABLE IF NOT EXISTS events (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                college TEXT NOT NULL DEFAULT 'Northstar College',
                country TEXT NOT NULL DEFAULT 'India',
                city TEXT NOT NULL DEFAULT '',
                title TEXT NOT NULL,
                description TEXT NOT NULL DEFAULT '',
                event_date TEXT NOT NULL,
                event_end_date TEXT NOT NULL DEFAULT '',
                event_utc_offset INTEGER NOT NULL DEFAULT 0,
                event_time TEXT NOT NULL DEFAULT '',
                venue TEXT NOT NULL DEFAULT '',
                category TEXT NOT NULL DEFAULT 'other',
                source_url TEXT NOT NULL DEFAULT '',
                created_by INTEGER REFERENCES users(id) ON DELETE SET NULL,
                created_at TEXT NOT NULL
            )
        """)
        columns = {row["name"] for row in db.execute("PRAGMA table_info(events)")}
        if "college" not in columns:
            db.execute("ALTER TABLE events ADD COLUMN college TEXT NOT NULL DEFAULT 'Northstar College'")
        if "country" not in columns:
            db.execute("ALTER TABLE events ADD COLUMN country TEXT NOT NULL DEFAULT 'India'")
        if "city" not in columns:
            db.execute("ALTER TABLE events ADD COLUMN city TEXT NOT NULL DEFAULT ''")
        if "event_end_date" not in columns:
            db.execute("ALTER TABLE events ADD COLUMN event_end_date TEXT NOT NULL DEFAULT ''")
        if "event_utc_offset" not in columns:
            db.execute("ALTER TABLE events ADD COLUMN event_utc_offset INTEGER NOT NULL DEFAULT 0")
        if "source_url" not in columns:
            db.execute("ALTER TABLE events ADD COLUMN source_url TEXT NOT NULL DEFAULT ''")
        if "created_by" not in columns:
            db.execute("ALTER TABLE events ADD COLUMN created_by INTEGER REFERENCES users(id) ON DELETE SET NULL")
        db.execute("CREATE INDEX IF NOT EXISTS events_date_idx ON events(event_date)")
        db.execute("CREATE INDEX IF NOT EXISTS sessions_expiry_idx ON sessions(expires_at)")
        db.execute("""
            CREATE TABLE IF NOT EXISTS event_registrations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                event_id INTEGER NOT NULL REFERENCES events(id) ON DELETE CASCADE,
                user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                registered_at TEXT NOT NULL,
                UNIQUE(event_id, user_id)
            )
        """)
        db.execute("CREATE INDEX IF NOT EXISTS registrations_user_idx ON event_registrations(user_id)")


def seed_initial_events() -> None:
    """Add official sample events once, without overwriting student submissions."""
    seed_file = ROOT / "seed_events.json"
    if not seed_file.exists():
        return
    seeds = json.loads(seed_file.read_text(encoding="utf-8"))
    with connect_db() as db:
        for event in seeds:
            exists = db.execute(
                "SELECT id, source_url FROM events WHERE college = ? AND title = ? AND event_date = ? LIMIT 1",
                (event["college"], event["title"], event["event_date"]),
            ).fetchone()
            if exists:
                if exists["source_url"] == event["source_url"]:
                    db.execute(
                        "UPDATE events SET country = ?, city = ?, event_end_date = ?, event_utc_offset = ? "
                        "WHERE id = ?",
                        (event["country"], event["city"], event.get("event_end_date", event["event_date"]),
                         event.get("event_utc_offset", 0), exists["id"]),
                    )
                continue
            db.execute(
                "INSERT INTO events (college, country, city, title, description, event_date, event_end_date, "
                "event_utc_offset, event_time, venue, category, source_url, created_at) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (event["college"], event["country"], event["city"], event["title"], event["description"],
                 event["event_date"], event.get("event_end_date", event["event_date"]),
                 event.get("event_utc_offset", 0), event.get("event_time", ""), event["venue"],
                 event["category"], event["source_url"], datetime.now(timezone.utc).isoformat()),
            )


def password_hash(password: str, salt: bytes) -> bytes:
    return hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, PASSWORD_ITERATIONS)


def allow_request(key: str, max_requests: int, window_seconds: int) -> bool:
    now = time.monotonic()
    recent = [stamp for stamp in RATE_LIMITS.get(key, []) if now - stamp < window_seconds]
    if len(recent) >= max_requests:
        RATE_LIMITS[key] = recent
        return False
    recent.append(now)
    RATE_LIMITS[key] = recent
    return True


def remove_expired_events() -> None:
    # Keep each event through its final date in the event creator's local UTC offset.
    with connect_db() as db:
        rows = db.execute("SELECT id, event_date, event_end_date, event_utc_offset FROM events").fetchall()
        expired_ids = []
        now_utc = datetime.now(timezone.utc)
        for row in rows:
            offset = max(-840, min(840, int(row["event_utc_offset"] or 0)))
            local_today = (now_utc + timedelta(minutes=offset)).date()
            last_day = date.fromisoformat(row["event_end_date"] or row["event_date"])
            if last_day < local_today:
                expired_ids.append((row["id"],))
        if expired_ids:
            db.executemany("DELETE FROM events WHERE id = ?", expired_ids)


class EventHandler(BaseHTTPRequestHandler):
    server_version = "Afterhours/1.0"

    def send_json(self, status: int, data: object, headers: dict[str, str] | None = None) -> None:
        body = json.dumps(data, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        for name, value in (headers or {}).items():
            self.send_header(name, value)
        self.end_headers()
        self.wfile.write(body)

    def origin_is_same(self) -> bool:
        origin = self.headers.get("Origin")
        if not origin:
            return True
        return urlsplit(origin).netloc.lower() == self.headers.get("Host", "").lower()

    def client_key(self) -> str:
        forwarded = self.headers.get("X-Forwarded-For", "").split(",", 1)[0].strip()
        return forwarded or self.client_address[0]

    def current_user(self) -> dict | None:
        cookie = SimpleCookie()
        try:
            cookie.load(self.headers.get("Cookie", ""))
            token = cookie.get("fest_session").value if cookie.get("fest_session") else ""
        except (CookieError, AttributeError):
            return None
        if not token:
            return None
        try:
            token_digest = hashlib.sha256(token.encode("ascii")).hexdigest()
        except UnicodeEncodeError:
            return None
        now = datetime.now(timezone.utc).isoformat()
        with connect_db() as db:
            row = db.execute(
                "SELECT users.id, users.email, users.display_name FROM sessions "
                "JOIN users ON users.id = sessions.user_id "
                "WHERE sessions.token_hash = ? AND sessions.expires_at > ?",
                (token_digest, now),
            ).fetchone()
        return dict(row) if row else None

    def create_session_cookie(self, user_id: int) -> str:
        token = secrets.token_urlsafe(32)
        token_digest = hashlib.sha256(token.encode("ascii")).hexdigest()
        now = datetime.now(timezone.utc)
        expires = now + timedelta(days=SESSION_DAYS)
        with connect_db() as db:
            db.execute(
                "INSERT INTO sessions (token_hash, user_id, expires_at, created_at) VALUES (?, ?, ?, ?)",
                (token_digest, user_id, expires.isoformat(), now.isoformat()),
            )
            db.execute("DELETE FROM sessions WHERE expires_at <= ?", (now.isoformat(),))
        secure = "; Secure" if self.headers.get("X-Forwarded-Proto", "").lower() == "https" else ""
        max_age = SESSION_DAYS * 24 * 60 * 60
        return f"fest_session={token}; Path=/; Max-Age={max_age}; HttpOnly; SameSite=Lax{secure}"

    def clear_session_cookie(self) -> str:
        secure = "; Secure" if self.headers.get("X-Forwarded-Proto", "").lower() == "https" else ""
        return f"fest_session=; Path=/; Max-Age=0; HttpOnly; SameSite=Lax{secure}"

    def read_payload(self) -> dict:
        length = int(self.headers.get("Content-Length", "0"))
        if length < 1 or length > MAX_BODY:
            raise ValueError("Request body is missing or too large.")
        payload = json.loads(self.rfile.read(length))
        if not isinstance(payload, dict):
            raise ValueError("Send event details as a JSON object.")
        return payload

    def do_GET(self) -> None:  # noqa: N802
        path = urlsplit(self.path).path
        if path == "/healthz":
            try:
                with connect_db() as db:
                    db.execute("SELECT 1")
                return self.send_json(200, {"ok": True, "service": "afterhours"})
            except sqlite3.Error:
                return self.send_json(503, {"ok": False, "service": "afterhours"})
        if path == "/api/session":
            return self.send_json(200, {"user": self.current_user()})
        if path == "/tasks/cleanup-expired-events":
            try:
                remove_expired_events()
                return self.send_json(200, {"ok": True, "message": "Expired events removed."})
            except sqlite3.Error as error:
                return self.send_json(500, {"error": f"Event cleanup failed: {error}"})
        remove_expired_events()
        if path == "/api/events":
            user = self.current_user()
            with connect_db() as db:
                rows = db.execute(
                    "SELECT e.id, e.college, e.country, e.city, e.title, e.description, e.event_date, "
                    "e.event_end_date, e.event_time, e.venue, e.category, e.source_url, "
                    "u.display_name AS posted_by, "
                    "(SELECT COUNT(*) FROM event_registrations r WHERE r.event_id = e.id) AS registration_count, "
                    "EXISTS(SELECT 1 FROM event_registrations r WHERE r.event_id = e.id AND r.user_id = ?) "
                    "AS registered_by_me "
                    "FROM events e LEFT JOIN users u ON u.id = e.created_by "
                    "ORDER BY e.event_date, e.event_time, e.id",
                    (user["id"] if user else -1,),
                ).fetchall()
            return self.send_json(200, [dict(row) for row in rows])
        if path == "/api/my-registrations":
            user = self.current_user()
            if not user:
                return self.send_json(401, {"error": "Log in to see your registrations."})
            with connect_db() as db:
                rows = db.execute(
                    "SELECT e.id, e.college, e.country, e.city, e.title, e.event_date, e.event_end_date, "
                    "e.event_time, e.venue, r.registered_at FROM event_registrations r "
                    "JOIN events e ON e.id = r.event_id WHERE r.user_id = ? "
                    "ORDER BY e.event_date, e.event_time", (user["id"],)
                ).fetchall()
            return self.send_json(200, [dict(row) for row in rows])
        if path.startswith("/api/"):
            return self.send_json(404, {"error": "API route not found."})
        self.serve_static(path)

    def do_POST(self) -> None:  # noqa: N802
        path = urlsplit(self.path).path
        if not self.origin_is_same():
            return self.send_json(403, {"error": "Request origin was rejected."})
        if path == "/api/logout":
            cookie = SimpleCookie()
            cookie.load(self.headers.get("Cookie", ""))
            token = cookie.get("fest_session").value if cookie.get("fest_session") else ""
            if token:
                with connect_db() as db:
                    db.execute("DELETE FROM sessions WHERE token_hash = ?", (hashlib.sha256(token.encode("ascii", "ignore")).hexdigest(),))
            return self.send_json(200, {"user": None}, {"Set-Cookie": self.clear_session_cookie()})
        if path in {"/api/signup", "/api/login"}:
            action = path.rsplit("/", 1)[-1]
            client_key = self.client_key()
            limit, period = (8, 3600) if action == "signup" else (12, 900)
            if not allow_request(f"{action}:{client_key}", limit, period):
                return self.send_json(429, {"error": "Too many attempts. Please wait a bit and try again."})
            try:
                payload = self.read_payload()
                email = str(payload.get("email", "")).strip().lower()
                password = payload.get("password", "")
                if not isinstance(password, str) or not 10 <= len(password) <= 128:
                    raise ValueError("Use a password between 10 and 128 characters.")
                if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email) or len(email) > 254:
                    raise ValueError("Enter a valid email address.")
                if action == "signup":
                    display_name = " ".join(str(payload.get("display_name", "")).split())
                    if not 2 <= len(display_name) <= 60:
                        raise ValueError("Add a display name (2 to 60 characters).")
                    salt = secrets.token_bytes(16)
                    encoded_password = password_hash(password, salt)
                    try:
                        with connect_db() as db:
                            cursor = db.execute(
                                "INSERT INTO users (email, display_name, password_salt, password_hash, created_at) "
                                "VALUES (?, ?, ?, ?, ?)",
                                (email, display_name, salt, encoded_password, datetime.now(timezone.utc).isoformat()),
                            )
                            user = {"id": cursor.lastrowid, "email": email, "display_name": display_name}
                    except sqlite3.IntegrityError:
                        return self.send_json(409, {"error": "An account already exists for that email. Try logging in."})
                else:
                    with connect_db() as db:
                        row = db.execute(
                            "SELECT id, email, display_name, password_salt, password_hash FROM users WHERE email = ?",
                            (email,),
                        ).fetchone()
                    salt = bytes(row["password_salt"]) if row else b"afterhours-dummy-salt"
                    candidate = password_hash(password, salt)
                    valid = hmac.compare_digest(candidate, bytes(row["password_hash"])) if row else False
                    if not valid:
                        return self.send_json(401, {"error": "Email or password is incorrect."})
                    user = {"id": row["id"], "email": row["email"], "display_name": row["display_name"]}
                session_cookie = self.create_session_cookie(user["id"])
                return self.send_json(200 if action == "login" else 201, {"user": user}, {"Set-Cookie": session_cookie})
            except (ValueError, TypeError, json.JSONDecodeError) as error:
                return self.send_json(400, {"error": str(error) or "Check the details and try again."})
        registration_match = re.fullmatch(r"/api/events/(\d+)/register", path)
        if registration_match:
            user = self.current_user()
            if not user:
                return self.send_json(401, {"error": "Log in to register for an event."})
            event_id = int(registration_match.group(1))
            remove_expired_events()
            with connect_db() as db:
                fest = db.execute(
                    "SELECT id, title, college, country, city, venue FROM events WHERE id = ?", (event_id,)
                ).fetchone()
                if not fest:
                    return self.send_json(404, {"error": "This event has ended or is no longer available."})
                db.execute(
                    "INSERT OR IGNORE INTO event_registrations (event_id, user_id, registered_at) VALUES (?, ?, ?)",
                    (event_id, user["id"], datetime.now(timezone.utc).isoformat()),
                )
                count = db.execute(
                    "SELECT COUNT(*) FROM event_registrations WHERE event_id = ?", (event_id,)
                ).fetchone()[0]
            return self.send_json(200, {"event": dict(fest), "registration_count": count})
        if path != "/api/events":
            return self.send_json(404, {"error": "API route not found."})
        user = self.current_user()
        if not user:
            return self.send_json(401, {"error": "Log in to add an event."})
        if not allow_request(f"event:{self.client_key()}", 20, 60):
            return self.send_json(429, {"error": "Too many event submissions. Please wait a minute and try again."})
        remove_expired_events()
        try:
            payload = self.read_payload()
            country = " ".join(str(payload.get("country", "")).split())
            city = " ".join(str(payload.get("city", "")).split())
            college = str(payload.get("college", "")).strip()
            title = str(payload.get("title", "")).strip()
            description = str(payload.get("description", "")).strip()
            venue = str(payload.get("venue", "")).strip()
            event_date = str(payload.get("event_date", "")).strip()
            event_end_date = str(payload.get("event_end_date", "")).strip() or event_date
            event_utc_offset = int(payload.get("event_utc_offset", 0))
            event_time = str(payload.get("event_time", "")).strip()
            category = str(payload.get("category", "other")).strip()
            if not country or len(country) > 80 or len(city) > 80:
                raise ValueError("Add a country (and a city if you like).")
            if not college or len(college) > 100:
                raise ValueError("Add your college name (up to 100 characters).")
            if not title or len(title) > 90:
                raise ValueError("Add an event name (up to 90 characters).")
            if len(description) > 280 or len(venue) > 100:
                raise ValueError("The description or location is too long.")
            if not -840 <= event_utc_offset <= 840:
                raise ValueError("The event time-zone setting is invalid.")
            parsed_date = date.fromisoformat(event_date)
            local_today = (datetime.now(timezone.utc) + timedelta(minutes=event_utc_offset)).date()
            if parsed_date < local_today:
                raise ValueError("Choose today or a future date. Past events are removed automatically.")
            parsed_end_date = date.fromisoformat(event_end_date)
            if parsed_end_date < parsed_date:
                raise ValueError("The last day must be the same as or after the start date.")
            if event_time:
                datetime.strptime(event_time, "%H:%M")
            if category not in CATEGORIES:
                category = "other"
        except (ValueError, TypeError, json.JSONDecodeError) as error:
            return self.send_json(400, {"error": str(error) or "Check the event details."})

        with connect_db() as db:
            cursor = db.execute(
                "INSERT INTO events (college, country, city, title, description, event_date, event_end_date, "
                "event_utc_offset, event_time, venue, category, created_by, created_at) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (college, country, city, title, description, event_date, event_end_date, event_utc_offset,
                 event_time, venue, category, user["id"], datetime.now(timezone.utc).isoformat()),
            )
            event_id = cursor.lastrowid
            row = db.execute(
                "SELECT id, college, country, city, title, description, event_date, event_end_date, "
                "event_time, venue, category, source_url, ? AS posted_by FROM events WHERE id = ?",
                (user["display_name"], event_id),
            ).fetchone()
        self.send_json(201, dict(row))

    def serve_static(self, request_path: str) -> None:
        relative = unquote(request_path).lstrip("/") or "index.html"
        if relative not in {"index.html", "styles.css", "script.js", "sw.js"}:
            self.send_error(404)
            return
        target = (ROOT / relative).resolve()
        if not target.is_relative_to(ROOT) or not target.is_file():
            self.send_error(404)
            return
        content = target.read_bytes()
        content_type = mimetypes.guess_type(target.name)[0] or "application/octet-stream"
        self.send_response(200)
        self.send_header("Content-Type", f"{content_type}; charset=utf-8")
        self.send_header("Content-Length", str(len(content)))
        self.end_headers()
        self.wfile.write(content)

    def log_message(self, format: str, *args: object) -> None:
        print(f"[{self.log_date_time_string()}] {format % args}")


def cleanup_loop(stop: Event) -> None:
    while not stop.wait(60):
        try:
            remove_expired_events()
        except sqlite3.Error as error:
            print(f"Event cleanup will retry: {error}")


if __name__ == "__main__":
    initialize_db()
    seed_initial_events()
    remove_expired_events()
    stop_cleanup = Event()
    Thread(target=cleanup_loop, args=(stop_cleanup,), daemon=True).start()
    print(f"Afterhours is running on {HOST}:{PORT} (open http://127.0.0.1:{PORT} locally)")
    print(f"SQLite database: {DB_PATH}")
    try:
        ThreadingHTTPServer((HOST, PORT), EventHandler).serve_forever()
    except KeyboardInterrupt:
        print("\nStopping Afterhours.")
    finally:
        stop_cleanup.set()
