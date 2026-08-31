import os
import sys
from pathlib import Path
import requests

BASE_AUDIO_TR = "https://audio.acikkuran.com/tr"
BASE_AUDIO_AR = "https://audio.acikkuran.com/ar"  # fallback
# Ayet bazlı Arapça tilavet (Alafasy) — önerilen kıraat, sadece Arapça
BASE_AYAH_AUDIO = "https://everyayah.com/data/Alafasy_128kbps"
# alternatif: https://cdn.islamic.network/quran/audio/128/ar.alafasy
HEADERS = {"User-Agent": "AcikKuran-Offline/1.0"}
TIMEOUT = 20

def _get_audio_base() -> Path:
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent / "data" / "audios"
    return Path(__file__).resolve().parents[2] / "data" / "audios"

DEFAULT_AUDIO_DIR = _get_audio_base()

def get_audio_dir() -> Path:
    d = _get_audio_base()
    d.mkdir(parents=True, exist_ok=True)
    return d

def get_audio_path(surah_id: int, audio_dir: Path | None = None) -> Path:
    d = Path(audio_dir) if audio_dir else get_audio_dir()
    return d / f"{surah_id:03d}.mp3"

def is_audio_available(surah_id: int, audio_dir: Path | None = None) -> bool:
    p = get_audio_path(surah_id, audio_dir)
    return p.exists() and p.stat().st_size > 1024

def get_ayah_audio_path(surah_id: int, ayah_number: int, audio_dir: Path | None = None) -> Path:
    d = Path(audio_dir) if audio_dir else get_audio_dir()
    # Alafasy ayet dosyası: 002171.mp3 gibi
    return d / f"{surah_id:03d}{ayah_number:03d}.mp3"

def is_ayah_audio_available(surah_id: int, ayah_number: int, audio_dir: Path | None = None) -> bool:
    p = get_ayah_audio_path(surah_id, ayah_number, audio_dir)
    return p.exists() and p.stat().st_size > 1024

def download_ayah_audio(surah_id: int, ayah_number: int, audio_dir: Path | None = None, progress_cb=None) -> Path | None:
    d = Path(audio_dir) if audio_dir else get_audio_dir()
    d.mkdir(parents=True, exist_ok=True)
    dest = d / f"{surah_id:03d}{ayah_number:03d}.mp3"
    if dest.exists() and dest.stat().st_size > 1024:
        return dest
    # Alafasy 128kbps per-ayah
    url = f"{BASE_AYAH_AUDIO}/{surah_id:03d}{ayah_number:03d}.mp3"
    try:
        r = requests.get(url, headers=HEADERS, timeout=TIMEOUT, stream=True)
        if r.status_code != 200:
            return None
        total = int(r.headers.get("content-length", 0))
        downloaded = 0
        with open(dest, "wb") as f:
            for chunk in r.iter_content(chunk_size=8192):
                if chunk:
                    f.write(chunk)
                    downloaded += len(chunk)
                    if progress_cb and total:
                        progress_cb(downloaded, total)
        if dest.stat().st_size < 1024:
            dest.unlink(missing_ok=True)
            return None
        return dest
    except Exception as e:
        print(f"Ayet ses indirme hatası {surah_id}:{ayah_number} {e}")
        if dest.exists():
            try:
                dest.unlink()
            except Exception:
                pass
        return None

def download_surah_audio(surah_id: int, audio_dir: Path | None = None, progress_cb=None) -> Path | None:
    d = Path(audio_dir) if audio_dir else get_audio_dir()
    d.mkdir(parents=True, exist_ok=True)
    dest = d / f"{surah_id:03d}.mp3"
    if dest.exists() and dest.stat().st_size > 1024:
        return dest
    url = f"{BASE_AUDIO_TR}/{surah_id}.mp3"
    try:
        r = requests.get(url, headers=HEADERS, timeout=TIMEOUT, stream=True)
        if r.status_code != 200:
            # try ar fallback
            url2 = f"{BASE_AUDIO_AR}/{surah_id}.mp3"
            r = requests.get(url2, headers=HEADERS, timeout=TIMEOUT, stream=True)
            if r.status_code != 200:
                return None
        total = int(r.headers.get("content-length", 0))
        downloaded = 0
        with open(dest, "wb") as f:
            for chunk in r.iter_content(chunk_size=8192):
                if chunk:
                    f.write(chunk)
                    downloaded += len(chunk)
                    if progress_cb and total:
                        progress_cb(downloaded, total)
        if dest.stat().st_size < 1024:
            dest.unlink(missing_ok=True)
            return None
        return dest
    except Exception as e:
        print(f"Ses indirme hatası {surah_id}: {e}")
        if dest.exists():
            try:
                dest.unlink()
            except Exception:
                pass
        return None

# --- Pygame player ---
_player = None
_current_path = None

def _ensure_player():
    global _player
    if _player is not None:
        return _player
    try:
        import pygame
        pygame.mixer.init()
        _player = pygame.mixer
        return _player
    except Exception as e:
        print(f"pygame init hatası: {e}")
        return None

def play_audio(surah_id: int, audio_dir: Path | None = None) -> bool:
    p = get_audio_path(surah_id, audio_dir)
    if not p.exists():
        p = download_surah_audio(surah_id, audio_dir)
        if not p or not p.exists():
            return False
    player = _ensure_player()
    if not player:
        return False
    try:
        import pygame
        if pygame.mixer.music.get_busy():
            pygame.mixer.music.stop()
        pygame.mixer.music.load(str(p))
        pygame.mixer.music.play()
        global _current_path
        _current_path = p
        return True
    except Exception as e:
        print(f"Ses çalma hatası: {e}")
        return False

def play_ayah_audio(surah_id: int, ayah_number: int, audio_dir: Path | None = None) -> bool:
    p = get_ayah_audio_path(surah_id, ayah_number, audio_dir)
    if not p.exists():
        p = download_ayah_audio(surah_id, ayah_number, audio_dir)
        if not p or not p.exists():
            return False
    player = _ensure_player()
    if not player:
        return False
    try:
        import pygame
        if pygame.mixer.music.get_busy():
            pygame.mixer.music.stop()
        pygame.mixer.music.load(str(p))
        pygame.mixer.music.play()
        global _current_path
        _current_path = p
        return True
    except Exception as e:
        print(f"Ayet ses çalma hatası: {e}")
        return False

def stop_audio():
    try:
        import pygame
        if pygame.mixer.get_init() and pygame.mixer.music.get_busy():
            pygame.mixer.music.stop()
            return True
    except Exception:
        pass
    return False

def is_playing() -> bool:
    try:
        import pygame
        return bool(pygame.mixer.get_init() and pygame.mixer.music.get_busy())
    except Exception:
        return False

def get_current_path():
    return _current_path
