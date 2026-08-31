import sqlite3
import sys
import os
from pathlib import Path

def _get_base_dir() -> Path:
    # PyInstaller frozen ise exe'nin yanındaki data/, değilse proje kökü
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parents[2]

DEFAULT_DB = _get_base_dir() / "data" / "quran.db"
# proje kökündeki schema her zaman sabit (frozen'da _MEIPASS içinde)
if getattr(sys, "frozen", False):
    # PyInstaller'da schema _MEIPASS içinde
    SCHEMA_PATH = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent)) / "app" / "db" / "schema.sql"
    # fallback: yan yana da ara
    if not SCHEMA_PATH.exists():
        SCHEMA_PATH = Path(__file__).resolve().parent / "schema.sql"
else:
    SCHEMA_PATH = Path(__file__).resolve().parent / "schema.sql"

def get_db_path() -> Path:
    # frozen'da exe yanındaki data/quran.db, ilk çalışmada _MEIPASS'ten kopyala
    if getattr(sys, "frozen", False):
        exe_db = _get_base_dir() / "data" / "quran.db"
        if not exe_db.exists():
            # PyInstaller bundle içindeki DB'yi kopyala (ilk kurulum)
            try:
                bundle_db = Path(getattr(sys, "_MEIPASS", "")) / "data" / "quran.db"
                if bundle_db.exists():
                    exe_db.parent.mkdir(parents=True, exist_ok=True)
                    import shutil
                    shutil.copy2(str(bundle_db), str(exe_db))
            except Exception:
                pass
        return exe_db
    return Path(__file__).resolve().parents[2] / "data" / "quran.db"

def get_connection(db_path: Path | None = None) -> sqlite3.Connection:
    p = Path(db_path) if db_path else get_db_path()
    p.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(p))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys=ON;")
    return conn

def init_db(db_path: Path | None = None):
    p = Path(db_path) if db_path else get_db_path()
    conn = get_connection(p)
    schema = SCHEMA_PATH.read_text(encoding="utf-8")
    conn.executescript(schema)
    conn.commit()
    conn.close()

# --- read helpers ---

def get_surahs(conn: sqlite3.Connection):
    cur = conn.execute("SELECT * FROM surahs ORDER BY id")
    return cur.fetchall()

def get_surahs_with_counts(conn: sqlite3.Connection):
    return get_surahs(conn)

def search_surah_by_name(conn, query: str):
    q = f"%{query.lower()}%"
    cur = conn.execute("SELECT * FROM surahs WHERE lower(name_tr) LIKE ? OR lower(slug) LIKE ? ORDER BY id", (q, q))
    return cur.fetchall()

def get_ayahs_for_surah(conn: sqlite3.Connection, surah_id: int, author: str = "Diyanet"):
    cur = conn.execute("""
        SELECT a.*,
               COALESCE(t1.text, t2.text) as diyanet_text,
               COALESCE(t1.footnotes, t2.footnotes) as footnotes,
               COALESCE(t1.author, t2.author) as actual_author
        FROM ayahs a
        LEFT JOIN translations t1 ON t1.ayah_id = a.id AND t1.author = ?
        LEFT JOIN translations t2 ON t2.ayah_id = a.id AND t2.author = 'Diyanet'
        WHERE a.surah_id = ?
        ORDER BY a.ayah_number
    """, (author, surah_id))
    return cur.fetchall()

def get_single_ayah(conn: sqlite3.Connection, surah_id: int, ayah_number: int, author: str = "Diyanet"):
    cur = conn.execute("""
        SELECT a.*,
               COALESCE(t1.text, t2.text) as diyanet_text,
               COALESCE(t1.footnotes, t2.footnotes) as footnotes,
               COALESCE(t1.author, t2.author) as actual_author,
               s.name_tr, s.slug
        FROM ayahs a
        JOIN surahs s ON s.id = a.surah_id
        LEFT JOIN translations t1 ON t1.ayah_id = a.id AND t1.author = ?
        LEFT JOIN translations t2 ON t2.ayah_id = a.id AND t2.author = 'Diyanet'
        WHERE a.surah_id = ? AND a.ayah_number = ?
    """, (author, surah_id, ayah_number))
    return cur.fetchone()

def get_authors(conn: sqlite3.Connection):
    cur = conn.execute("SELECT DISTINCT author FROM translations ORDER BY CASE WHEN author='Diyanet' THEN 0 ELSE 1 END, author")
    return [r[0] for r in cur.fetchall()]

def get_translation(conn: sqlite3.Connection, ayah_id: int, author: str):
    cur = conn.execute("SELECT text, footnotes FROM translations WHERE ayah_id=? AND author=?", (ayah_id, author))
    return cur.fetchone()

def get_all_translations_for_ayah(conn: sqlite3.Connection, ayah_id: int):
    cur = conn.execute("SELECT author, text, footnotes FROM translations WHERE ayah_id=? ORDER BY author", (ayah_id,))
    return cur.fetchall()

def search_ayahs(conn: sqlite3.Connection, query: str, limit: int = 50):
    """Metin içi arama: önce FTS5, yoksa LIKE fallback."""
    query = query.strip()
    if not query or len(query) < 2:
        return []
    # dene FTS5
    try:
        # FTS5 sorgusu için tırnakla sar ve kaçış
        fts_q = query.replace('"', '""')
        # tokenize için basit
        cur = conn.execute("""
            SELECT f.surah_id, f.ayah_number, s.name_tr, a.arabic, f.translation as snippet,
                   a.id as ayah_id
            FROM ayahs_fts f
            JOIN ayahs a ON a.surah_id=f.surah_id AND a.ayah_number=f.ayah_number
            JOIN surahs s ON s.id=f.surah_id
            WHERE ayahs_fts MATCH ?
            ORDER BY rank LIMIT ?
        """, (fts_q, limit))
        rows = cur.fetchall()
        if rows:
            return rows
    except Exception:
        pass
    # fallback LIKE
    like = f"%{query}%"
    cur = conn.execute("""
        SELECT a.surah_id, a.ayah_number, s.name_tr, a.arabic, t.text as snippet, a.id as ayah_id
        FROM ayahs a
        JOIN translations t ON t.ayah_id=a.id
        JOIN surahs s ON s.id=a.surah_id
        WHERE t.text LIKE ? OR a.arabic LIKE ? OR a.transcription LIKE ?
        GROUP BY a.id
        ORDER BY a.surah_id, a.ayah_number
        LIMIT ?
    """, (like, like, like, limit))
    return cur.fetchall()

def ensure_fts(conn: sqlite3.Connection):
    try:
        conn.execute("""
            CREATE VIRTUAL TABLE IF NOT EXISTS ayahs_fts USING fts5(
                surah_id, ayah_number, arabic, transcription, translation,
                content='',
                tokenize='unicode61'
            )
        """)
        conn.commit()
    except Exception as e:
        print(f"FTS ensure hatası: {e}")

def rebuild_fts(conn: sqlite3.Connection):
    try:
        ensure_fts(conn)
        conn.execute("DELETE FROM ayahs_fts")
        conn.execute("""
            INSERT INTO ayahs_fts (surah_id, ayah_number, arabic, transcription, translation)
            SELECT a.surah_id, a.ayah_number, a.arabic, a.transcription, t.text
            FROM ayahs a
            JOIN translations t ON t.ayah_id=a.id AND t.author='Diyanet'
        """)
        conn.commit()
    except Exception as e:
        print(f"FTS rebuild hatası: {e}")

def get_words_for_ayah(conn: sqlite3.Connection, ayah_id: int):
    cur = conn.execute("SELECT * FROM words WHERE ayah_id = ? ORDER BY position", (ayah_id,))
    return cur.fetchall()

def get_ayah_count(conn: sqlite3.Connection) -> int:
    cur = conn.execute("SELECT COUNT(*) as c FROM ayahs")
    return cur.fetchone()["c"]

def get_surah_count(conn: sqlite3.Connection) -> int:
    cur = conn.execute("SELECT COUNT(*) as c FROM surahs")
    return cur.fetchone()["c"]

def db_exists(db_path: Path | None = None) -> bool:
    p = Path(db_path) if db_path else get_db_path()
    if not p.exists():
        return False
    try:
        conn = get_connection(p)
        cur = conn.execute("SELECT count(*) as c FROM surahs")
        c = cur.fetchone()["c"]
        conn.close()
        return c > 0
    except Exception:
        return False
