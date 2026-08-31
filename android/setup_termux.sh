#!/data/data/com.termux/files/usr/bin/bash
# Açık Kur'an — Termux Kurulum Scripti
# Bu scripti Termux'ta çalıştırarak uygulamayı Android'de başlatın.

echo "=========================================="
echo "  Açık Kur'an — Termux Kurulum"
echo "=========================================="
echo ""

# 1. Gerekli paketleri kur
echo "[1/5] Sistem paketleri kuruluyor..."
pkg update -y
pkg install -y python git

# 2. Python paketlerini kur
echo ""
echo "[2/5] Python paketleri kuruluyor..."
pip install flask requests

# 3. Projeyi kopyala (eğer henüz yoksa)
echo ""
echo "[3/5] Proje kontrol ediliyor..."
PROJE_DIR="$HOME/AcikKuran"
if [ ! -d "$PROJE_DIR" ]; then
    echo "Proje bulunamadı. Lütfen projeyi şu konuma kopyalayın:"
    echo "  $PROJE_DIR"
    echo ""
    echo " veya GitHub'dan indirin:"
    echo "  git clone https://github.com/mehmetkazak/KuranAndroid.git $PROJE_DIR"
    echo ""
    echo "Kopyalama işleminden sonra bu scripti tekrar çalıştırın."
    exit 1
fi

cd "$PROJE_DIR"

# 4. Veritabanını kontrol et
echo ""
echo "[4/5] Veritabanı kontrol ediliyor..."
if [ ! -f "data/quran.db" ]; then
    echo "Veritabanı bulunamadı!"
    echo "İnternet bağlantısı ile indirilecek (ilk çalıştırmada ~10 dk)..."
    python tools/scrape.py
fi

# 5. Uygulamayı başlat
echo ""
echo "[5/5] Uygulama başlatılıyor..."
echo ""
echo "=========================================="
echo "  Açık Kur'an hazır!"
echo "=========================================="
echo ""
echo "  Tarayıcıda açın: http://localhost:8080"
echo ""
echo "  Durdurmak için: Ctrl+C"
echo ""
echo "  Not: İlk çalıştırmada veritabanı oluşturulur."
echo "  Sonraki çalıştırmalarda tamamen offline çalışır."
echo ""

python run_web.py
