# context.md — Açık Kur'an Offline Masaüstü — Proje Hafızası

> Bu dosya programın tek hafızasıdır. Tüm özellikler, kararlar, mimari ve değişiklikler buraya kaydedilir ve her güncellemede güncel tutulur.
> Son güncelleme: 2026-08-31

---

## 1. Proje Özeti
`https://acikkuran.com` üzerindeki 114 sure / 6236 ayetin tamamını yerel SQLite veritabanında tutup tamamen offline çalışan uygulama. **İki mod:** (1) Masaüstü: Python + CustomTkinter + Windows exe, (2) Web/Android: Flask + responsive HTML — her cihazda tarayıcıda çalışır (Android Termux dahil).

## 2. Onaylı Kararlar
| # | Konu | Karar |
|---|------|-------|
| 1a | Masaüstü | **Python + CustomTkinter + SQLite**. Paketleme: `PyInstaller --windowed` ile tek exe |
| 1b | Web/Android | **Flask + responsive HTML + SQLite**. `python run_web.py` → `http://localhost:8080`. Mobil uyumlu SPA, HTML5 ses, HTML not defteri export. Termux'ta Android'de çalışır |
| 2 | Meal | **Diyanet İşleri — Kur'an-ı Kerim Türkçe Meali** (tek-ayet `.md` içindeki `### Diyanet İşleri` başlığı). Fallback: Erhan Aktaş bulunamazsa |
| 3 | Arapça + Okunuş | **Her ikisi de DB'de** (`ayahs.arabic`, `ayahs.transcription`) |
| 4 | Kelime Meali | **Dahil** — `## Kelimeler` tablosu (`words` tablosu: `arabic | translit | meaning | root`). Ayet kartında daraltılabilir tablo |
| 5 | Not Defterleri | `data/notebooks/*.json` kaynak + **HTML export** (docx yerine). Masaüstünde legacy docx compat korundu. Web'de: API ile CRUD, HTML export mobil uyumlu, RTL destekli, yazdırılabilir. Mükerrer engeli, kelime meali dahil |
| 6 | Kopyalama Formatı | **Arapça + Okunuş + Meal + Kaynak** birlikte (Diyanet, sure:ayet, URL, CC BY-NC-SA 4.0 atıf) |
| 7 | Arayüz Dili | **Türkçe** |
| 8 | Güncelleme | Uygulama içinde **“Veritabanını Güncelle (internet gerekir)”** butonu — scraper'ı tetikler |
| 9 | Veri Kaynağı | `https://acikkuran.com/{s}/{a}.md` (short numeric) + `https://acikkuran.com/surahs.md` ve `https://acikkuran.com/{slug}-suresi.md`. `api.acikkuran.com` yedek |
| 10 | Lisans | CC BY-NC-SA 4.0 — her kopyada çevirmen + kaynak zorunlu, ticari kullanım yok |
| 11 | Çoklu Meal / Arama / Ses | **Hepsi aktif** — Üstte `Meal:` dropdown (47 meal), arama FTS5, ses: masaüstünde `pygame`, web'de HTML5 `<audio>` elementi |

## 3. Özellik Listesi (v1)
- [x] **Veritabanı (offline)**: `data/quran.db` — 114 sure, 6236 ayet, Diyanet meali, kelimeler — `verify 114/6236/77429`
- [x] **Scraper**: `tools/scrape.py` — `.md` parse, **paralel 16 işçi** (~3× hız, 6236 ayet ~7-8dk), retry 3, çoklu meal (47) + FTS, `SLEEP=0`
- [x] **Sure Listesi**: sol panel, 114 sure, ayet sayısı + mushaf sayfası, isme göre filtre
- [x] **Ayet Görünümü**: orta panel — Arapça (RTL büyük), Okunuş (italik), Diyanet Meal, dipnotlar, `[Kelime Meali ▾]` + **ayet `▶ Dinle`** (Alafasy)
- [x] **Arama**: üst bar `25/30` (`/ : , . -`) + metin (`rahman`) — FTS5 `ayahs_fts`, canlı öneri (8 sonuç), highlight
- [x] **Kopyala**: her ayet kartında `[Kopyala]` — clipboard formatı (bkz §6). Ayrıca `[Not defterine ekle ▾]`
- [x] **Not Defterleri**: JSON + HTML export — masaüstünde `export_docx` (legacy), web'de API ile CRUD + HTML export (mobil uyumlu, RTL, yazdırılabilir), mükerrer engeli, kelime meali dahil
- [x] **Veritabanını Güncelle**: toolbar butonu — arka plan thread, **paralel** progress, atomik replace, FTS yenileme
- [x] **Çoklu Meal**: üstte `Meal:` dropdown — 47 meal (`translations` tablosu), `get_authors()`, fallback Diyanet, ayet kartı meal değişimi anında
- [x] **Ses**: `data/audios/{003}.mp3` + `data/audios/{003}{003}.mp3` (ayet) — masaüstünde `pygame`, web'de HTML5 `<audio>` + API ile indirme/çalma (Alafasy 128kbps, `everyayah.com`, lazy)
- [ ] **Paketleme**: `PyInstaller` exe, `requirements.txt` ile kurulum

### v2 / İsteğe Bağlı
- Kök sözlüğü ve mushaf sayfası görünümü (acikkuran.com/root, /page)
- Kelime mealiyle kopyala ikinci butonu
- Koyu/açık tema, yazı boyutu

## 4. Mimari
```
Kuran/
├── context.md                 # ← bu dosya (hafıza)
├── README.md
├── requirements.txt           # + python-docx + pygame
├── .gitignore
├── run_web.py                 # Web modu giriş noktası (Android / her cihaz)
├── requirements.txt           # flask + requests (web modu)
├── app/
│   ├── main.py                # CustomTkinter entry (masaüstü modu)
│   ├── db/
│   │   ├── schema.sql         # surahs, ayahs, translations, words, ayahs_fts (FTS5)
│   │   └── database.py        # sqlite wrapper, get_authors(), search_ayahs(), rebuild_fts(), ensure_fts()
│   ├── services/
│   │   ├── search.py          # parse_surah_ayah("25/30") -> (25,30)
│   │   ├── clipboard.py       # format_ayah_for_clipboard() + copy()
│   │   ├── notebook.py        # JSON CRUD + HTML export (docx compatlegacy), mükerrer engeli, words dahil
│   │   ├── scraper.py         # .md parse (tüm mealler), FTS rebuild, çoklu meal upsert, paralel 16 işçi
│   │   └── sound.py           # pygame ses (masaüstü) + dosya sunma (web)
│   ├── web/
│   │   ├── __init__.py
│   │   ├── server.py          # Flask API: 20 endpoint, ses sunma, notebook CRUD, arama, DB güncelleme
│   │   ├── templates/
│   │   │   └── index.html     # Mobil uyumlu SPA (tek sayfa, responsive, RTL, HTML5 audio)
│   │   └── static/
│   │       └── style.css      # Mobile-first CSS (dark theme, 600px breakpoint)
│   └── ui/
│       ├── main_window.py     # Masaüstü: Meal dropdown + FTS arama + ses
│       ├── surah_list.py
│       ├── ayah_view.py       # font cache + kelime tablosu + ayet ▶ Dinle
│       ├── notebook_view.py   # Masaüstü not defteri paneli
│       └── settings.py
├── tools/
│   ├── scrape.py              # build-time ilk DB üretimi (çoklu meal + FTS)
│   └── verify.py              # 114/6236 count check
└── data/
    ├── quran.db               # offline DB (release'e dahil)
    ├── audios/{003}.mp3       # sure sesleri (lazy download)
    ├── audios/{003}{003}.mp3  # ayet sesleri (lazy, Alafasy)
    └── notebooks/*.json + *.html  # json kaynak, HTML çıktısı
```

## 5. Veritabanı Şeması
`app/db/schema.sql` — ayrıntı için dosyaya bak. Özet:
- `surahs(id PK, slug UNIQUE, name_tr, name_ar, meaning, ayah_count, mushaf_page)`
- `ayahs(id PK AUTOINC, surah_id FK, ayah_number, arabic, transcription, page, juz, UNIQUE(surah_id, ayah_number))`
- `translations(ayah_id FK, author PK, text, footnotes)` — `author='Diyanet'` varsayılan, 47 yazar çoklu meal (`get_authors()`)
- `words(id PK AUTOINC, ayah_id FK, position, arabic, translit, meaning, root)`
- `ayahs_fts` — FTS5 sanal tablo (`surah_id, ayah_number, arabic, transcription, translation`), metin araması `search_ayahs()`, `rebuild_fts()`
- Indexler: `ayahs.surah_id`, `words.ayah_id`, `translations.author`

## 6. Kopyalama Formatı (kesin)
```
وَقَالَ الرَّسُولُ يَا رَبِّ اِنَّ قَوْمِي اتَّخَذُوا هٰذَا الْقُرْاٰنَ مَهْجُوراً
Ve kaler resulu ya rabbi inne kavmittehazu hazel kur'ane mehcura.
"Peygamber, "Ey Rabbim! Kavmim şu Kur'an'ı terk edilmiş bir şey haline getirdi" dedi." (Furkan 25:30 - Diyanet İşleri)
Kaynak: https://acikkuran.com/25/30 - Açık Kur'an CC BY-NC-SA 4.0
```
Kelime meali kopyaya dahil **değil** (sadece görünümde).

## 7. Not Defteri Şeması
`data/notebooks/{uuid}.json` (kaynak) + `data/notebooks/{title}.docx` (Word çıktısı, `Kaydet ad` = dosya adı):
```json
{
  "id": "uuid",
  "title": "Genel",
  "created_at": "2026-08-30T00:00:00",
  "updated_at": "2026-08-30T00:00:00",
  "entries": [
    {
      "ref": "25:30",
      "surah_id": 25,
      "ayah_number": 30,
      "surah_name": "Furkan",
      "arabic": "...",
      "transcription": "...",
      "translation": "...",
      "source": "https://acikkuran.com/25/30",
      "added_at": "ISO8601",
      "note": "kullanıcı notu",
      "words": [{"arabic":"وَقَالَ","translit":"ve kale","meaning":"ve dedi ki","root":"قول — Kaf-Vav-Lam","position":1}]
    }
  ]
}
```
**HTML export:** Her `save_notebook` / `add_entry` / `rename` sonrası `export_html()` tetiklenir. HTML içinde her ayet için Arapça (RTL, `Amiri` fontu) + Okunuş (italik) + Meal + Kaynak + **Kelime Meali tablosu** (4 kolon) + kullanıcı notu. Mobil uyumlu, yazdırılabilir, koyu tema. Web modunda API `/api/notebooks/<id>/export?format=html` ile indirilir. **Mükerrer engeli:** `ref` veya `surah_id:ayah_number` zaten varsa eklenmez. Legacy `export_docx()` fonksiyonu korundu (masaüstü geriye uyumluluk).

## 8. Veri Kaynağı & Parse Kuralları
- Sure listesi: `GET https://acikkuran.com/surahs.md` — markdown tablo parse
- Sure sayfası: `GET https://acikkuran.com/{slug}-suresi.md` — yedek/meta
- Tek ayet: `GET https://acikkuran.com/{s}/{a}.md` — ana kaynak
  - `## Arapça` altındaki ilk blok
  - `## Okunuş` altındaki ilk blok
  - `### Diyanet İşleri` başlığı altındaki paragraf(lar) -> meal, `_Dipnotlar_` altı -> footnotes
  - `## Kelimeler` altındaki markdown tablosu -> words
  - `## Çeviriler` altındaki `### Yazar` blokları -> `translations` (47 meal)
- Ses: `https://audio.acikkuran.com/tr/{id}.mp3` (sure) + `https://everyayah.com/data/Alafasy_128kbps/{surah:03d}{ayah:03d}.mp3` (ayet, Alafasy) — `data/audios/{003}.mp3` + `{003}{003}.mp3` lazy (sadece tıklanan), `pygame` ile çal
- Rate: `SLEEP=0` (paralel 16 işçi, ~3× hız, 6236 ~7-8dk), retry 3, User-Agent `AcikKuran-Offline/1.0`, timeout 15s

## 9. Uygulama Akışı
1. `app/main.py` açılır -> `data/quran.db` var mı? `database.db_exists()` -> yoksa uyarı “Veritabanı bulunamadı, Güncelle butonuna basın”
2. Sol sure listesi `get_surahs()` doldur -> tıklayınca `get_ayahs_for_surah(author)` orta panele (seçili meal)
3. Üst arama `parse_surah_ayah()` -> `get_single_ayah()` -> `render_single_ayah` highlight; metin ise `search_ayahs()` FTS -> popup; `Meal:` dropdown `on_meal_change()` -> yeniden render
4. Kopyala -> `clipboard.format_ayah_for_clipboard()`
5. Not defterine ekle -> `notebook.add_entry()` (words dahil, mükerrer engelli, HTML export)
6. Ses `sound.play_audio(surah_id)` -> `data/audios/{003}.mp3` indir/çal (masaüstünde pygame, web'de HTML5 audio)

### Web Modu Akışı (Android)
1. `python run_web.py` → Flask sunucusu `0.0.0.0:8080`
2. Tarayıcıda `http://localhost:8080` → SPA yüklenir (1 HTML + 1 CSS + JS)
3. JS `fetch('/api/surahs')` → sol panel doldur
4. Tıklama → `fetch('/api/surah/{id}/ayahs')` → kartlar render edilir
5. Arama → `fetch('/api/search?q=...')` → FTS5 sonuçları
6. Ses → `fetch('/api/audio/ayah/{s}/{a}/download', {method:'POST'})` → HTML5 `<audio>` ile çal
7. Not defteri → `fetch('/api/notebooks/{id}/entries', {method:'POST'})` → JSON CRUD
8. Export → `GET /api/notebooks/{id}/export?format=html` → HTML dosyası indirme

## 10. Yapılacaklar (güncel)
- [x] İskelet, requirements, README, .gitignore, schema, database.py
- [x] `tools/scrape.py` + `app/services/*` (search, clipboard, notebook, scraper)
- [x] `app/ui/*` + `app/main.py` — surah_list, ayah_view, notebook_view, main_window
- [x] İlk scrape — **tamamlandı 114/6236 (9.6MB, 77429 kelime) — 2026-08-30 16:02**
- [x] `tools/verify.py` — doğrulandı: `114 sure, 6236 ayet, 77429 kelime` — `python tools/verify.py` ile
- [x] Bugfix 2/171 — büyük surelerde (Bakara 286) donma düzeltildi: `main_window.py:93` parçalı render (30'luk chunk + after), `_scroll_to_ayah` bbox ile düzeltildi, `do_search` hata mesajı düzeltildi
- [x] Bugfix 2/171 v2 (teşhis) — **20-25sn yüklenme + boş ekran**: `main_window.py:94` tek-ayet hızlı mod (`render_single_ayah` 0.08sn, `do_search` artık tüm sureyi yüklemiyor), `ayah_view.py:6` font cache, `main_window.py:128` sayfalı sure yükleme (ilk 40 ayet ~1.5sn, `Daha fazla yükle` ile devam). DB zaten yerel, gereksiz 286× widget oluşturma kaldırıldı
- [x] Çoklu meal + metin arama + ses (v1.1) — `main_window.py` Meal dropdown (47), FTS5 `ayahs_fts` + canlı öneri, `sound.py` pygame `▶ Dinle`, DB `schema.sql` + `database.py` genişletildi, `scraper.py` 47 meal parse + FTS rebuild
- [x] Paketleme (v1.2) — `PyInstaller --windowed` ile **AcikKuran.exe** + **AcikKuran-Portable.exe** (tek tık, terminal yok), `app/db/database.py:7` + `notebook.py:11` + `sound.py:13` frozen yol düzeltmesi (`sys.frozen` + `_MEIPASS` → `exe/data`), `AcikKuran.bat` tek tık başlatıcı, `installer/setup.iss` + `install.bat` + `dist/*.zip` paylaşım paketleri — doğrulandı `python:18384` & `python:4448` tek tık

## 11. Değişiklik Günlüğü
| Tarih | Değişiklik | Detay |
|-------|------------|-------|
| 2026-08-30 | İlk plan | 114 sure offline, arama 25/30, kopyala, not defterleri |
| 2026-08-30 | Kararlar netleşti | Python, Diyanet meali, Arapça+Okunuş, data/*.json, kopya formatı, güncelle butonu |
| 2026-08-30 | Kelime meali eklendi | `words` tablosu, ayet kartında daraltılabilir tablo, scraper genişletildi |
| 2026-08-30 | context.md oluşturuldu | Proje hafızası olarak tanımlandı |
| 2026-08-30 | İskelet kuruldu | app/db/schema.sql, app/db/database.py, requirements, README |
| 2026-08-30 | Build tamamlandı (v1) | app/services (scraper/search/clipboard/notebook), app/ui (main_window/surah_list/ayah_view/notebook_view), tools/scrape.py + verify.py, data/quran.db 9.6MB üretildi, kelime meali fix (## Kelimeler parse) |
| 2026-08-30 | Hafıza güncellendi | context.md §10 yapılacaklar + changelog güncellendi |
| 2026-08-30 | Docx + mükerrer + kelime kaydı | Not defterleri .docx export (python-docx), Kaydet ad = dosya adı, mükerrer engeli, kelime meali entry.words, ayah_view words dahil |
| 2026-08-30 | Bugfix 2/171 | `main_window.py:93` parçalı render + `main_window.py:121` scroll fix + `main_window.py:140` do_search hata mesajı; Bakara 286 ayet ~6sn donma çözüldü, 2/171 artık anında açılıyor |
| 2026-08-30 | Bugfix 2/171 v2 (teşhis) | `main_window.py:112` `render_single_ayah` + `main_window.py:201` `do_search` tek-ayet modu + `app/ui/ayah_view.py:6` font cache + `main_window.py:128` sayfalı `_load_more_ayahs` (40/40); 2/171 0.08sn, Bakara ilk 40 1.5sn, 20sn bekleme + boş ekran düzeltildi |
| 2026-08-30 | Çoklu meal + arama + ses (v1.1) | `app/db/schema.sql` + `database.py` (FTS5 `ayahs_fts`, `get_authors()`, `search_ayahs()`, `ensure_fts()`) + `app/services/scraper.py` (47 meal parse + FTS rebuild + çoklu meal upsert) + `app/services/sound.py` (pygame) + `app/ui/main_window.py` (Meal dropdown, canlı FTS öneri, `▶ Dinle`/`⏹ Durdur`, tek-ayet fallback), `requirements.txt` + `pygame`; FTS 6236 satır, 47 yazar doğrulandı |
| 2026-08-30 | Hız + ayet sesi (v1.2) | `scraper.py:15` `PARALLEL_WORKERS=16` (3× hız, SLEEP=0), `sound.py:13` `BASE_AYAH_AUDIO` everyayah Alafasy `play_ayah_audio`, `ayah_view.py:66` ayet `▶ Dinle`/`⏹ Durdur` (sadece tıklanan `data/audios/{003}{003}.mp3`), paralel 10 ayet 2.24sn vs 7.03sn |
| 2026-08-30 | Not defterinden ayet açma | `app/ui/notebook_view.py:90` kart `Double-Button-1` → `on_ayah_click` + `app/ui/main_window.py:245` `open_ayah_from_notebook` → `render_single_ayah`; çift tık ile kelime meali & ses için ana ekrana geçiş |
| 2026-08-30 | Tek tık moduna geçiş | `notebook_view.py:90` `Double-Button-1` → `Button-1`; kart/başlık/Arapça/meal etiketleri tek tıkla `open_ayah_from_notebook`, `Tıkla: ana ekranda aç` ipucu |
| 2026-08-31 | Paketleme (v1.2) | `PyInstaller --windowed` ile **AcikKuran.exe** (onedir 142MB, 58MB zip) + **AcikKuran-Portable.exe** (tek dosya 53MB, 52MB zip) — terminal yok, tek tık. `database.py:7` + `notebook.py:11` + `sound.py:13` frozen yol (`sys.frozen`/`_MEIPASS` → `exe/data`), `AcikKuran.bat`, `installer/setup.iss` + `install.bat`, `dist/README_PAYLASIM.md`, `README.md` güncellendi — doğrulandı `AcikKuran:15000` & `AcikKuran-Portable:23392` |
| 2026-08-31 | **Web modu (Android)** | Flask + responsive HTML SPA — `app/web/server.py` (20 API endpoint), `app/web/templates/index.html` (mobil uyumlu SPA, dark theme, RTL Arapça, HTML5 audio), `app/web/static/style.css` (mobile-first, 600px breakpoint). `notebook.py`: docx → HTML export (RTL, Amiri font, yazdırılabilir). `requirements.txt` güncellendi (flask). `run_web.py` giriş noktası. 10 test pass. Android Termux'ta `python run_web.py` ile çalışır |

## 12. Kurulum & Çalıştırma
### Web Modu (Android / Her Cihaz)
```bash
pip install flask requests
python run_web.py                # → http://localhost:8080
```

### Masaüstü Modu (Windows)
```bash
pip install -r requirements.txt  # customtkinter + pygame + python-docx
python tools/scrape.py           # ilk DB (internet gerekir)
python app/main.py
```

## 13. Lisans & Atıf
Veri: https://acikkuran.com — CC BY-NC-SA 4.0. Uygulama CC BY-NC-SA 4.0 uyumlu, ticari kullanım yok. Her ayette kaynak linki gösterilir.

---
> Bu dosyayı her özellik ekleme / mimari değişikliği / bugfix sonrası güncelle. Format bozulmamalı, son güncelleme tarihi üstte tutulmalı.
