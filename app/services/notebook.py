import json
import re
import sys
import uuid
from pathlib import Path
from datetime import datetime, timezone
from html import escape as _esc

def _get_notebook_base() -> Path:
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent / "data" / "notebooks"
    return Path(__file__).resolve().parents[2] / "data" / "notebooks"

DEFAULT_DIR = _get_notebook_base()

def _ensure_dir(notebook_dir: Path | None = None):
    d = Path(notebook_dir) if notebook_dir else DEFAULT_DIR
    d.mkdir(parents=True, exist_ok=True)
    return d

def _now_iso():
    return datetime.now(timezone.utc).astimezone().isoformat()

def _sanitize_filename(name: str) -> str:
    name = name.strip()
    name = re.sub(r'[\\/:*?"<>|]', "_", name)
    name = name.strip().rstrip(".")
    if not name:
        name = "Genel"
    if len(name) > 80:
        name = name[:80]
    return name

def _html_path_for_title(title: str, notebook_dir: Path | None = None) -> Path:
    d = _ensure_dir(notebook_dir)
    safe = _sanitize_filename(title)
    return d / f"{safe}.html"

# --- JSON core ---

def list_notebooks(notebook_dir: Path | None = None):
    d = _ensure_dir(notebook_dir)
    result = []
    for p in d.glob("*.json"):
        try:
            data = json.loads(p.read_text(encoding="utf-8"))
            result.append(data)
        except Exception:
            continue
    result.sort(key=lambda x: x.get("updated_at", ""), reverse=True)
    return result

def load_notebook(notebook_id: str, notebook_dir: Path | None = None):
    d = _ensure_dir(notebook_dir)
    p = d / f"{notebook_id}.json"
    if not p.exists():
        return None
    return json.loads(p.read_text(encoding="utf-8"))

def create_notebook(title: str, notebook_dir: Path | None = None):
    d = _ensure_dir(notebook_dir)
    nid = uuid.uuid4().hex[:8]
    data = {
        "id": nid,
        "title": title.strip() or "Genel",
        "created_at": _now_iso(),
        "updated_at": _now_iso(),
        "entries": []
    }
    p = d / f"{nid}.json"
    p.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    return data

def save_notebook(data: dict, notebook_dir: Path | None = None):
    d = _ensure_dir(notebook_dir)
    data["updated_at"] = _now_iso()
    p = d / f"{data['id']}.json"
    p.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    # Auto-export HTML on every save
    try:
        export_html(data["id"], notebook_dir=notebook_dir)
    except Exception as e:
        print(f"HTML export hatası: {e}")
    return data

def delete_notebook(notebook_id: str, notebook_dir: Path | None = None) -> bool:
    d = _ensure_dir(notebook_dir)
    nb = load_notebook(notebook_id, notebook_dir)
    title = nb["title"] if nb else None
    p = d / f"{notebook_id}.json"
    ok = False
    if p.exists():
        p.unlink()
        ok = True
    # Delete HTML export files
    if title:
        hp = _html_path_for_title(title, notebook_dir)
        if hp.exists():
            hp.unlink()
    # Also delete any stale HTML with the notebook ID
    for f in d.glob(f"{notebook_id}*.html"):
        try:
            f.unlink()
        except Exception:
            pass
    return ok

def add_entry(notebook_id: str, entry: dict, notebook_dir: Path | None = None):
    nb = load_notebook(notebook_id, notebook_dir)
    if nb is None:
        raise FileNotFoundError(f"Notebook {notebook_id} not found")
    # Duplicate check
    ref = entry.get("ref")
    sid = entry.get("surah_id")
    ano = entry.get("ayah_number")
    for e in nb["entries"]:
        if ref and e.get("ref") == ref:
            return nb
        if sid is not None and ano is not None and e.get("surah_id") == sid and e.get("ayah_number") == ano:
            return nb
    entry = dict(entry)
    entry.setdefault("added_at", _now_iso())
    entry.setdefault("note", "")
    entry.setdefault("words", [])
    nb["entries"].append(entry)
    return save_notebook(nb, notebook_dir)

def remove_entry(notebook_id: str, index: int, notebook_dir: Path | None = None):
    nb = load_notebook(notebook_id, notebook_dir)
    if nb is None:
        raise FileNotFoundError(notebook_id)
    if 0 <= index < len(nb["entries"]):
        nb["entries"].pop(index)
        return save_notebook(nb, notebook_dir)
    return nb

def update_entry_note(notebook_id: str, index: int, note: str, notebook_dir: Path | None = None):
    nb = load_notebook(notebook_id, notebook_dir)
    if nb is None:
        raise FileNotFoundError(notebook_id)
    if 0 <= index < len(nb["entries"]):
        nb["entries"][index]["note"] = note
        return save_notebook(nb, notebook_dir)
    return nb

def rename_notebook(notebook_id: str, new_title: str, notebook_dir: Path | None = None):
    nb = load_notebook(notebook_id, notebook_dir)
    if nb is None:
        raise FileNotFoundError(notebook_id)
    old_title = nb["title"]
    new_title = new_title.strip() or nb["title"]
    if new_title == old_title:
        return nb
    # Delete old HTML export
    d = _ensure_dir(notebook_dir)
    old_html = _html_path_for_title(old_title, notebook_dir) if old_title else None
    nb["title"] = new_title
    result = save_notebook(nb, notebook_dir)
    # Clean up old HTML if name changed
    if old_html and old_html.exists() and old_html != _html_path_for_title(new_title, notebook_dir):
        try:
            old_html.unlink()
        except Exception:
            pass
    return result

# --- HTML export ---

def export_html(notebook_id: str, notebook_dir: Path | None = None) -> Path | None:
    """
    Not defterini .html olarak kaydeder.
    Mobil uyumlu, RTL destekli, yazdırılabilir.
    """
    nb = load_notebook(notebook_id, notebook_dir)
    if nb is None:
        return None
    d = _ensure_dir(notebook_dir)
    html_path = _html_path_for_title(nb["title"], notebook_dir)

    title = _esc(nb.get("title", "Not Defteri"))
    created = _esc(nb.get("created_at", ""))
    updated = _esc(nb.get("updated_at", ""))
    count = len(nb.get("entries", []))

    entries_html = ""
    for idx, e in enumerate(nb.get("entries", []), 1):
        ref = _esc(e.get("ref", ""))
        surah_name = _esc(e.get("surah_name", ""))
        sid = e.get("surah_id", "")
        ano = e.get("ayah_number", "")
        arabic = _esc(e.get("arabic", ""))
        transcription = _esc(e.get("transcription", ""))
        translation = _esc(e.get("translation", ""))
        note = _esc(e.get("note", ""))
        source = e.get("source", f"https://acikkuran.com/{sid}/{ano}")
        source_esc = _esc(source)

        words = e.get("words") or []
        words_rows = ""
        for w in words:
            words_rows += f"""<tr>
                <td>{_esc(w.get('arabic', ''))}</td>
                <td>{_esc(w.get('translit', ''))}</td>
                <td>{_esc(w.get('meaning', ''))}</td>
                <td>{_esc(w.get('root', ''))}</td>
            </tr>"""

        words_section = ""
        if words:
            words_section = f"""
            <div class="words-label">Kelime Meali:</div>
            <table class="words-table">
              <thead><tr>
                <th>Kelime (Arapça)</th><th>Okunuş</th><th>Anlam</th><th>Kök</th>
              </tr></thead>
              <tbody>{words_rows}</tbody>
            </table>"""

        note_section = ""
        if note:
            note_section = f'<div class="note"><strong>Not:</strong> {note}</div>'

        entries_html += f"""
        <div class="ayah">
          <h2>{idx}. {surah_name} {ref} ({sid}:{ano})</h2>
          <div class="arabic">{arabic}</div>
          <div class="transcription">{transcription}</div>
          <div class="translation">"{translation}"</div>
          <div class="source">Kaynak: <a href="{source_esc}">{source_esc}</a> • Diyanet İşleri • Açık Kur'an CC BY-NC-SA 4.0</div>
          {words_section}
          {note_section}
        </div>
        <hr>"""

    if not entries_html:
        entries_html = '<p style="text-align:center;color:#888">Bu defter boş.</p>'

    html = f"""<!DOCTYPE html>
<html lang="tr">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>{title} — Açık Kur'an Not Defteri</title>
<style>
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  body {{ font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif; background: #0d1117; color: #e6edf3; padding: 16px; max-width: 800px; margin: 0 auto; }}
  h1 {{ text-align: center; margin-bottom: 8px; font-size: 22px; }}
  .meta {{ text-align: center; color: #8b949e; font-size: 13px; margin-bottom: 24px; }}
  .ayah {{ margin-bottom: 20px; padding: 16px; background: #161b22; border-radius: 8px; border: 1px solid #30363d; }}
  .ayah h2 {{ font-size: 14px; color: #8b949e; margin-bottom: 8px; }}
  .arabic {{ font-size: 24px; line-height: 1.8; text-align: right; direction: rtl; font-family: 'Amiri', serif; margin-bottom: 8px; }}
  .transcription {{ font-size: 13px; color: #8b949e; font-style: italic; margin-bottom: 6px; }}
  .translation {{ font-size: 15px; line-height: 1.6; margin-bottom: 8px; }}
  .source {{ font-size: 11px; color: #6e7681; margin-bottom: 8px; }}
  .source a {{ color: #58a6ff; text-decoration: none; }}
  .words-label {{ font-size: 13px; font-weight: 600; color: #8b949e; margin: 8px 0 4px; }}
  .words-table {{ width: 100%; border-collapse: collapse; font-size: 13px; margin-bottom: 8px; }}
  .words-table th {{ background: #21262d; padding: 6px 8px; text-align: left; font-size: 11px; color: #8b949e; }}
  .words-table td {{ padding: 5px 8px; border-bottom: 1px solid #30363d; }}
  .note {{ font-size: 13px; color: #8b949e; font-style: italic; margin-top: 6px; }}
  hr {{ border: none; border-top: 1px solid #30363d; margin: 16px 0; }}
  .footer {{ text-align: center; color: #6e7681; font-size: 11px; margin-top: 24px; }}
  @media print {{
    body {{ background: #fff; color: #000; }}
    .ayah {{ border-color: #ccc; background: #f9f9f9; }}
    .arabic {{ color: #000; }}
    .transcription {{ color: #555; }}
    .translation {{ color: #222; }}
    .words-table th {{ background: #eee; color: #333; }}
    .words-table td {{ border-color: #ccc; }}
  }}
</style>
</head>
<body>
  <h1>{title}</h1>
  <div class="meta">Oluşturulma: {created} • Güncelleme: {updated} • {count} ayet</div>
  {entries_html}
  <div class="footer">Açık Kur'an CC BY-NC-SA 4.0 — https://acikkuran.com</div>
</body>
</html>"""

    html_path.write_text(html, encoding="utf-8")
    return html_path


def get_export_path(notebook_id: str, notebook_dir: Path | None = None) -> Path | None:
    nb = load_notebook(notebook_id, notebook_dir)
    if not nb:
        return None
    p = _html_path_for_title(nb["title"], notebook_dir)
    return p if p.exists() else None


# Legacy aliases for backward compatibility
def export_docx(notebook_id: str, notebook_dir: Path | None = None) -> Path | None:
    """Legacy: now exports HTML instead of docx."""
    return export_html(notebook_id, notebook_dir)


def get_docx_path(notebook_id: str, notebook_dir: Path | None = None) -> Path | None:
    """Legacy: returns HTML export path."""
    return get_export_path(notebook_id, notebook_dir)
