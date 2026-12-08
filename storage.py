"""Data storage: Firestore when credentials are configured, otherwise a local JSON demo store.

A user's list is stored as documents `users/{username}_chunk_{i}` (same format as earlier versions),
packed so each document stays well under Firestore's 1 MB limit.
"""
import json
import time
from pathlib import Path

import streamlit as st

MAX_DOC_BYTES = 800_000
MAX_CHUNKS = 50


# ---------------------------------------------------------------- local demo store
class _Snapshot:
    def __init__(self, data):
        self._data = data

    @property
    def exists(self):
        return self._data is not None

    def to_dict(self):
        return dict(self._data or {})


class _LocalDocument:
    def __init__(self, path: Path, doc_id: str):
        self.path, self.doc_id = path, doc_id

    def _read(self):
        return json.loads(self.path.read_text()) if self.path.exists() else {}

    def get(self):
        return _Snapshot(self._read().get(self.doc_id))

    def set(self, data):
        all_docs = self._read()
        all_docs[self.doc_id] = data
        self.path.write_text(json.dumps(all_docs))

    def delete(self):
        all_docs = self._read()
        if all_docs.pop(self.doc_id, None) is not None:
            self.path.write_text(json.dumps(all_docs))


class _LocalCollection:
    def __init__(self, path: Path):
        self.path = path

    def document(self, doc_id):
        return _LocalDocument(self.path, doc_id)


class LocalDB:
    """Tiny Firestore look-alike backed by JSON files in .local_data/ (for local demo use)."""

    def __init__(self, folder=".local_data"):
        self.folder = Path(folder)
        self.folder.mkdir(exist_ok=True)

    def collection(self, name):
        return _LocalCollection(self.folder / f"{name}.json")


# ---------------------------------------------------------------- connection
def _firebase_secrets():
    try:
        return dict(st.secrets["firebase"]) if "firebase" in st.secrets else None
    except Exception:  # no secrets file at all
        return None


@st.cache_resource
def get_db():
    """Return (db, is_local)."""
    secrets = _firebase_secrets()
    if not secrets:
        return LocalDB(), True
    import firebase_admin
    from firebase_admin import credentials, firestore

    if not firebase_admin._apps:
        firebase_admin.initialize_app(credentials.Certificate(secrets))
    return firestore.client(), False


# ---------------------------------------------------------------- anime list
DEFAULTS = {"anime_name": "Untitled anime", "seasons": 1, "total_episodes": 12, "finished_episodes": 0}


def normalize(item: dict) -> dict:
    item = {**DEFAULTS, **item}
    for key in ("seasons", "total_episodes", "finished_episodes"):
        try:
            item[key] = max(0, int(item[key]))
        except (TypeError, ValueError):
            item[key] = DEFAULTS[key]
    item["finished_episodes"] = min(item["finished_episodes"], item["total_episodes"] or item["finished_episodes"])
    return item


def load_list(db, username: str) -> list:
    items = []
    for i in range(MAX_CHUNKS):
        snap = db.collection("users").document(f"{username}_chunk_{i}").get()
        if not snap.exists:
            break
        items.extend(x for x in snap.to_dict().get("anime_collection", []) if isinstance(x, dict))
    return [normalize(x) for x in items]


def _pack(items: list) -> list:
    """Group items into chunks whose JSON size stays under MAX_DOC_BYTES."""
    chunks, current, size = [], [], 0
    for item in items:
        item_size = len(json.dumps(item))
        if current and size + item_size > MAX_DOC_BYTES:
            chunks.append(current)
            current, size = [], 0
        current.append(item)
        size += item_size
    if current:
        chunks.append(current)
    return chunks


def save_list(db, username: str, items: list) -> None:
    chunks = _pack([normalize(x) for x in items])
    col = db.collection("users")
    for i, chunk in enumerate(chunks):
        col.document(f"{username}_chunk_{i}").set({"anime_collection": chunk, "updated_at": time.time()})
    for i in range(len(chunks), MAX_CHUNKS):
        ref = col.document(f"{username}_chunk_{i}")
        if not ref.get().exists:
            break
        ref.delete()
