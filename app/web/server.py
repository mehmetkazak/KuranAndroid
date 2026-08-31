"""Açık Kur'an — Flask Web Server (Android-ready)"""
import json
import os
import sys
import threading
from pathlib import Path

from flask import Flask, jsonify, request, send_from_directory, send_file, Response

# Ensure project root on path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from app.db.database import (
    get_connection, get_surahs, get_ayahs_for_surah, get_single_ayah,
    db_exists, get_db_path, get_authors, search_ayahs, ensure_fts,
    rebuild_fts, get_words_for_ayah
)
from app.services.search import parse_surah_ayah
from app.services import notebook

app = Flask(__name__, static_folder="static", template_folder="templates")

# ── DB connection (per-request via get_connection) ──
_db_path = None
_conn = None
_lock = threading.Lock()


def _get_conn():
    global _conn
    with _lock:
        if _conn is None:
            _conn = get_connection(get_db_path())
        return _conn


def _invalidate_conn():
    global _conn
    with _lock:
        _conn = None


# ──────────────── Static / SPA ────────────────

@app.route("/")
def index():
    return send_from_directory("templates", "index.html")


# ──────────────── API: Surahs ────────────────

@app.route("/api/surahs")
def api_surahs():
    conn = _get_conn()
    surahs = get_surahs(conn)
    return jsonify([dict(s) for s in surahs])


@app.route("/api/surah/<int:surah_id>/ayahs")
def api_surah_ayahs(surah_id):
    conn = _get_conn()
    author = request.args.get("author", "Diyanet")
    ayahs = get_ayahs_for_surah(conn, surah_id, author=author)
    if not ayahs or (ayahs and not ayahs[0]["diyanet_text"]):
        ayahs = get_ayahs_for_surah(conn, surah_id, author="Diyanet")
    result = []
    for a in ayahs:
        d = dict(a)
        d.pop("id", None)  # keep DB internal
        result.append(d)
    return jsonify(result)


# ──────────────── API: Single Ayah ────────────────

@app.route("/api/ayah/<int:surah_id>/<int:ayah_number>")
def api_single_ayah(surah_id, ayah_number):
    conn = _get_conn()
    author = request.args.get("author", "Diyanet")
    row = get_single_ayah(conn, surah_id, ayah_number, author=author)
    if not row or not row["diyanet_text"]:
        row = get_single_ayah(conn, surah_id, ayah_number, author="Diyanet")
    if not row:
        return jsonify({"error": "Ayet bulunamadı"}), 404
    d = dict(row)
    d.pop("id", None)
    return jsonify(d)


# ──────────────── API: Words ────────────────

@app.route("/api/words/<int:ayah_id>")
def api_words(ayah_id):
    conn = _get_conn()
    words = get_words_for_ayah(conn, ayah_id)
    return jsonify([dict(w) for w in words])


# ──────────────── API: Authors ────────────────

@app.route("/api/authors")
def api_authors():
    conn = _get_conn()
    return jsonify(get_authors(conn))


# ──────────────── API: Search ────────────────

@app.route("/api/search")
def api_search():
    q = request.args.get("q", "").strip()
    if not q:
        return jsonify([])
    # try surah:ayah pattern first
    parsed = parse_surah_ayah(q)
    if parsed:
        sid, ano = parsed
        conn = _get_conn()
        row = get_single_ayah(conn, sid, ano)
        if not row:
            return jsonify([])
        surah_row = conn.execute("SELECT name_tr, meaning FROM surahs WHERE id=?", (sid,)).fetchone()
        return jsonify([{
            "surah_id": sid, "ayah_number": ano,
            "name_tr": surah_row["name_tr"] if surah_row else "",
            "meaning": surah_row["meaning"] if surah_row else "",
            "arabic": row["arabic"], "transcription": row["transcription"],
            "translation": row["diyanet_text"],
        }])
    # FTS text search
    conn = _get_conn()
    rows = search_ayahs(conn, q, limit=12)
    results = []
    for r in rows:
        results.append({
            "surah_id": r["surah_id"],
            "ayah_number": r["ayah_number"],
            "name_tr": r["name_tr"],
            "arabic": r["arabic"],
            "translation": r["snippet"],
        })
    return jsonify(results)


# ──────────────── API: Audio ────────────────

def _audio_base():
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent / "data" / "audios"
    return Path(__file__).resolve().parents[2] / "data" / "audios"


@app.route("/api/audio/surah/<int:surah_id>/status")
def api_audio_surah_status(surah_id):
    from app.services.sound import is_audio_available
    return jsonify({"available": is_audio_available(surah_id)})


@app.route("/api/audio/surah/<int:surah_id>/download", methods=["POST"])
def api_audio_surah_download(surah_id):
    """Download surah audio in background, return status."""
    from app.services.sound import download_surah_audio, is_audio_available
    if is_audio_available(surah_id):
        return jsonify({"ok": True, "status": "ready"})
    def _download():
        download_surah_audio(surah_id)
    threading.Thread(target=_download, daemon=True).start()
    return jsonify({"ok": True, "status": "downloading"})


@app.route("/api/audio/ayah/<int:surah_id>/<int:ayah_number>/status")
def api_audio_ayah_status(surah_id, ayah_number):
    from app.services.sound import is_ayah_audio_available
    return jsonify({"available": is_ayah_audio_available(surah_id, ayah_number)})


@app.route("/api/audio/ayah/<int:surah_id>/<int:ayah_number>/download", methods=["POST"])
def api_audio_ayah_download(surah_id, ayah_number):
    from app.services.sound import download_ayah_audio, is_ayah_audio_available
    if is_ayah_audio_available(surah_id, ayah_number):
        return jsonify({"ok": True, "status": "ready"})
    def _download():
        download_ayah_audio(surah_id, ayah_number)
    threading.Thread(target=_download, daemon=True).start()
    return jsonify({"ok": True, "status": "downloading"})


@app.route("/audio/<path:filename>")
def serve_audio(filename):
    return send_from_directory(str(_audio_base()), filename)


# ──────────────── API: Notebooks ────────────────

@app.route("/api/notebooks")
def api_notebook_list():
    nbs = notebook.list_notebooks()
    return jsonify(nbs)


@app.route("/api/notebooks", methods=["POST"])
def api_notebook_create():
    data = request.get_json(force=True)
    title = data.get("title", "Genel")
    nb = notebook.create_notebook(title)
    return jsonify(nb)


@app.route("/api/notebooks/<notebook_id>")
def api_notebook_load(notebook_id):
    nb = notebook.load_notebook(notebook_id)
    if not nb:
        return jsonify({"error": "Defter bulunamadı"}), 404
    return jsonify(nb)


@app.route("/api/notebooks/<notebook_id>", methods=["DELETE"])
def api_notebook_delete(notebook_id):
    ok = notebook.delete_notebook(notebook_id)
    return jsonify({"ok": ok})


@app.route("/api/notebooks/<notebook_id>/rename", methods=["POST"])
def api_notebook_rename(notebook_id):
    data = request.get_json(force=True)
    nb = notebook.rename_notebook(notebook_id, data.get("title", ""))
    return jsonify(nb)


@app.route("/api/notebooks/<notebook_id>/entries", methods=["POST"])
def api_notebook_add_entry(notebook_id):
    entry = request.get_json(force=True)
    nb = notebook.add_entry(notebook_id, entry)
    # Check if it was a duplicate (entries unchanged)
    return jsonify({"ok": True, "duplicate": False})


@app.route("/api/notebooks/<notebook_id>/entries/<int:index>", methods=["DELETE"])
def api_notebook_remove_entry(notebook_id, index):
    nb = notebook.remove_entry(notebook_id, index)
    return jsonify({"ok": True})


@app.route("/api/notebooks/<notebook_id>/entries/<int:index>/note", methods=["POST"])
def api_notebook_update_note(notebook_id, index):
    data = request.get_json(force=True)
    nb = notebook.update_entry_note(notebook_id, index, data.get("note", ""))
    return jsonify({"ok": True})


@app.route("/api/notebooks/<notebook_id>/export")
def api_notebook_export(notebook_id):
    fmt = request.args.get("format", "html")
    nb = notebook.load_notebook(notebook_id)
    if not nb:
        return jsonify({"error": "Defter bulunamadı"}), 404
    if fmt == "html":
        # export_html writes to file and returns path
        html_path = notebook.export_html(notebook_id)
        if html_path and html_path.exists():
            return send_file(str(html_path), mimetype="text/html; charset=utf-8",
                             as_attachment=True,
                             download_name=f"{nb['title']}.html")
    return jsonify({"error": "Export başarısız"}), 500


# ──────────────── API: DB Update ────────────────

@app.route("/api/update", methods=["POST"])
def api_update_db():
    """Trigger database update from acikkuran.com in background."""
    import tempfile, shutil
    from app.services.scraper import scrape_all

    result_holder = {"status": "running", "progress": ""}

    def _worker():
        try:
            tmp = Path(tempfile.gettempdir()) / "quran_tmp_web.db"
            if tmp.exists():
                tmp.unlink()
            def progress(c, t, m):
                result_holder["progress"] = f"{c}/{t} {m}"
            result = scrape_all(db_path=tmp, progress_cb=progress, log_cb=print)
            # swap DB
            _invalidate_conn()
            db_p = get_db_path()
            if db_p.exists():
                db_p.unlink()
            shutil.move(str(tmp), str(db_p))
            _invalidate_conn()
            result_holder["status"] = "done"
            result_holder["result"] = result
        except Exception as e:
            result_holder["status"] = "error"
            result_holder["error"] = str(e)

    threading.Thread(target=_worker, daemon=True).start()
    return jsonify({"ok": True, "status": "started"})


@app.route("/api/update/status")
def api_update_status():
    return jsonify({"status": "running"})  # simplified


def create_app():
    """Factory for external use."""
    return app


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--host", default="0.0.0.0")
    parser.add_argument("--port", type=int, default=8080)
    args = parser.parse_args()
    print(f"Açık Kur'an Web — http://{args.host}:{args.port}")
    app.run(host=args.host, port=args.port, debug=False)
