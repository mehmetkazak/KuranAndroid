"""
Scraper modülü — hem tools/scrape.py hem de uygulama içi "Veritabanını Güncelle" butonu kullanır.
Kaynak: https://acikkuran.com/surahs.md + https://acikkuran.com/{s}/{a}.md
Parse: Arapça, Okunuş, Diyanet meali, Kelimeler
"""
import re
import time
import sqlite3
import requests
from pathlib import Path

BASE = "https://acikkuran.com"
HEADERS = {"User-Agent": "AcikKuran-Offline/1.0"}
TIMEOUT = 15
SLEEP = 0.0  # paralel modda bekleme yok, tekli modda 0.15
SLEEP_SINGLE = 0.15
RETRY = 3
PARALLEL_WORKERS = 16  # hızlı indirme için (15-20 arası ideal)

# --- HTTP helper ---
def fetch_text(url: str, retries: int = RETRY) -> str | None:
    for attempt in range(retries):
        try:
            r = requests.get(url, headers=HEADERS, timeout=TIMEOUT)
            if r.status_code == 200:
                r.encoding = "utf-8"
                return r.text
            # 404 -> not retry
            if r.status_code == 404:
                return None
        except Exception:
            pass
        if attempt < retries - 1:
            time.sleep(0.5 * (attempt + 1))
    return None

# --- Parse surahs.md ---
def parse_surahs_md(text: str):
    """
    Surahs.md tablosunu parse et.
    | # | Sure | Arapça | Anlamı | Ayet | Mushaf sayfası |
    """
    surahs = []
    for line in text.splitlines():
        line = line.strip()
        if not line.startswith("|"):
            continue
        # skip header & separator
        if line.startswith("| #") or line.startswith("|---"):
            continue
        # split by |
        parts = [p.strip() for p in line.split("|")]
        # parts[0] empty due leading |, parts[-1] empty trailing |
        # expected: ['', '1', '[Fatiha](...)', '...', 'Açılış', '7', '1', '']
        if len(parts) < 7:
            continue
        try:
            sid = int(parts[1].strip())
        except:
            continue
        # parts[2] is [Name](url)
        m = re.search(r"\[([^\]]+)\]", parts[2])
        name_tr = m.group(1) if m else parts[2]
        # slug from URL
        slug_m = re.search(r"https://acikkuran\.com/([a-z0-9\-]+)-suresi\.md", parts[2])
        slug = slug_m.group(1) if slug_m else name_tr.lower().replace(" ", "-")
        name_ar = parts[3].strip()
        meaning = parts[4].strip()
        try:
            ayah_count = int(parts[5].strip())
        except:
            ayah_count = 0
        try:
            mushaf_page = int(parts[6].strip())
        except:
            mushaf_page = None
        surahs.append({
            "id": sid,
            "slug": slug,
            "name_tr": name_tr,
            "name_ar": name_ar,
            "meaning": meaning,
            "ayah_count": ayah_count,
            "mushaf_page": mushaf_page,
        })
    return surahs

# --- Parse single ayah md ---
def parse_ayah_md(text: str):
    """
    Returns dict: arabic, transcription, diyanet_text, diyanet_footnotes, juz, page, words[]
    """
    result = {
        "arabic": "",
        "transcription": "",
        "diyanet_text": "",
        "footnotes": "",
        "juz": None,
        "page": None,
        "words": [],
        "translations": {}
    }
    if not text:
        return result

    # juz / page from metadata line: **Cüz:** 19 · **Mushaf sayfası:** 361
    m = re.search(r"\*\*Cüz:\*\*\s*(\d+)", text)
    if m:
        result["juz"] = int(m.group(1))
    m = re.search(r"\*\*Mushaf sayfası:\*\*\s*(\d+)", text)
    if m:
        result["page"] = int(m.group(1))

    # Helper to extract section between headings
    def section_between(start_marker: str, end_markers: list[str]) -> str:
        # find start_marker line
        idx = text.find(start_marker)
        if idx == -1:
            return ""
        # content starts after the heading line's newline
        start = text.find("\n", idx)
        if start == -1:
            return ""
        start += 1
        # find nearest next marker after start
        end = len(text)
        for em in end_markers:
            pos = text.find(em, start)
            if pos != -1 and pos < end:
                end = pos
        return text[start:end].strip()

    # Arapça
    arabic_sec = section_between("## Arapça", ["## Okunuş", "## Çeviriler", "## Kelimeler", "---"])
    # first non-empty line that looks like Arabic
    for ln in arabic_sec.splitlines():
        ln = ln.strip()
        if ln and not ln.startswith("_") and not ln.startswith("-"):
            # contains Arabic characters?
            if any('\u0600' <= c <= '\u06FF' for c in ln):
                result["arabic"] = ln
                break
    # Okunuş
    okunus_sec = section_between("## Okunuş", ["## Çeviriler", "## Kelimeler", "---"])
    for ln in okunus_sec.splitlines():
        ln = ln.strip()
        if ln and not ln.startswith("_") and not ln.startswith("-"):
            result["transcription"] = ln
            break

    # Çeviriler -> tüm mealler (çoklu meal desteği)
    # Diyanet ve diğer yazarları parse et
    translations = {}
    ceviri_sec = section_between("## Çeviriler", ["## Kelimeler", "\n---\n", "Önceki:", "Alındığı tarih"])
    if ceviri_sec:
        # her ### başlığı bir yazar
        # ceviri_sec içinde "\n### " ile böl
        blocks = ceviri_sec.split("\n### ")
        for block in blocks:
            block = block.strip()
            if not block:
                continue
            # ilk satır yazar adı, sonrası meal
            lines = block.splitlines()
            if not lines:
                continue
            # başlık satırında "### " olmayabilir (ilk blokta "### " atıldı)
            author = lines[0].strip().lstrip("#").strip()
            # bazı başlıklar "### Diyanet İşleri — Kur'an-ı Kerim Türkçe Meali" gibi uzun — tamamını author olarak sakla
            # kısa anahtar için ilk parça
            if not author:
                continue
            # meal metni: yazar satırından sonraki kısım
            meal_start = block.find("\n")
            meal_block = block[meal_start+1:].strip() if meal_start != -1 else ""
            text_only = meal_block
            footnotes = ""
            if "_Dipnotlar_" in meal_block:
                parts = meal_block.split("_Dipnotlar_")
                text_only = parts[0].strip()
                fn = parts[1].strip()
                fn_lines = []
                for l in fn.splitlines():
                    l = l.strip()
                    if l.startswith("- "):
                        l = l[2:]
                    if l:
                        fn_lines.append(l)
                footnotes = "\n".join(fn_lines)
            if text_only:
                translations[author] = {"text": text_only, "footnotes": footnotes}
        # Diyanet'i bul — anahtar "Diyanet İşleri" içeren
        for k, v in translations.items():
            if "Diyanet" in k:
                result["diyanet_text"] = v["text"]
                result["footnotes"] = v["footnotes"]
                break
        result["translations"] = translations
        # fallback: Diyanet yoksa ilk meal
        if not result["diyanet_text"] and translations:
            first = next(iter(translations.values()))
            result["diyanet_text"] = first["text"]
            result["footnotes"] = first["footnotes"]
    else:
        # eski mantık fallback (Çeviriler sekmesi yoksa)
        diyanet_header = "### Diyanet İşleri"
        idx = text.find(diyanet_header)
        if idx != -1:
            block_start = text.find("\n", idx)
            if block_start != -1:
                block_start += 1
                next_h3 = text.find("\n### ", block_start)
                next_h2 = text.find("\n## Kelimeler", block_start)
                end = len(text)
                if next_h3 != -1:
                    end = min(end, next_h3)
                if next_h2 != -1:
                    end = min(end, next_h2)
                block = text[block_start:end].strip()
                if "_Dipnotlar_" in block:
                    parts = block.split("_Dipnotlar_")
                    result["diyanet_text"] = parts[0].strip()
                    fn = parts[1].strip()
                    fn_lines = []
                    for l in fn.splitlines():
                        l = l.strip()
                        if l.startswith("- "):
                            l = l[2:]
                        if l:
                            fn_lines.append(l)
                    result["footnotes"] = "\n".join(fn_lines)
                else:
                    result["diyanet_text"] = block
                    result["footnotes"] = ""
        result["translations"] = translations if "translations" in locals() else {}

    # Kelimeler table — "---" tek başına ayırıcıdır, tablonun "|---|---|" satırındaki "---" ile karışmamalı
    kelime_sec = section_between("## Kelimeler", ["\n---\n", "Önceki:", "Alındığı tarih", "---\nÖnceki"])
    words = []
    for line in kelime_sec.splitlines():
        line = line.strip()
        if not line.startswith("|"):
            continue
        if line.startswith("| #") or line.startswith("|---"):
            continue
        # split | # | kelime | anlam | kök |
        parts = [p.strip() for p in line.split("|")]
        # ['', '#', 'kelime', 'anlam', 'kök', '']
        if len(parts) < 5:
            continue
        # parts[2] is like "وَقَالَ — ve kale"
        raw_kelime = parts[2]
        anlam = parts[3]
        kok = parts[4] if len(parts) > 4 else ""
        # split arabic and translit by —
        if "—" in raw_kelime:
            ar, tr = raw_kelime.split("—", 1)
            ar = ar.strip()
            tr = tr.strip()
        else:
            ar = raw_kelime.strip()
            tr = ""
        # position
        try:
            pos = int(parts[1].strip())
        except:
            pos = len(words) + 1
        words.append({"position": pos, "arabic": ar, "translit": tr, "meaning": anlam, "root": kok})
    result["words"] = words
    return result

# --- DB helpers for scraper ---
def ensure_schema(conn):
    schema_path = Path(__file__).resolve().parents[1] / "db" / "schema.sql"
    conn.executescript(schema_path.read_text(encoding="utf-8"))

def upsert_surah(conn, s):
    conn.execute("""
        INSERT INTO surahs (id, slug, name_tr, name_ar, meaning, ayah_count, mushaf_page)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        ON CONFLICT(id) DO UPDATE SET slug=excluded.slug, name_tr=excluded.name_tr, name_ar=excluded.name_ar, meaning=excluded.meaning, ayah_count=excluded.ayah_count, mushaf_page=excluded.mushaf_page
    """, (s["id"], s["slug"], s["name_tr"], s["name_ar"], s["meaning"], s["ayah_count"], s["mushaf_page"]))

def upsert_ayah(conn, surah_id, ayah_number, parsed):
    # insert or get ayah
    cur = conn.execute("SELECT id FROM ayahs WHERE surah_id=? AND ayah_number=?", (surah_id, ayah_number))
    row = cur.fetchone()
    if row:
        ayah_id = row[0]
        conn.execute("UPDATE ayahs SET arabic=?, transcription=?, page=?, juz=? WHERE id=?",
                     (parsed["arabic"], parsed["transcription"], parsed["page"], parsed["juz"], ayah_id))
    else:
        cur = conn.execute("INSERT INTO ayahs (surah_id, ayah_number, arabic, transcription, page, juz) VALUES (?,?,?,?,?,?)",
                           (surah_id, ayah_number, parsed["arabic"], parsed["transcription"], parsed["page"], parsed["juz"]))
        ayah_id = cur.lastrowid
    # Tüm mealler (çoklu meal): translations dict varsa hepsi, yoksa Diyanet fallback
    trans_dict = parsed.get("translations") or {}
    if trans_dict:
        for author, vals in trans_dict.items():
            txt = vals.get("text", "").strip() if isinstance(vals, dict) else str(vals).strip()
            fn = vals.get("footnotes", "") if isinstance(vals, dict) else ""
            if not txt:
                continue
            # normalize author: "Diyanet İşleri — Kur'an-ı Kerim Türkçe Meali" -> "Diyanet"
            norm = "Diyanet" if "Diyanet" in author else author
            # aşırı uzun author adlarını kısalt ama orijinali de sakla? şu an norm'u sakla
            conn.execute("""
                INSERT INTO translations (ayah_id, author, text, footnotes)
                VALUES (?, ?, ?, ?)
                ON CONFLICT(ayah_id, author) DO UPDATE SET text=excluded.text, footnotes=excluded.footnotes
            """, (ayah_id, norm, txt, fn))
            # orijinal uzun ad da ayrı satır olarak sakla (isteğe bağlı arama için)
            if norm != author and "Diyanet" not in author:
                conn.execute("""
                    INSERT INTO translations (ayah_id, author, text, footnotes)
                    VALUES (?, ?, ?, ?)
                    ON CONFLICT(ayah_id, author) DO UPDATE SET text=excluded.text, footnotes=excluded.footnotes
                """, (ayah_id, author, txt, fn))
    elif parsed["diyanet_text"]:
        conn.execute("""
            INSERT INTO translations (ayah_id, author, text, footnotes)
            VALUES (?, 'Diyanet', ?, ?)
            ON CONFLICT(ayah_id, author) DO UPDATE SET text=excluded.text, footnotes=excluded.footnotes
        """, (ayah_id, parsed["diyanet_text"], parsed["footnotes"]))
    # words: delete then insert
    conn.execute("DELETE FROM words WHERE ayah_id=?", (ayah_id,))
    for w in parsed["words"]:
        conn.execute("INSERT INTO words (ayah_id, position, arabic, translit, meaning, root) VALUES (?,?,?,?,?,?)",
                     (ayah_id, w["position"], w["arabic"], w["translit"], w["meaning"], w["root"]))
    return ayah_id

def scrape_all(db_path: Path | None = None, progress_cb=None, log_cb=None):
    """
    Full scrape: surahs.md + all ayahs.
    progress_cb(current, total, msg) optional, log_cb(msg)
    """
    from app.db.database import get_connection
    db = Path(db_path) if db_path else Path(__file__).resolve().parents[2] / "data" / "quran.db"
    db.parent.mkdir(parents=True, exist_ok=True)

    def log(msg):
        if log_cb:
            log_cb(msg)
        else:
            print(msg)

    log(f"DB: {db}")
    conn = get_connection(db)
    ensure_schema(conn)

    # 1. surahs
    log("surahs.md indiriliyor...")
    text = fetch_text(f"{BASE}/surahs.md")
    if not text:
        raise RuntimeError("surahs.md indirilemedi")
    surahs = parse_surahs_md(text)
    log(f"{len(surahs)} sure bulundu")
    for s in surahs:
        upsert_surah(conn, s)
    conn.commit()

    # 2. ayahs — resume aware: skip existing ayahs with Diyanet meal (çoklu meal için geliştirildi)
    total = sum(s["ayah_count"] for s in surahs)
    current = 0
    skipped = 0
    # çoklu meal kontrolü: eğer DB'de az yazar varsa toplu meali tamamla
    try:
        author_cnt = conn.execute("SELECT COUNT(DISTINCT author) FROM translations").fetchone()[0] or 0
    except Exception:
        author_cnt = 0
    need_multi = author_cnt < 5  # sadece Diyanet varsa (1) tüm mealleri çek
    if need_multi:
        log(f"Çoklu meal tespit edilmedi ({author_cnt} yazar) — tüm mealler indirilecek")
    # Hızlı paralel indirme: ThreadPoolExecutor ile ayetleri eşzamanlı çek
    import concurrent.futures

    to_fetch = []
    for s in surahs:
        sid = s["id"]
        for a in range(1, s["ayah_count"] + 1):
            current += 1
            if not need_multi:
                cur = conn.execute("SELECT t.text FROM ayahs ay JOIN translations t ON t.ayah_id=ay.id AND t.author='Diyanet' WHERE ay.surah_id=? AND ay.ayah_number=?", (sid, a))
                if cur.fetchone():
                    cnt = conn.execute("SELECT COUNT(*) FROM translations WHERE ayah_id IN (SELECT id FROM ayahs WHERE surah_id=? AND ayah_number=?)", (sid, a)).fetchone()[0]
                    if cnt >= 3:
                        skipped += 1
                        if progress_cb:
                            progress_cb(current, total, f"{sid}/{a} zaten var, atlanıyor...")
                        if current % 500 == 0:
                            log(f"{current}/{total} kontrol edildi, {skipped} atlandı")
                        continue
            to_fetch.append((sid, a))

    total_to_fetch = len(to_fetch)
    if total_to_fetch == 0:
        log(f"Atlanan (zaten var): {skipped}/{total} — indirilecek yok")
    else:
        log(f"Paralel indirme başlıyor: {total_to_fetch} ayet, {PARALLEL_WORKERS} işçi (atlanan {skipped})")
        fetched = 0
        # ThreadPool ile fetch et, ana thread'de DB'ye yaz (SQLite thread-safe değil)
        def fetch_one(item):
            sid, ano = item
            url = f"{BASE}/{sid}/{ano}.md"
            txt = fetch_text(url)
            if txt is None:
                return (sid, ano, None)
            parsed = parse_ayah_md(txt)
            return (sid, ano, parsed)

        # SLEEP'i paralel modda 0 yap, tekli modda zaten yukarıda atlandı
        with concurrent.futures.ThreadPoolExecutor(max_workers=PARALLEL_WORKERS) as executor:
            future_to_item = {executor.submit(fetch_one, item): item for item in to_fetch}
            for future in concurrent.futures.as_completed(future_to_item):
                sid, ano = future_to_item[future]
                fetched += 1
                if progress_cb:
                    # progress'i total üzerinden göster (atlanan + fetched)
                    prog = skipped + fetched
                    progress_cb(prog, total, f"{sid}/{ano} indirildi ({fetched}/{total_to_fetch})")
                try:
                    res = future.result()
                    _, _, parsed = res
                    if parsed is None:
                        log(f"UYARI: {sid}/{ano} alınamadı")
                        continue
                    upsert_ayah(conn, sid, ano, parsed)
                    if fetched % 100 == 0:
                        conn.commit()
                        log(f"{fetched}/{total_to_fetch} ayet işlendi (atlanan {skipped})")
                except Exception as e:
                    log(f"Hata {sid}/{ano}: {e}")
        conn.commit()
        log(f"Paralel tamamlandı: {fetched}/{total_to_fetch} indirildi, atlanan {skipped}")
    log(f"Atlanan (zaten var): {skipped}/{total}")
    conn.commit()
    # FTS index yenile (metin içi arama için)
    try:
        from app.db.database import rebuild_fts
        rebuild_fts(conn)
        log("FTS indeksi yenilendi")
    except Exception as e:
        log(f"FTS hatası: {e}")
    # verify
    cur = conn.execute("SELECT COUNT(*) FROM surahs")
    sc = cur.fetchone()[0]
    cur = conn.execute("SELECT COUNT(*) FROM ayahs")
    ac = cur.fetchone()[0]
    cur = conn.execute("SELECT COUNT(*) FROM translations WHERE author='Diyanet'")
    tc = cur.fetchone()[0]
    conn.close()
    log(f"Tamamlandı: {sc} sure, {ac} ayet, {tc} Diyanet meali")
    return {"surahs": sc, "ayahs": ac, "translations": tc}
