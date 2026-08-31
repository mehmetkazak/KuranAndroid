import tkinter as tk

def format_ayah_for_clipboard(arabic: str, transcription: str, translation: str,
                              surah_name: str, surah_id: int, ayah_number: int,
                              author: str = "Diyanet İşleri") -> str:
    """
    Format per CONTEXT.md §6:
    Arapça
    Okunuş
    "Meal" (Sure 25:30 - Diyanet İşleri)
    Kaynak: https://acikkuran.com/25/30 - Açık Kur'an CC BY-NC-SA 4.0
    """
    arabic = (arabic or "").strip()
    transcription = (transcription or "").strip()
    translation = (translation or "").strip()
    # ensure quoted meal
    if translation and not (translation.startswith('"') or translation.startswith("'")):
        translation = f'"{translation}"'
    lines = []
    if arabic:
        lines.append(arabic)
    if transcription:
        lines.append(transcription)
    if translation:
        lines.append(f"{translation} ({surah_name} {surah_id}:{ayah_number} - {author})")
    else:
        lines.append(f"({surah_name} {surah_id}:{ayah_number} - {author})")
    lines.append(f"Kaynak: https://acikkuran.com/{surah_id}/{ayah_number} - Açık Kur'an CC BY-NC-SA 4.0")
    return "\n".join(lines)

def copy_to_clipboard(text: str, root: tk.Misc | None = None) -> bool:
    try:
        if root is not None:
            root.clipboard_clear()
            root.clipboard_append(text)
            root.update()  # keep on clipboard after window closed
            return True
        # fallback: create hidden root
        r = tk.Tk()
        r.withdraw()
        r.clipboard_clear()
        r.clipboard_append(text)
        r.update()
        r.destroy()
        return True
    except Exception:
        return False
