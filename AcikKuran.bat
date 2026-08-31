@echo off
REM Tek tıkla çalıştır - Python gerekmezse dist\AcikKuran\AcikKuran.exe, varsa app\main.py
if exist "dist\AcikKuran\AcikKuran.exe" (
    start "" "dist\AcikKuran\AcikKuran.exe"
) else if exist "dist\AcikKuran-Portable.exe" (
    start "" "dist\AcikKuran-Portable.exe"
) else (
    python app\main.py
)
