# Açık Kur'an — Android APK Build

Bu dizin Android APK oluşturmak için gerekli dosyaları içerir.

## Ön Koşullar

Buildozer sadece **Linux**'ta çalışır. Windows/Mac kullanıyorsanız:
- **WSL** (Windows Subsystem for Linux) veya
- **Docker** veya
- **Linux sanal makinesi** gerekir.

## Yöntem 1: Docker ile (Önerilen — Her OS)

```bash
# Docker Desktop'u kurun: https://docker.com/products/docker-desktop
cd android
docker build -t acikkuran-build .
docker run --rm -v "$(pwd)/..:/app" acikkuran-build
# APK: android/bin/AcikKuran-*.apk
```

## Yöntem 2: WSL ile (Windows)

```bash
# WSL'de Ubuntu açın
sudo apt update && sudo apt install -y python3-pip git
pip3 install --user buildozer cython
cd ~/AcikKuran   # projeyi WSL'e kopyalayın
cd android
buildozer android debug
```

Veya `build_windows.bat` dosyasını çift tıklayın.

## Yöntem 3: Doğrudan Linux

```bash
sudo apt update
sudo apt install -y python3 python3-pip git zip unzip openjdk-17-jdk autoconf libtool pkg-config zlib1g-dev libncurses5-dev libncursesw5-dev libtinfo5 cmake libffi-dev libssl-dev
pip3 install buildozer cython
cd /proje/yolu
buildozer android debug
```

## APK'yı Telefona Yükleme

1. **USB ile:**
   ```bash
   adb install android/bin/AcikKuran-*.apk
   ```

2. **Manuel:**
   - APK dosyasını telefonun `/sdcard/Download/` klasörüne kopyalayın
   - Telefonda Dosya Yöneticisi'nden APK'ya tıklayın
   - "Bilinmeyen kaynaklardan yükleme" iznini verin

## APK Çalıştırma

1. Uygulamayı açın → "Başlatılıyor..." görünür
2. Sunucu hazır olduğunda "Kur'an'ı Aç" butonuna tıklayın
3. Tarayıcıda Açık Kur'an açılır
4. Artık offline kullanabilirsiniz (ilk çalıştırmada DB gerekir)

## Sorun Giderme

- **"Veritabanı bulunamadı"** → İlk çalıştırmada internet gerekir. Uygulama içindeki "Veritabanını Güncelle" butonuna basın.
- **Build hataları** → `buildozer android clean` ile temizleyin, tekrar deneyin.
- **Android 14+** → `android.api = 34` yapın.
