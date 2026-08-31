@echo off
REM Basit kurulum - AcikKuran'i Program Files'e kopyalar ve kısayol oluşturur
set SRC=%~dp0..\dist\AcikKuran
set DST=%LOCALAPPDATA%\AcikKuran
if not exist "%DST%" mkdir "%DST%"
echo Kopyalaniyor: %SRC% -> %DST%
xcopy /E /I /Y "%SRC%\*" "%DST%\"
if exist "..\data\quran.db" (
    if not exist "%DST%\data" mkdir "%DST%\data"
    copy /Y "..\data\quran.db" "%DST%\data\"
)
echo Masaustu kisayolu olusturuluyor...
powershell -Command "$WshShell = New-Object -comObject WScript.Shell; $Shortcut = $WshShell.CreateShortcut('%USERPROFILE%\Desktop\Acik Kuran.lnk'); $Shortcut.TargetPath = '%DST%\AcikKuran.exe'; $Shortcut.WorkingDirectory = '%DST%'; $Shortcut.Save()"
echo Kurulum tamamlandi! Masaustundeki "Acik Kuran" kisayolina cift tiklayin.
pause
