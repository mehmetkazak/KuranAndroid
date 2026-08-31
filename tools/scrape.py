#!/usr/bin/env python3
"""Build-time scraper: .md -> data/quran.db"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.services.scraper import scrape_all

if __name__ == "__main__":
    db = Path(__file__).resolve().parents[1] / "data" / "quran.db"
    # allow custom path via arg
    if len(sys.argv) > 1:
        db = Path(sys.argv[1])
    print(f"Scrape başlıyor -> {db}")
    try:
        result = scrape_all(db_path=db, log_cb=print, progress_cb=lambda c,t,m: print(f"[{c}/{t}] {m}") if c % 50 == 0 else None)
        print("SONUÇ:", result)
    except Exception as e:
        print("HATA:", e)
        import traceback; traceback.print_exc()
        sys.exit(1)
