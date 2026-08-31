@echo off
echo ==========================================
echo   AcikKuran — APK Build (Windows/WSL)
echo ==========================================
echo.

:: Check if WSL is available
wsl --list >nul 2>&1
if %errorlevel% neq 0 (
    echo WSL bulunamadi!
    echo.
    echo Lutfen WSL kurun:
    echo   1. Windows Settings > Apps > Optional Features
    echo   2. "Windows Subsystem for Linux" ekle
    echo   3. Microsoft Store'dan Ubuntu kurun
    echo   4. WSL'de: sudo apt update ^&^& sudo apt install -y python3-pip docker.io
    echo.
    pause
    exit /b 1
)

echo WSL bulundu. APK build baslatiliyor...
echo.

:: Copy project to WSL and build
wsl -e bash -c "
    cd ~ &&
    rm -rf AcikKuran-build &&
    mkdir -p AcikKuran-build &&
    cp -r /mnt/c/Users/mehmetkazak/Desktop/Codex/KuranAndroid/* AcikKuran-build/ &&
    cd AcikKuran-build &&
    pip3 install --user kivy buildozer cython &&
    cd android &&
    buildozer android debug 2>&1
"

echo.
echo ==========================================
echo   Build tamamlandi!
echo   APK: android\bin\*.apk
echo ==========================================
echo.
echo APK'y yuklemek icin:
echo   adb install android\bin\AcikKuran-*.apk
echo.
pause
