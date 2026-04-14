"""
N.E.O.N Long-Term Memory
SQLite for structured conversation/action history + ChromaDB for semantic vector search.
Falls back to JSON if ChromaDB or sentence-transformers is unavailable.
Thread-safe throughout.
"""
import os
import json
import sqlite3
import datetime
import logging
import threading

from core.path_utils import get_persistent_path

logger = logging.getLogger("neon.memory.long_term")

# ─── Paths ────────────────────────────────────────────────────────────────────
_DATA_DIR   = get_persistent_path("data")
_DB_PATH    = os.path.join(_DATA_DIR, "neon_memory.db")
_JSON_PATH  = os.path.join(_DATA_DIR, "neon_memory.json")
_CHROMA_DIR = os.path.join(_DATA_DIR, "chroma_db")

# ─── Locks ────────────────────────────────────────────────────────────────────
_sqlite_lock     = threading.RLock()
_chroma_init_lock = threading.Lock()
_json_lock       = threading.Lock()

# ─── ChromaDB Globals (lazy) ──────────────────────────────────────────────────
_chroma_collection = None
_embedder = None


# ─────────────────────────────────────────────────────────────────────────────
#  SQLite
# ─────────────────────────────────────────────────────────────────────────────

def _get_db() -> sqlite3.Connection:
    """Open a connection and ensure all tables exist."""
    os.makedirs(_DATA_DIR, exist_ok=True)
    with _sqlite_lock:
        conn = sqlite3.connect(_DB_PATH, check_same_thread=False, timeout=10)
        conn.execute("PRAGMA journal_mode=WAL")
        conn.executescript("""
            CREATE TABLE IF NOT EXISTS actions (
                id        INTEGER PRIMARY KEY AUTOINCREMENT,
                command   TEXT,
                category  TEXT DEFAULT 'general',
                hour      INTEGER,
                timestamp TEXT
            );
            CREATE TABLE IF NOT EXISTS conversations (
                id        INTEGER PRIMARY KEY AUTOINCREMENT,
                user_msg  TEXT,
                neon_msg  TEXT,
                mode      TEXT,
                timestamp TEXT
            );
            CREATE TABLE IF NOT EXISTS preferences (
                key   TEXT PRIMARY KEY,
                value TEXT
            );
            CREATE TABLE IF NOT EXISTS learned_facts (
                id        INTEGER PRIMARY KEY AUTOINCREMENT,
                fact      TEXT,
                timestamp TEXT
            );
        """)
        conn.commit()
    return conn


def log_action(command: str, category: str = "general"):
    """Log a user command for habit detection."""
    try:
        conn = _get_db()
        with _sqlite_lock:
            conn.execute(
                "INSERT INTO actions (command, category, hour, timestamp) VALUES (?, ?, ?, ?)",
                (command[:300], category, datetime.datetime.now().hour,
                 datetime.datetime.now().isoformat())
            )
            conn.commit()
        conn.close()
    except Exception as e:
        logger.debug(f"log_action failed: {e}")


def log_conversation(user_msg: str, neon_msg: str, mode: str = "ollama"):
    """Log a conversation exchange."""
    try:
        conn = _get_db()
        with _sqlite_lock:
            conn.execute(
                "INSERT INTO conversations (user_msg, neon_msg, mode, timestamp) VALUES (?, ?, ?, ?)",
                (user_msg[:600], neon_msg[:600], mode, datetime.datetime.now().isoformat())
            )
            conn.commit()
        conn.close()
    except Exception as e:
        logger.debug(f"log_conversation failed: {e}")


def get_frequent_actions(top: int = 5) -> list[str]:
    """Return most frequently issued commands."""
    try:
        conn = _get_db()
        with _sqlite_lock:
            cursor = conn.execute(
                "SELECT command, COUNT(*) c FROM actions GROUP BY command ORDER BY c DESC LIMIT ?",
                (top,)
            )
            results = [row[0] for row in cursor.fetchall()]
        conn.close()
        return results
    except Exception:
        return []


def get_recent_conversations(limit: int = 10) -> list[dict]:
    """Return last N conversation rows."""
    try:
        conn = _get_db()
        with _sqlite_lock:
            cursor = conn.execute(
                "SELECT user_msg, neon_msg FROM conversations ORDER BY id DESC LIMIT ?",
                (limit,)
            )
            rows = [{"user": r[0], "neon": r[1]} for r in cursor.fetchall()]
        conn.close()
        return list(reversed(rows))
    except Exception:
        return []


# ─────────────────────────────────────────────────────────────────────────────
#  ChromaDB (Semantic Memory)
# ─────────────────────────────────────────────────────────────────────────────

def _get_chroma():
    global _chroma_collection, _embedder
    if _chroma_collection is not None:
        return _chroma_collection, _embedder
    with _chroma_init_lock:
        if _chroma_collection is not None:
            return _chroma_collection, _embedder
        try:
            import chromadb
            from sentence_transformers import SentenceTransformer
            os.makedirs(_CHROMA_DIR, exist_ok=True)
            client = chromadb.PersistentClient(path=_CHROMA_DIR)
            _chroma_collection = client.get_or_create_collection("neon_memory")
            _embedder = SentenceTransformer("all-MiniLM-L6-v2")
            logger.info("✅ Semantic Memory Engine loaded")
            return _chroma_collection, _embedder
        except Exception as e:
            logger.warning(f"Semantic memory unavailable ({e}). Using JSON fallback.")
            return None, None


def save_memory(text: str, metadata: dict | None = None):
    """Persist a memory with semantic embedding (ChromaDB) or as JSON fallback."""
    collection, embedder = _get_chroma()
    if collection is None or embedder is None:
        _save_memory_json(text, metadata)
        return
    try:
        embedding = embedder.encode(text).tolist()
        doc_id = f"mem_{datetime.datetime.now().timestamp():.0f}"
        collection.add(
            documents=[text],
            embeddings=[embedding],
            ids=[doc_id],
            metadatas=[metadata or {"ts": datetime.datetime.now().isoformat()}],
        )
    except Exception as e:
        logger.debug(f"ChromaDB save failed: {e}")
        _save_memory_json(text, metadata)


def recall_memory(query: str, top_k: int = 5) -> str:
    """Return semantically relevant memories as a string."""
    collection, embedder = _get_chroma()
    if collection is None or embedder is None:
        return _recall_memory_json(query)
    try:
        if collection.count() == 0:
            return ""
        k = min(top_k, collection.count())
        embedding = embedder.encode(query).tolist()
        results = collection.query(query_embeddings=[embedding], n_results=k)
        docs = results.get("documents", [[]])[0]
        return "\n".join(docs) if docs else ""
    except Exception as e:
        logger.debug(f"ChromaDB recall failed: {e}")
        return _recall_memory_json(query)


def build_memory_context(query: str) -> str:
    memories = recall_memory(query)
    return f"Relevant memories:\n{memories}" if memories else ""


def get_memory_summary() -> str:
    """Compact string for LLM prompt injection."""
    try:
        frequent = get_frequent_actions(3)
        if frequent:
            return "[MEMORY] Frequent: " + ", ".join(frequent)
    except Exception:
        pass
    return ""


# ─────────────────────────────────────────────────────────────────────────────
#  JSON Fallback
# ─────────────────────────────────────────────────────────────────────────────

def _load_json() -> dict:
    with _json_lock:
        if not os.path.exists(_JSON_PATH):
            return {"memories": []}
        try:
            with open(_JSON_PATH, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return {"memories": []}


def _save_json(data: dict):
    with _json_lock:
        os.makedirs(os.path.dirname(_JSON_PATH), exist_ok=True)
        with open(_JSON_PATH, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)


def _save_memory_json(text: str, metadata: dict | None = None):
    data = _load_json()
    data.setdefault("memories", []).append({
        "text": text[:600],
        "metadata": metadata or {},
        "ts": datetime.datetime.now().isoformat(),
    })
    _save_json(data)


def _recall_memory_json(query: str) -> str:
    data = _load_json()
    q_words = set(query.lower().split())
    scored = []
    for m in data.get("memories", []):
        overlap = len(q_words & set(m["text"].lower().split()))
        if overlap:
            scored.append((overlap, m["text"]))
    scored.sort(key=lambda x: -x[0])
    return "\n".join(t for _, t in scored[:5])


# ─────────────────────────────────────────────────────────────────────────────
#  Learned Facts
# ─────────────────────────────────────────────────────────────────────────────

def save_learned_fact(fact: str):
    """Store a permanent distilled fact about the user."""
    try:
        conn = _get_db()
        with _sqlite_lock:
            conn.execute(
                "INSERT INTO learned_facts (fact, timestamp) VALUES (?, ?)",
                (fact[:400], datetime.datetime.now().isoformat())
            )
            conn.commit()
        conn.close()
        # Also embed it in semantic memory
        save_memory(f"[FACT] {fact}", {"type": "learned_fact"})
    except Exception as e:
        logger.debug(f"save_learned_fact failed: {e}")


# ─────────────────────────────────────────────────────────────────────────────
#  Preferences
# ─────────────────────────────────────────────────────────────────────────────

def set_preference(key: str, value: str):
    try:
        conn = _get_db()
        with _sqlite_lock:
            conn.execute("INSERT OR REPLACE INTO preferences (key, value) VALUES (?, ?)", (key, value))
            conn.commit()
        conn.close()
    except Exception:
        pass


def get_preference(key: str, default=None):
    try:
        conn = _get_db()
        with _sqlite_lock:
            cursor = conn.execute("SELECT value FROM preferences WHERE key = ?", (key,))
            row = cursor.fetchone()
        conn.close()
        return row[0] if row else default
    except Exception:
        return default


# ─────────────────────────────────────────────────────────────────────────────
#  Export
# ─────────────────────────────────────────────────────────────────────────────

def export_memory_files() -> str:
    import shutil
    try:
        desktop = os.path.join(os.path.expanduser("~"), "Desktop", "Neon_Memory_Export")
        os.makedirs(desktop, exist_ok=True)
        if os.path.exists(_DB_PATH):
            shutil.copy2(_DB_PATH, os.path.join(desktop, "neon_memory.db"))
        if os.path.exists(_JSON_PATH):
            shutil.copy2(_JSON_PATH, os.path.join(desktop, "neon_memory.json"))
        return f"✅ Memory exported to: {desktop}"
    except Exception as e:
        return f"Export failed: {e}"
