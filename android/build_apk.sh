#!/bin/bash
# Açık Kur'an — APK Build Script (Docker ile)
# Bu script Docker kullanarak APK oluşturur.
# Windows'da Git Bash veya WSL ile çalıştırın.

set -e

echo "=========================================="
echo "  Açık Kur'an — APK Oluşturma"
echo "=========================================="
echo ""

# Docker kontrol
if ! command -v docker &> /dev/null; then
    echo "Docker bulunamadı!"
    echo ""
    echo "Seçenekler:"
    echo "1. Docker Desktop kur: https://docker.com/products/docker-desktop"
    echo "2. WSL ile build: wsl'de build_apk.sh çalıştır"
    echo "3. Linux makinede çalıştır"
    exit 1
fi

echo "Docker bulundu. APK build başlıyor..."
echo ""

# Build docker image and compile APK
docker run --rm -v "$(pwd)/..:/app" -w /app \
    -e BUILD_ENV=android \
    kivy/buildozer:latest \
    bash -c "
        cd android &&
        pip install kivy buildozer cython &&
        buildozer android debug 2>&1
    "

echo ""
echo "=========================================="
echo "  Build tamamlandı!"
echo "  APK: android/bin/*.apk"
echo "=========================================="
echo ""
echo "APK'yı telefonuna kopyala:"
echo "  adb install android/bin/AcikKuran-*.apk"
echo ""
echo "veya USB ile:"
echo "  1. Telefonu bilgisayara bağla"
echo "  2. APK dosyasını /sdcard/Download/ kopyala"
echo "  3. Telefonda Dosya Yöneticisi ile yükle"
