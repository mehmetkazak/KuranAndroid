# Açık Kur'an — Offline (Masaüstü + Android)

`https://acikkuran.com` verilerini yerel SQLite veritabanında tutan, tamamen offline çalışan uygulama.
**İki mod:** Masaüstü (CustomTkinter) ve Web/Android (Flask + responsive HTML).

## Özellikler
- **114 sure, 6236 ayet** — Arapça + Okunuş + Diyanet Meali + **47 meal** + Kelime Meali (77429 kelime)
- Sure listesi (`acikkuran.com` benzeri), Mushaf sayfası, Cüz bilgisi
- **Arama:** `25/30` (`/ : , . -`) **+ metin** (`rahman`) — FTS5, canlı öneri
- **Meal seçici:** 47 meal (Diyanet, Erhan Aktaş, Süleymaniye, Elmalılı, ...)
- **Ses:** Sure `▶ Dinle` + ayet `▶ Dinle` (Alafasy 128kbps, lazy download)
- **Kopyala:** Arapça + Okunuş + Meal + Kaynak (CC BY-NC-SA 4.0)
- **Not Defterleri:** JSON + HTML export — çoklu defter, mükerrer engeli, kelime meali dahil
- **Veritabanını Güncelle:** paralel 16 işçi (~3× hız, 7-8dk)

---

## 📱 Android / Web Modu (Önerilen)

Tarayıcıtabanlı, mobil uyumlu arayüz. **Her cihazda çalışır** (Android, iOS, masaüstü).

### Hızlı Başlangıç
```bash
pip install flask requests
python run_web.py
```
Tarayıcıda açın: `http://localhost:8080`

### Android'de (Termux)
1. [Termux](https://f-droid.org/en/packages/com.termux/) kurun
2. `pkg install python`
3. `pip install flask requests`
4. Bu projeyi kopyalayın
5. `python run_web.py`
6. Telefonda tarayıcıdan `http://localhost:8080` açın

### Özellikler
- Mobil uyumlu responsive tasarım (600px altı otomatik düzen)
- HTML5 ses çalma (pygame gerektirmez)
- Not defterleri HTML formatında (docx gerektirmez)
- Hafif: Flask + SQLite, minimum bellek kullanımı
- Tek sayfa uygulama (SPA) — hızlı gezinme

### API Endpoints
| Endpoint | Yöntem | Açıklama |
|----------|--------|----------|
| `/api/surahs` | GET | Tüm sureler |
| `/api/surah/<id>/ayahs` | GET | Sure ayetleri |
| `/api/ayah/<s>/<a>` | GET | Tek ayet |
| `/api/authors` | GET | Meal listesi |
| `/api/search?q=` | GET | Metin arama |
| `/api/words/<id>` | GET | Kelime meali |
| `/api/notebooks` | GET/POST | Not defterleri |
| `/api/update` | POST | DB güncelleme |
| `/audio/<file>` | GET | Ses dosyaları |

---

## 💻 Masaüstü Modu (Windows)

### Tek Tıkla Çalıştır
1. `dist/AcikKuran-Portable.exe` (52 MB) → çift tık, terminal yok
2. `dist/AcikKuran.zip` (58 MB) → çıkart, `AcikKuran.exe` çift tık

### Geliştirici Kurulumu
```bash
pip install customtkinter requests python-docx pygame darkdetect packaging
python tools/scrape.py            # ilk DB (internet gerekir)
python app/main.py                # masaüstü uygulaması
```

### Paketleme (exe)
```bash
pip install pyinstaller
pyinstaller --noconfirm --windowed --onefile --name "AcikKuran-Portable" \
  --add-data "data/quran.db;data" --hidden-import customtkinter --hidden-import pygame \
  --hidden-import docx --collect-all customtkinter app/main.py
```

---

## Veritabanı
- `data/quran.db` — 114 sure, 6236 ayet, 47 meal, 77429 kelime (~10MB)
- İlk kurulum: `python tools/scrape.py` (internet gerekir, paralel 16 işçi ~7-8dk)
- Güncelleme: Uygulama içinden veya `python tools/scrape.py`

## 📦 Android APK
```bash
# Docker ile (her OS):
cd android && docker build -t acikkuran-build .
docker run --rm -v "$(pwd)/..:/app" acikkuran-build
# APK: android/bin/AcikKuran-*.apk

# WSL ile (Windows):
cd android && buildozer android debug

# Detaylı: android/README.md
```

## Veri Kaynağı & Lisans
Veriler https://acikkuran.com — CC BY-NC-SA 4.0. Alıntılarda çevirmen adı ve kaynak belirtilmelidir. Ticari kullanım yasaktır. Sesler `everyayah.com` Alafasy 128kbps.
