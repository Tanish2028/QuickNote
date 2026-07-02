# Quick Note

A single-page note app with a Python backend and MongoDB storage.

## Setup

Create `.env` with your MongoDB connection string:

```powershell
MONGODB_URI=mongodb+srv://user:password@cluster.example.mongodb.net/?appName=Cluster0
MONGODB_DB=quicknote
MONGODB_COLLECTION=notes
```

Install the backend dependency:

```powershell
pip install -r requirements.txt
```

## Run

```powershell
python app.py
```

Open `http://127.0.0.1:8000` in your browser.

## API

- `GET /api/notes` returns saved notes.
- `POST /api/notes` saves a note from JSON: `{ "content": "..." }`.
