import threading
import customtkinter as ctk
from app.services.clipboard import format_ayah_for_clipboard, copy_to_clipboard
from app.db.database import get_words_for_ayah
try:
    from app.services import sound as sound_service
    HAS_SOUND = True
except Exception:
    sound_service = None
    HAS_SOUND = False

# Paylaşımlı fontlar — her kartta yeni CTkFont oluşturmak 286× maliyetli, cache'le
_FONTS = {}
def _get_font(size, weight="normal", slant=None):
    key = (size, weight, slant)
    if key not in _FONTS:
        try:
            if slant:
                _FONTS[key] = ctk.CTkFont(size=size, weight=weight, slant=slant)
            else:
                _FONTS[key] = ctk.CTkFont(size=size, weight=weight)
        except Exception:
            _FONTS[key] = ctk.CTkFont(size=size)
    return _FONTS[key]

class AyahCard(ctk.CTkFrame):
    def __init__(self, master, conn, surah_name, surah_id, ayah_number, arabic, transcription, translation, footnotes, ayah_id, on_add_to_notebook, highlight=False, **kwargs):
        super().__init__(master, corner_radius=8, **kwargs)
        self.conn = conn
        self.surah_name = surah_name
        self.surah_id = surah_id
        self.ayah_number = ayah_number
        self.arabic = arabic or ""
        self.transcription = transcription or ""
        self.translation = translation or ""
        self.footnotes = footnotes or ""
        self.ayah_id = ayah_id
        self.on_add_to_notebook = on_add_to_notebook

        # border highlight
        if highlight:
            self.configure(border_width=2, border_color="#2ea043")
        else:
            self.configure(border_width=1, border_color="#3a3a3a")

        # Header: 25:30
        header = ctk.CTkLabel(self, text=f"{surah_name}  {surah_id}:{ayah_number}", font=_get_font(11, "bold"), text_color="#8b949e")
        header.pack(anchor="w", padx=12, pady=(10, 2))

        # Arabic RTL large
        arabic_lbl = ctk.CTkLabel(self, text=self.arabic, font=ctk.CTkFont(size=18, family="Arial"), wraplength=640, justify="right")
        arabic_lbl.pack(anchor="e", padx=12, pady=2)

        # Transcription italic
        if self.transcription:
            tr_lbl = ctk.CTkLabel(self, text=self.transcription, font=_get_font(12), text_color="#a0a0a0", wraplength=640, justify="left")
            tr_lbl.pack(anchor="w", padx=12, pady=2)

        # Meal
        if self.translation:
            meal = ctk.CTkLabel(self, text=f'"{self.translation}"', font=_get_font(13), wraplength=640, justify="left")
            meal.pack(anchor="w", padx=12, pady=2)
        if self.footnotes:
            fn = ctk.CTkLabel(self, text=self.footnotes, font=_get_font(10), text_color="#8b949e", wraplength=640, justify="left")
            fn.pack(anchor="w", padx=12, pady=(0,4))

        # Source line
        src = ctk.CTkLabel(self, text=f"Kaynak: https://acikkuran.com/{surah_id}/{ayah_number}  •  Diyanet İşleri", font=_get_font(10), text_color="#6e7681")
        src.pack(anchor="w", padx=12, pady=(0,6))

        # Buttons row
        btn_frame = ctk.CTkFrame(self, fg_color="transparent")
        btn_frame.pack(fill="x", padx=8, pady=(0,6))
        copy_btn = ctk.CTkButton(btn_frame, text="Kopyala", width=90, height=26, command=self._copy)
        copy_btn.pack(side="left", padx=4)
        add_btn = ctk.CTkButton(btn_frame, text="Not defterine ekle ▾", width=150, height=26, fg_color="#238636", hover_color="#2ea043", command=self._add_notebook)
        add_btn.pack(side="left", padx=4)
        # Kelime meali toggle
        self.words_frame = None
        self.words_visible = False
        self.toggle_btn = ctk.CTkButton(btn_frame, text="Kelime Meali ▾", width=130, height=26, fg_color="#1f6feb", hover_color="#388bfd", command=self._toggle_words)
        self.toggle_btn.pack(side="left", padx=4)
        # Ayet sesi (sadece Arapça tilavet — Alafasy)
        self.audio_btn = None
        self._audio_playing = False
        if HAS_SOUND:
            self.audio_btn = ctk.CTkButton(btn_frame, text="▶ Dinle", width=85, height=26, fg_color="#8b5cf6", hover_color="#7c3aed", command=self._toggle_ayah_audio)
            self.audio_btn.pack(side="left", padx=4)

        self.status_lbl = ctk.CTkLabel(btn_frame, text="", font=_get_font(11), text_color="#2ea043")
        self.status_lbl.pack(side="left", padx=8)

    def _copy(self):
        txt = format_ayah_for_clipboard(self.arabic, self.transcription, self.translation, self.surah_name, self.surah_id, self.ayah_number)
        ok = copy_to_clipboard(txt, self)
        self.status_lbl.configure(text="Kopyalandı!" if ok else "Hata")
        self.after(1500, lambda: self.status_lbl.configure(text=""))

    def _add_notebook(self):
        if self.on_add_to_notebook:
            # kelime mealini de ekle
            words = []
            try:
                raw = get_words_for_ayah(self.conn, self.ayah_id) if self.ayah_id else []
                for w in raw:
                    words.append({
                        "arabic": w["arabic"] or "",
                        "translit": w["translit"] or "",
                        "meaning": w["meaning"] or "",
                        "root": w["root"] or "",
                        "position": w["position"]
                    })
            except Exception:
                words = []
            added = self.on_add_to_notebook({
                "ref": f"{self.surah_id}:{self.ayah_number}",
                "surah_id": self.surah_id,
                "ayah_number": self.ayah_number,
                "surah_name": self.surah_name,
                "arabic": self.arabic,
                "transcription": self.transcription,
                "translation": self.translation,
                "source": f"https://acikkuran.com/{self.surah_id}/{self.ayah_number}",
                "note": "",
                "words": words
            })
            # on_add_to_notebook dönen değer: False ise mükerrer
            if added is False:
                self.status_lbl.configure(text="Zaten kayıtlı!")
            else:
                self.status_lbl.configure(text="Deftere eklendi!")
            self.after(1500, lambda: self.status_lbl.configure(text=""))

    def _toggle_ayah_audio(self):
        if not HAS_SOUND or not sound_service:
            self.status_lbl.configure(text="Ses modülü yok")
            self.after(1500, lambda: self.status_lbl.configure(text=""))
            return
        # eğer bu ayet çalıyorsa durdur
        if self._audio_playing and sound_service.is_playing():
            sound_service.stop_audio()
            self._audio_playing = False
            if self.audio_btn:
                self.audio_btn.configure(text="▶ Dinle")
            self.status_lbl.configure(text="Durduruldu")
            self.after(1000, lambda: self.status_lbl.configure(text=""))
            return
        # yoksa indir/çal (sadece tıklanan ayet depolanır)
        if self.audio_btn:
            self.audio_btn.configure(text="⏳", state="disabled")
        self.status_lbl.configure(text="Ses indiriliyor...")

        def worker():
            try:
                ok = sound_service.play_ayah_audio(self.surah_id, self.ayah_number)
                def done():
                    if self.audio_btn:
                        self.audio_btn.configure(state="normal")
                    if ok:
                        self._audio_playing = True
                        if self.audio_btn:
                            self.audio_btn.configure(text="⏹ Durdur")
                        self.status_lbl.configure(text="Çalıyor (Alafasy)")
                        # çalma bitince butonu sıfırla (poll)
                        self.after(2000, self._poll_audio)
                    else:
                        if self.audio_btn:
                            self.audio_btn.configure(text="▶ Dinle")
                        self.status_lbl.configure(text="Ses indirilemedi")
                        self.after(1500, lambda: self.status_lbl.configure(text=""))
                self.after(0, done)
            except Exception as e:
                def err():
                    if self.audio_btn:
                        self.audio_btn.configure(text="▶ Dinle", state="normal")
                    self.status_lbl.configure(text=f"Hata: {e}")
                    self.after(1500, lambda: self.status_lbl.configure(text=""))
                self.after(0, err)
        threading.Thread(target=worker, daemon=True).start()

    def _poll_audio(self):
        if not HAS_SOUND or not sound_service:
            return
        if sound_service.is_playing() and self._audio_playing:
            self.after(500, self._poll_audio)
        else:
            self._audio_playing = False
            if self.audio_btn:
                try:
                    self.audio_btn.configure(text="▶ Dinle")
                except Exception:
                    pass
            try:
                self.status_lbl.configure(text="")
            except Exception:
                pass

    def _toggle_words(self):
        if self.words_visible:
            if self.words_frame:
                self.words_frame.destroy()
                self.words_frame = None
            self.words_visible = False
            self.toggle_btn.configure(text="Kelime Meali ▾")
            return
        try:
            words = get_words_for_ayah(self.conn, self.ayah_id) if self.ayah_id else []
        except Exception:
            words = []
        if not words:
            self.status_lbl.configure(text="Kelime meali yok")
            self.after(1500, lambda: self.status_lbl.configure(text=""))
            return
        self.words_frame = ctk.CTkFrame(self, fg_color="#161b22", corner_radius=6)
        self.words_frame.pack(fill="x", padx=12, pady=(4,8))
        hdr = ctk.CTkLabel(self.words_frame, text=f"{'Kelime':<18}  {'Okunuş':<16}  Anlam  •  Kök", font=_get_font(11, "bold"), text_color="#8b949e", anchor="w")
        hdr.pack(fill="x", padx=8, pady=(6,4))
        for w in words:
            arabic = w["arabic"] or ""
            translit = w["translit"] or ""
            meaning = w["meaning"] or ""
            root = w["root"] or ""
            row = ctk.CTkFrame(self.words_frame, fg_color="transparent")
            row.pack(fill="x", padx=8, pady=1)
            txt = f"{arabic}  — {translit}" if translit else arabic
            left = ctk.CTkLabel(row, text=txt, font=_get_font(12), anchor="w", width=260)
            left.pack(side="left")
            mid = ctk.CTkLabel(row, text=meaning, font=_get_font(12), anchor="w", width=200)
            mid.pack(side="left", padx=8)
            if root:
                right = ctk.CTkLabel(row, text=root, font=_get_font(10), text_color="#8b949e", anchor="w")
                right.pack(side="left")
        self.words_visible = True
        self.toggle_btn.configure(text="Kelime Meali ▴")
