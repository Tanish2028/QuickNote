from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
from datetime import datetime, timezone
from urllib.parse import urlparse

from pymongo import MongoClient, DESCENDING

ROOT = Path(__file__).parent
STATIC_DIR = ROOT / "static"
ENV_PATH = ROOT / ".env"
MONGO_CLIENT = None
NOTES_COLLECTION = None


def load_env():
    if not ENV_PATH.exists():
        return

    for line in ENV_PATH.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue

        key, value = line.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


def init_db():
    global MONGO_CLIENT, NOTES_COLLECTION

    load_env()
    uri = os.environ.get("MONGODB_URI")
    if not uri:
        raise RuntimeError("MONGODB_URI is required in .env")

    db_name = os.environ.get("MONGODB_DB", "quicknote")
    collection_name = os.environ.get("MONGODB_COLLECTION", "notes")
    MONGO_CLIENT = MongoClient(uri, serverSelectionTimeoutMS=5000)
    MONGO_CLIENT.admin.command("ping")
    NOTES_COLLECTION = MONGO_CLIENT[db_name][collection_name]
    NOTES_COLLECTION.create_index([("created_at", DESCENDING)])


def serialize_note(note):
    created_at = note["created_at"]
    if isinstance(created_at, datetime):
        created_at = created_at.astimezone(timezone.utc).replace(tzinfo=None)
        created_at = created_at.isoformat(timespec="seconds")

    return {
        "id": str(note["_id"]),
        "content": note["content"],
        "created_at": created_at,
    }


class NoteHandler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(STATIC_DIR), **kwargs)

    def do_GET(self):
        parsed = urlparse(self.path)
        if parsed.path == "/api/notes":
            self.send_notes()
            return

        if parsed.path == "/":
            self.path = "/index.html"

        super().do_GET()

    def do_POST(self):
        parsed = urlparse(self.path)
        if parsed.path != "/api/notes":
            self.send_json({"error": "Not found"}, status=404)
            return

        try:
            length = int(self.headers.get("Content-Length", 0))
            body = self.rfile.read(length).decode("utf-8")
            payload = json.loads(body or "{}")
        except (UnicodeDecodeError, json.JSONDecodeError):
            self.send_json({"error": "Invalid JSON"}, status=400)
            return

        content = str(payload.get("content", "")).strip()
        if not content:
            self.send_json({"error": "Note content is required"}, status=400)
            return

        if len(content) > 2000:
            self.send_json({"error": "Note is too long"}, status=400)
            return

        now = datetime.now(timezone.utc)
        result = NOTES_COLLECTION.insert_one({"content": content, "created_at": now})
        note = NOTES_COLLECTION.find_one({"_id": result.inserted_id})

        self.send_json(serialize_note(note), status=201)

    def send_notes(self):
        notes = NOTES_COLLECTION.find().sort("created_at", DESCENDING)

        self.send_json({"notes": [serialize_note(note) for note in notes]})

    def send_json(self, data, status=200):
        body = json.dumps(data).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


if __name__ == "__main__":
    init_db()
    server = ThreadingHTTPServer(("127.0.0.1", 8000), NoteHandler)
    print("Quick Note is running at http://127.0.0.1:8000")
    server.serve_forever()
