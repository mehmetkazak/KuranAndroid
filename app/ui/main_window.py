import threading
import customtkinter as ctk
from tkinter import messagebox
from pathlib import Path
import sqlite3

from app.db.database import get_connection, get_surahs, get_ayahs_for_surah, get_single_ayah, db_exists, get_db_path, get_authors, search_ayahs, rebuild_fts, ensure_fts
from app.services.search import parse_surah_ayah
from app.ui.surah_list import SurahListPanel
from app.ui.ayah_view import AyahCard
from app.ui.notebook_view import NotebookPanel
try:
    from app.services import sound as sound_service
    HAS_SOUND = True
except Exception:
    sound_service = None
    HAS_SOUND = False

ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")

class MainWindow(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("Açık Kur'an — Offline")
        self.geometry("1320x780")
        self.minsize(1000, 600)

        self.db_path = get_db_path()
        self.conn = None
        self.current_surah = 1
        self.highlight_ayah = None
        self._render_job = None
        self.current_author = "Diyanet"

        # Top bar
        top = ctk.CTkFrame(self, height=52, corner_radius=0)
        top.pack(fill="x", padx=0, pady=0)
        ctk.CTkLabel(top, text="Açık Kur'an", font=ctk.CTkFont(size=16, weight="bold")).pack(side="left", padx=12)
        ctk.CTkLabel(top, text="Offline", font=ctk.CTkFont(size=11), text_color="#8b949e").pack(side="left")

        # Meal seçici
        ctk.CTkLabel(top, text="Meal:", font=ctk.CTkFont(size=11), text_color="#8b949e").pack(side="left", padx=(12,4))
        self.meal_combo = ctk.CTkComboBox(top, values=["Diyanet"], width=200, command=self.on_meal_change, state="readonly")
        self.meal_combo.set("Diyanet")
        self.meal_combo.pack(side="left", padx=4)

        # Arama
        self.search_entry = ctk.CTkEntry(top, placeholder_text="Ara: 25/30 veya kelime (örn: rahman)", width=260)
        self.search_entry.pack(side="left", padx=12)
        self.search_entry.bind("<Return>", lambda e: self.do_search())
        self.search_entry.bind("<KeyRelease>", self._on_search_key)
        ctk.CTkButton(top, text="Ara", width=60, command=self.do_search).pack(side="left")

        # Ses
        if HAS_SOUND:
            self.audio_btn = ctk.CTkButton(top, text="▶ Dinle", width=80, fg_color="#1f6feb", hover_color="#388bfd", command=self.toggle_audio)
            self.audio_btn.pack(side="left", padx=8)
            self.audio_status = ctk.CTkLabel(top, text="", font=ctk.CTkFont(size=10), text_color="#8b949e")
            self.audio_status.pack(side="left")
        else:
            self.audio_btn = None

        self.update_btn = ctk.CTkButton(top, text="Veritabanını Güncelle", width=180, fg_color="#238636", hover_color="#2ea043", command=self.do_update)
        self.update_btn.pack(side="right", padx=10)

        self.status_lbl = ctk.CTkLabel(top, text="", font=ctk.CTkFont(size=11), text_color="#8b949e")
        self.status_lbl.pack(side="right", padx=8)

        # Search results popup (hidden)
        self.search_results_frame = ctk.CTkFrame(self, fg_color="#161b22", corner_radius=8, border_width=1, border_color="#30363d")
        # not packed initially

        # Main paned
        main = ctk.CTkFrame(self, fg_color="transparent")
        main.pack(fill="both", expand=True, padx=6, pady=6)

        # Left: surah list
        self.surah_panel = SurahListPanel(main, on_select=self.on_surah_select, width=260)
        self.surah_panel.pack(side="left", fill="y", padx=(0,6), pady=0)

        # Center: ayahs
        center = ctk.CTkFrame(main)
        center.pack(side="left", fill="both", expand=True, padx=0)
        self.center_header = ctk.CTkLabel(center, text="", font=ctk.CTkFont(size=15, weight="bold"))
        self.center_header.pack(pady=(8,2))
        self.center_sub = ctk.CTkLabel(center, text="", font=ctk.CTkFont(size=11), text_color="#8b949e")
        self.center_sub.pack(pady=(0,6))
        self.ayah_scroll = ctk.CTkScrollableFrame(center)
        self.ayah_scroll.pack(fill="both", expand=True, padx=6, pady=6)

        # Right: notebooks — çift tık ile ayeti ana ekranda aç
        self.notebook_panel = NotebookPanel(main, width=360, on_ayah_click=self.open_ayah_from_notebook)
        self.notebook_panel.pack(side="right", fill="y", padx=(6,0))

        self.after(200, self.init_db)
        self._search_after_id = None

    def init_db(self):
        if not db_exists(self.db_path):
            messagebox.showwarning("Veritabanı yok", f"Veritabanı bulunamadı:\n{self.db_path}\n\n'Veřitabanını Güncelle' butonuna basın.")
            self.center_header.configure(text="Veritabanı bulunamadı")
            self.center_sub.configure(text="Sağ üstteki 'Veritabanını Güncelle' butonuna basın.")
            return
        try:
            self.conn = get_connection(self.db_path)
            # meal list
            try:
                authors = get_authors(self.conn)
                if authors:
                    self.meal_combo.configure(values=authors)
                    if "Diyanet" in authors:
                        self.meal_combo.set("Diyanet")
                        self.current_author = "Diyanet"
                    else:
                        self.meal_combo.set(authors[0])
                        self.current_author = authors[0]
            except Exception as e:
                print(f"meal list hatası: {e}")
            # FTS kontrol — yoksa oluştur
            try:
                ensure_fts(self.conn)
                cnt = self.conn.execute("SELECT COUNT(*) FROM ayahs_fts").fetchone()[0]
                if cnt == 0:
                    self.status_lbl.configure(text="Arama indeksi oluşturuluyor...")
                    rebuild_fts(self.conn)
                    self.status_lbl.configure(text="Arama hazır")
            except Exception as e:
                print(f"FTS check: {e}")
            surahs = get_surahs(self.conn)
            self.surah_panel.load_surahs([dict(s) for s in surahs])
            self.on_surah_select(1)
            self.status_lbl.configure(text=f"{len(surahs)} sure • {self.current_author}")
        except Exception as e:
            messagebox.showerror("DB Hatası", str(e))

    def on_meal_change(self, value):
        self.current_author = value
        self.status_lbl.configure(text=f"Meal: {value}")
        # mevcut görünümü yenile
        if self.highlight_ayah and self.current_surah:
            # tek ayet modundaysa yeniden render et
            # kontrol: eğer tek ayet modundaysa (1 kart var)
            children = self.ayah_scroll.winfo_children()
            # eğer 1-2 widget varsa tek ayet modudur
            if len(children) <= 3:
                # tek ayet modunu yeniden çağır
                try:
                    first = children[0] if children else None
                    if first and hasattr(first, "ayah_number"):
                        self.render_single_ayah(self.current_surah, first.ayah_number)
                        return
                except Exception:
                    pass
        self.render_surah(self.current_surah, highlight_ayah=self.highlight_ayah)

    def toggle_audio(self):
        if not HAS_SOUND or not self.current_surah:
            return
        if sound_service.is_playing():
            sound_service.stop_audio()
            if self.audio_btn:
                self.audio_btn.configure(text="▶ Dinle")
            if hasattr(self, 'audio_status'):
                self.audio_status.configure(text="Durduruldu")
            return
        # indir veya çal
        if self.audio_btn:
            self.audio_btn.configure(text="⏳ İndiriliyor...", state="disabled")
        def worker():
            try:
                # önce yerel var mı
                if not sound_service.is_audio_available(self.current_surah):
                    if hasattr(self, 'audio_status'):
                        self.after(0, lambda: self.audio_status.configure(text="İndiriliyor..."))
                    path = sound_service.download_surah_audio(self.current_surah)
                    if not path:
                        self.after(0, lambda: messagebox.showwarning("Ses", f"{self.current_surah}. sure sesi indirilemedi.\nİnternet bağlantısını kontrol edin."))
                        self.after(0, lambda: self.audio_btn.configure(text="▶ Dinle", state="normal") if self.audio_btn else None)
                        return
                ok = sound_service.play_audio(self.current_surah)
                self.after(0, lambda: self.audio_btn.configure(text="⏹ Durdur", state="normal") if self.audio_btn else None)
                self.after(0, lambda: self.audio_status.configure(text=f"Çalıyor: {self.current_surah}. sure") if hasattr(self, 'audio_status') else None)
                if not ok:
                    self.after(0, lambda: messagebox.showwarning("Ses", "Ses çalınamadı."))
                    self.after(0, lambda: self.audio_btn.configure(text="▶ Dinle", state="normal") if self.audio_btn else None)
            except Exception as e:
                self.after(0, lambda: messagebox.showerror("Ses hatası", str(e)))
                self.after(0, lambda: self.audio_btn.configure(text="▶ Dinle", state="normal") if self.audio_btn else None)
        threading.Thread(target=worker, daemon=True).start()

    def _on_search_key(self, event=None):
        # canlı arama için debounce
        if self._search_after_id:
            try:
                self.after_cancel(self._search_after_id)
            except Exception:
                pass
        q = self.search_entry.get().strip()
        if not q or len(q) < 2:
            self._hide_search_results()
            return
        # 25/30 pattern ise canlı gösterme
        if parse_surah_ayah(q):
            self._hide_search_results()
            return
        # 2 saniye sonra metin araması önizlemesi
        self._search_after_id = self.after(600, lambda: self._show_live_results(q))

    def _hide_search_results(self):
        try:
            self.search_results_frame.place_forget()
        except Exception:
            pass
        for w in self.search_results_frame.winfo_children():
            w.destroy()

    def _show_live_results(self, query):
        if not self.conn:
            return
        if parse_surah_ayah(query):
            return
        rows = search_ayahs(self.conn, query, limit=8)
        self._hide_search_results()
        if not rows:
            return
        # sonuçları göster (top bar altında)
        self.search_results_frame.place(x=380, y=52, width=420)
        ctk.CTkLabel(self.search_results_frame, text=f"'{query}' için {len(rows)} sonuç", font=ctk.CTkFont(size=11, weight="bold"), text_color="#8b949e").pack(anchor="w", padx=8, pady=(6,4))
        for r in rows[:6]:
            sid = r["surah_id"]
            ano = r["ayah_number"]
            name = r["name_tr"]
            snippet = (r["snippet"] or "")[:70].replace("\n"," ")
            btn = ctk.CTkButton(self.search_results_frame, text=f"{name} {sid}:{ano} — {snippet}", anchor="w", fg_color="transparent", hover_color="#21262d", text_color=("black","white"), command=lambda s=sid, a=ano: self._select_search_result(s,a))
            btn.pack(fill="x", padx=4, pady=1)
        ctk.CTkButton(self.search_results_frame, text="Kapat", width=80, height=22, command=self._hide_search_results, fg_color="#30363d").pack(pady=4)

    def _select_search_result(self, sid, ano):
        self._hide_search_results()
        self.search_entry.delete(0, "end")
        self.search_entry.insert(0, f"{sid}/{ano}")
        self.render_single_ayah(sid, ano)

    def open_ayah_from_notebook(self, surah_id: int, ayah_number: int):
        """Not defterinde çift tıklanan ayeti ana ekranda aç — kelime meali & ses için."""
        if not self.conn:
            return
        self.search_entry.delete(0, "end")
        self.search_entry.insert(0, f"{surah_id}/{ayah_number}")
        self.render_single_ayah(surah_id, ayah_number)

    def on_surah_select(self, surah_id: int):
        if not self.conn:
            return
        self._hide_search_results()
        self.current_surah = surah_id
        self.highlight_ayah = None
        self.render_surah(surah_id)

    def _clear_ayah_scroll(self):
        for w in self.ayah_scroll.winfo_children():
            try:
                w.destroy()
            except Exception:
                pass

    def render_single_ayah(self, surah_id: int, ayah_number: int):
        if hasattr(self, "_render_job") and self._render_job:
            try:
                self.after_cancel(self._render_job)
            except Exception:
                pass
            self._render_job = None
        self._hide_search_results()
        self._clear_ayah_scroll()
        try:
            row = get_single_ayah(self.conn, surah_id, ayah_number, author=self.current_author)
            if not row:
                # yazar yoksa Diyanet fallback
                row = get_single_ayah(self.conn, surah_id, ayah_number, author="Diyanet")
            if not row:
                self.center_header.configure(text="Bulunamadı")
                self.center_sub.configure(text=f"{surah_id}:{ayah_number} bulunamadı")
                return
            surah_row = self.conn.execute("SELECT * FROM surahs WHERE id=?", (surah_id,)).fetchone()
            self.center_header.configure(text=f"Arama sonucu — {row['name_tr']} {surah_id}:{ayah_number}  •  {self.current_author}")
            self.center_sub.configure(text=f"{surah_row['meaning'] if surah_row else ''}  •  Kaynak: https://acikkuran.com/{surah_id}/{ayah_number}")
            self.status_lbl.configure(text=f"{surah_id}:{ayah_number} • {self.current_author}")
            card = AyahCard(
                self.ayah_scroll, self.conn,
                surah_name=row["name_tr"], surah_id=surah_id, ayah_number=ayah_number,
                arabic=row["arabic"], transcription=row["transcription"],
                translation=row["diyanet_text"] or "", footnotes=row["footnotes"] or "",
                ayah_id=row["id"],
                on_add_to_notebook=self.notebook_panel.add_entry_external,
                highlight=True
            )
            card.pack(fill="x", pady=12, padx=8)
            more = ctk.CTkFrame(self.ayah_scroll, fg_color="transparent")
            more.pack(fill="x", pady=8)
            ctk.CTkLabel(more, text=f"Tüm {row['name_tr']} suresini görmek ister misin? ({surah_row['ayah_count']} ayet)", font=ctk.CTkFont(size=12), text_color="#8b949e").pack(pady=4)
            ctk.CTkButton(more, text=f"Tüm sureyi yükle ({surah_row['ayah_count']} ayet)", command=lambda: self.render_surah(surah_id, highlight_ayah=ayah_number)).pack()
            self.current_surah = surah_id
            self.highlight_ayah = ayah_number
        except Exception as e:
            import traceback
            traceback.print_exc()
            ctk.CTkLabel(self.ayah_scroll, text=f"Hata: {e}").pack(pady=20)

    def render_surah(self, surah_id: int, highlight_ayah: int | None = None):
        if hasattr(self, "_render_job") and self._render_job:
            try:
                self.after_cancel(self._render_job)
            except Exception:
                pass
            self._render_job = None
        self._hide_search_results()
        self._clear_ayah_scroll()
        try:
            row = self.conn.execute("SELECT * FROM surahs WHERE id=?", (surah_id,)).fetchone()
            if row:
                self.center_header.configure(text=f"{row['id']}. {row['name_tr']}  —  {row['name_ar'] or ''}")
                self.center_sub.configure(text=f"{row['meaning'] or ''}  •  {row['ayah_count']} ayet  •  Mushaf {row['mushaf_page'] or '-'}  •  {self.current_author}")
            ayahs = get_ayahs_for_surah(self.conn, surah_id, author=self.current_author)
            # eğer seçili mealde yoksa Diyanet fallback
            if not ayahs or not ayahs[0]["diyanet_text"]:
                ayahs = get_ayahs_for_surah(self.conn, surah_id, author="Diyanet")
            name_tr = row["name_tr"] if row else str(surah_id)
            total = len(ayahs)
            self._ayahs_cache = ayahs
            self._ayahs_name = name_tr
            self._ayahs_surah = surah_id
            self._ayahs_highlight = highlight_ayah
            self._ayahs_shown = 0
            self._load_more_ayahs(initial=True)
        except Exception as e:
            import traceback
            traceback.print_exc()
            ctk.CTkLabel(self.ayah_scroll, text=f"Hata: {e}").pack(pady=20)

    def _load_more_ayahs(self, initial=False):
        if not hasattr(self, "_ayahs_cache") or not self._ayahs_cache:
            return
        start = self._ayahs_shown
        chunk = 40
        end = min(start + chunk, len(self._ayahs_cache))
        name_tr = self._ayahs_name
        surah_id = self._ayahs_surah
        highlight_ayah = self._ayahs_highlight
        for w in list(self.ayah_scroll.winfo_children()):
            if getattr(w, "_is_load_more", False):
                w.destroy()
        for a in self._ayahs_cache[start:end]:
            try:
                card = AyahCard(
                    self.ayah_scroll, self.conn,
                    surah_name=name_tr, surah_id=surah_id, ayah_number=a["ayah_number"],
                    arabic=a["arabic"], transcription=a["transcription"],
                    translation=a["diyanet_text"] or "", footnotes=a["footnotes"] or "",
                    ayah_id=a["id"],
                    on_add_to_notebook=self.notebook_panel.add_entry_external,
                    highlight=(highlight_ayah is not None and a["ayah_number"] == highlight_ayah)
                )
                card.pack(fill="x", pady=6, padx=4)
            except Exception as e:
                print(f"kart hatası {surah_id}:{a['ayah_number']} {e}")
        self._ayahs_shown = end
        total = len(self._ayahs_cache)
        if end < total:
            more = ctk.CTkFrame(self.ayah_scroll, fg_color="transparent")
            more._is_load_more = True
            more.pack(fill="x", pady=8)
            remaining = total - end
            ctk.CTkLabel(more, text=f"{end}/{total} ayet gösteriliyor — {remaining} ayet daha var", font=ctk.CTkFont(size=11), text_color="#8b949e").pack(pady=2)
            ctk.CTkButton(more, text=f"Daha fazla yükle (+{min(40, remaining)})", command=self._load_more_ayahs).pack(pady=4)
            self.status_lbl.configure(text=f"{name_tr} {end}/{total} • {self.current_author}")
        else:
            self.status_lbl.configure(text=f"{name_tr} — {total} ayet • {self.current_author}")
            if highlight_ayah:
                self.after(150, lambda: self._scroll_to_ayah(highlight_ayah))

    def _scroll_to_ayah(self, ayah_number):
        try:
            self.update_idletasks()
            target = None
            for child in self.ayah_scroll.winfo_children():
                if hasattr(child, "ayah_number") and child.ayah_number == ayah_number:
                    target = child
                    break
            if not target:
                return
            canvas = getattr(self.ayah_scroll, "_parent_canvas", None)
            if canvas is None:
                return
            bbox = canvas.bbox("all")
            if not bbox:
                canvas.yview_moveto(0)
                y = target.winfo_y()
                total = self.ayah_scroll.winfo_height()
                if total > 0:
                    canvas.yview_moveto(max(0, (y - 60) / total))
                return
            total_h = bbox[3] - bbox[1]
            if total_h <= 0:
                return
            y = target.winfo_y()
            view_h = canvas.winfo_height()
            frac = max(0, min(1, (y - view_h/3) / total_h))
            canvas.yview_moveto(frac)
            try:
                target.configure(border_width=2, border_color="#2ea043")
            except Exception:
                pass
        except Exception as e:
            print(f"scroll hatası: {e}")

    def do_search(self):
        q = self.search_entry.get().strip()
        if not q:
            return
        self._hide_search_results()
        parsed = parse_surah_ayah(q)
        if parsed:
            sid, ano = parsed
            if not self.conn:
                messagebox.showwarning("DB yok", "Önce veritabanını güncelleyin.")
                return
            row = get_single_ayah(self.conn, sid, ano, author=self.current_author)
            if not row:
                row = get_single_ayah(self.conn, sid, ano, author="Diyanet")
            if not row:
                cnt_row = self.conn.execute('SELECT ayah_count, name_tr FROM surahs WHERE id=?', (sid,)).fetchone()
                if cnt_row:
                    max_a = cnt_row["ayah_count"]
                    name = cnt_row["name_tr"]
                    messagebox.showwarning("Bulunamadı", f"{sid}:{ano} bulunamadı. {name} suresi en fazla {max_a} ayettir.")
                else:
                    messagebox.showwarning("Bulunamadı", f"{sid}:{ano} bulunamadı. Sure {sid} mevcut değil.")
                return
            self.render_single_ayah(sid, ano)
            return
        # metin içi arama
        rows = search_ayahs(self.conn, q, limit=12)
        if not rows:
            messagebox.showinfo("Arama", f"'{q}' için sonuç bulunamadı.")
            return
        # ilk sonucu doğrudan göster, diğerleri için popup
        first = rows[0]
        self.render_single_ayah(first["surah_id"], first["ayah_number"])
        # ek sonuçları göster
        self._show_text_search_results(q, rows)

    def _show_text_search_results(self, query, rows):
        self._hide_search_results()
        if len(rows) <= 1:
            return
        self.search_results_frame.place(x=380, y=52, width=460)
        ctk.CTkLabel(self.search_results_frame, text=f"'{query}' — {len(rows)} sonuç (ilk 8)", font=ctk.CTkFont(size=11, weight="bold"), text_color="#8b949e").pack(anchor="w", padx=8, pady=(6,4))
        for r in rows[:8]:
            sid = r["surah_id"]
            ano = r["ayah_number"]
            name = r["name_tr"]
            snippet = (r["snippet"] or "")[:80].replace("\n"," ")
            btn = ctk.CTkButton(self.search_results_frame, text=f"{name} {sid}:{ano} — {snippet}", anchor="w", fg_color="transparent", hover_color="#21262d", text_color=("black","white"), command=lambda s=sid, a=ano: self._select_search_result(s,a))
            btn.pack(fill="x", padx=4, pady=1)
        ctk.CTkButton(self.search_results_frame, text="Kapat", width=80, height=22, command=self._hide_search_results, fg_color="#30363d").pack(pady=4)

    def _select_search_result(self, sid, ano):
        self._hide_search_results()
        self.search_entry.delete(0, "end")
        self.search_entry.insert(0, f"{sid}/{ano}")
        self.render_single_ayah(sid, ano)

    def do_update(self):
        if not messagebox.askyesno("Güncelle", "Veritabanı internetten yeniden indirilecek (6236 ayet, ~15-25 dk, ~30MB).\nDevam edilsin mi?"):
            return
        self.update_btn.configure(state="disabled", text="İndiriliyor...")
        self.status_lbl.configure(text="İndiriliyor, lütfen bekleyin...")

        def worker():
            try:
                from app.services.scraper import scrape_all
                import tempfile, shutil
                tmp = Path(tempfile.gettempdir()) / "quran_tmp.db"
                if tmp.exists():
                    tmp.unlink()
                def progress(c, t, m):
                    self.after(0, lambda: self.status_lbl.configure(text=f"{c}/{t}  {m}"))
                def log(m):
                    print(m)
                result = scrape_all(db_path=tmp, progress_cb=progress, log_cb=log)
                self.after(0, lambda: self._finish_update(tmp, result))
            except Exception as e:
                self.after(0, lambda: self._fail_update(str(e)))

        threading.Thread(target=worker, daemon=True).start()

    def _finish_update(self, tmp_path, result):
        try:
            import shutil
            if self.conn:
                self.conn.close()
                self.conn = None
            shutil.move(str(tmp_path), str(self.db_path))
            self.conn = get_connection(self.db_path)
            # yenile meal listesi
            try:
                authors = get_authors(self.conn)
                if authors:
                    self.meal_combo.configure(values=authors)
            except Exception:
                pass
            surahs = get_surahs(self.conn)
            self.surah_panel.load_surahs([dict(s) for s in surahs])
            self.on_surah_select(1)
            self.status_lbl.configure(text=f"Güncellendi: {result['surahs']} sure, {result['ayahs']} ayet")
            messagebox.showinfo("Tamamlandı", f"Veritabanı güncellendi:\n{result['surahs']} sure, {result['ayahs']} ayet")
        except Exception as e:
            messagebox.showerror("Hata", str(e))
        finally:
            self.update_btn.configure(state="normal", text="Veritabanını Güncelle")

    def _fail_update(self, msg):
        self.update_btn.configure(state="normal", text="Veritabanını Güncelle")
        self.status_lbl.configure(text="Güncelleme başarısız")
        messagebox.showerror("Güncelleme hatası", msg)
