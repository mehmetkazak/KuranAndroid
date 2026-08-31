#!/usr/bin/env python3
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app.db.database import get_connection, get_db_path

db = Path(sys.argv[1]) if len(sys.argv) > 1 else get_db_path()
conn = get_connection(db)
try:
    sc = conn.execute("SELECT COUNT(*) as c FROM surahs").fetchone()["c"]
    ac = conn.execute("SELECT COUNT(*) as c FROM ayahs").fetchone()["c"]
    tc = conn.execute("SELECT COUNT(*) as c FROM translations WHERE author='Diyanet'").fetchone()["c"]
    wc = conn.execute("SELECT COUNT(*) as c FROM words").fetchone()["c"]
    print(f"DB: {db}")
    print(f"Sure: {sc} (beklenen 114) {'OK' if sc==114 else 'HATA'}")
    print(f"Ayet: {ac} (beklenen 6236) {'OK' if ac==6236 else 'HATA'}")
    print(f"Diyanet meal: {tc}")
    print(f"Kelime: {wc}")
    # sample
    row = conn.execute("SELECT a.arabic, a.transcription, t.text FROM ayahs a JOIN translations t ON t.ayah_id=a.id AND t.author='Diyanet' WHERE a.surah_id=25 AND a.ayah_number=30").fetchone()
    if row:
        print("\nÖrnek 25:30")
        print("Arapça:", row["arabic"][:60])
        print("Okunuş:", row["transcription"][:60])
        print("Meal:", row["text"][:80])
    # words sample
    w = conn.execute("SELECT COUNT(*) as c FROM words WHERE ayah_id IN (SELECT id FROM ayahs WHERE surah_id=25 AND ayah_number=30)").fetchone()["c"]
    print(f"25:30 kelime sayısı: {w}")
    if sc==114 and ac==6236:
        print("\nDOĞRULAMA BAŞARILI")
        sys.exit(0)
    else:
        print("\nDOĞRULAMA EKSİK")
        sys.exit(1)
finally:
    conn.close()
