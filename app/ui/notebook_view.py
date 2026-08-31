import customtkinter as ctk
from tkinter import messagebox
from app.services import notebook
from app.services.clipboard import copy_to_clipboard, format_ayah_for_clipboard

class NotebookPanel(ctk.CTkFrame):
    def __init__(self, master, on_ayah_click=None, **kwargs):
        super().__init__(master, **kwargs)
        self.current_id = None
        self.on_ayah_click = on_ayah_click  # tek tık -> ana ekranda aç

        title = ctk.CTkLabel(self, text="Not Defterleri", font=ctk.CTkFont(size=14, weight="bold"))
        title.pack(pady=(8,4))

        # toolbar
        tb = ctk.CTkFrame(self, fg_color="transparent")
        tb.pack(fill="x", padx=6, pady=4)
        ctk.CTkButton(tb, text="+ Yeni", width=70, command=self._new).pack(side="left", padx=2)
        ctk.CTkButton(tb, text="Yenile", width=60, command=self.refresh).pack(side="left", padx=2)
        ctk.CTkButton(tb, text="Sil", width=50, fg_color="#da3633", hover_color="#f85149", command=self._delete).pack(side="left", padx=2)

        # dropdown
        self.combo = ctk.CTkComboBox(self, values=[], command=self._on_select)
        self.combo.pack(fill="x", padx=8, pady=4)

        # rename -> dosya adı = başlık, .docx olarak kaydeder
        rn = ctk.CTkFrame(self, fg_color="transparent")
        rn.pack(fill="x", padx=6, pady=2)
        self.rename_entry = ctk.CTkEntry(rn, placeholder_text="Defter adını düzenle (= dosya adı)")
        self.rename_entry.pack(side="left", fill="x", expand=True, padx=(0,4))
        ctk.CTkButton(rn, text="Kaydet ad", width=80, command=self._rename).pack(side="left")
        self.docx_status = ctk.CTkLabel(self, text="", font=ctk.CTkFont(size=10), text_color="#8b949e", anchor="w")
        self.docx_status.pack(fill="x", padx=8, pady=(0,2))

        # entries scroll
        self.scroll = ctk.CTkScrollableFrame(self)
        self.scroll.pack(fill="both", expand=True, padx=4, pady=4)

        self.refresh()

    def refresh(self):
        nbs = notebook.list_notebooks()
        titles = [f"{n['title']} ({n['id']})" for n in nbs]
        # store mapping
        self._map = {f"{n['title']} ({n['id']})": n for n in nbs}
        self.combo.configure(values=titles)
        if nbs:
            if self.current_id is None or self.current_id not in [n["id"] for n in nbs]:
                self.current_id = nbs[0]["id"]
            # set combo
            for k, v in self._map.items():
                if v["id"] == self.current_id:
                    self.combo.set(k)
                    break
            self._render()
        else:
            self.combo.set("")
            for w in self.scroll.winfo_children():
                w.destroy()
            ctk.CTkLabel(self.scroll, text="Henüz defter yok. + Yeni ile oluştur.").pack(pady=20)

    def _on_select(self, value):
        nb = self._map.get(value)
        if nb:
            self.current_id = nb["id"]
            self._render()

    def _render(self):
        for w in self.scroll.winfo_children():
            w.destroy()
        if not self.current_id:
            return
        nb = notebook.load_notebook(self.current_id)
        if not nb:
            return
        self.rename_entry.delete(0, "end")
        self.rename_entry.insert(0, nb["title"])
        # docx durumunu göster
        try:
            dp = notebook.get_docx_path(self.current_id)
            if dp:
                self.docx_status.configure(text=f"Word: {dp.name}")
            else:
                self.docx_status.configure(text="Word dosyası yok — bir ayet ekleyince oluşacak")
        except Exception:
            self.docx_status.configure(text="")
        if not nb["entries"]:
            ctk.CTkLabel(self.scroll, text="Bu defter boş. Ayet kartından 'Not defterine ekle' ile ekle.").pack(pady=12)
            return
        for idx, e in enumerate(nb["entries"]):
            card = ctk.CTkFrame(self.scroll, fg_color="#161b22", corner_radius=6)
            card.pack(fill="x", pady=4, padx=2)
            # tek tık ile ana ekranda aç — kelime meali / dinleme için
            if self.on_ayah_click and e.get("surah_id") and e.get("ayah_number"):
                sid = e["surah_id"]
                ano = e["ayah_number"]
                def _clk(s=sid, a=ano):
                    return lambda event: self.on_ayah_click(s, a)
                card.bind("<Button-1>", _clk())
                card.configure(cursor="hand2")
                tip = ctk.CTkLabel(card, text="Tıkla: ana ekranda aç", font=ctk.CTkFont(size=9), text_color="#6e7681", anchor="w")
                tip.pack(fill="x", padx=8, pady=(0,2))
            hdr = ctk.CTkLabel(card, text=f"{e.get('ref','')}  •  {e.get('surah_name','')}  (tıkla: aç)", font=ctk.CTkFont(size=11, weight="bold"), text_color="#8b949e", anchor="w")
            hdr.pack(fill="x", padx=8, pady=(6,2))
            if self.on_ayah_click and e.get("surah_id"):
                hdr.bind("<Button-1>", _clk())
                hdr.configure(cursor="hand2")
            if e.get("arabic"):
                ar_lbl = ctk.CTkLabel(card, text=e["arabic"], font=ctk.CTkFont(size=14), wraplength=320, justify="right")
                ar_lbl.pack(anchor="e", padx=8)
                if self.on_ayah_click:
                    ar_lbl.bind("<Button-1>", _clk())
                    ar_lbl.configure(cursor="hand2")
            if e.get("transcription"):
                tr_lbl = ctk.CTkLabel(card, text=e["transcription"], font=ctk.CTkFont(size=10), text_color="#8b949e", wraplength=320, justify="left")
                tr_lbl.pack(anchor="w", padx=8, pady=1)
                if self.on_ayah_click:
                    tr_lbl.bind("<Button-1>", _clk())
                    tr_lbl.configure(cursor="hand2")
            if e.get("translation"):
                tl_lbl = ctk.CTkLabel(card, text=f"\"{e['translation']}\"", font=ctk.CTkFont(size=12), wraplength=320, justify="left")
                tl_lbl.pack(anchor="w", padx=8, pady=2)
                if self.on_ayah_click:
                    tl_lbl.bind("<Button-1>", _clk())
                    tl_lbl.configure(cursor="hand2")
            # kelime meali özeti
            words = e.get("words") or []
            if words:
                wp = ctk.CTkLabel(card, text="Kelime Meali: " + "  •  ".join([f"{w.get('arabic','')}={w.get('meaning','')}" for w in words[:6]]) + (f" (+{len(words)-6} daha)" if len(words)>6 else ""), font=ctk.CTkFont(size=10), text_color="#8b949e", wraplength=320, justify="left")
                wp.pack(anchor="w", padx=8, pady=(0,2))
                if self.on_ayah_click:
                    wp.bind("<Button-1>", _clk())
                    wp.configure(cursor="hand2")
            # note editor
            note_entry = ctk.CTkEntry(card, placeholder_text="Not ekle...")
            note_entry.pack(fill="x", padx=8, pady=4)
            note_entry.insert(0, e.get("note",""))
            def make_save(i, entry_widget):
                def save():
                    notebook.update_entry_note(self.current_id, i, entry_widget.get())
                    self.refresh()
                return save
            def make_copy(ee):
                def cpy():
                    txt = format_ayah_for_clipboard(ee.get("arabic",""), ee.get("transcription",""), ee.get("translation",""), ee.get("surah_name",""), ee.get("surah_id",0), ee.get("ayah_number",0))
                    copy_to_clipboard(txt, card)
                return cpy
            def make_del(i):
                def d():
                    notebook.remove_entry(self.current_id, i)
                    self.refresh()
                return d
            btns = ctk.CTkFrame(card, fg_color="transparent")
            btns.pack(fill="x", padx=4, pady=(0,6))
            ctk.CTkButton(btns, text="Notu kaydet", width=90, height=24, command=make_save(idx, note_entry)).pack(side="left", padx=2)
            ctk.CTkButton(btns, text="Kopyala", width=70, height=24, command=make_copy(e)).pack(side="left", padx=2)
            ctk.CTkButton(btns, text="Sil", width=50, height=24, fg_color="#da3633", hover_color="#f85149", command=make_del(idx)).pack(side="left", padx=2)

    def _new(self):
        # simple dialog
        dialog = ctk.CTkInputDialog(text="Yeni defter adı:", title="Yeni Defter")
        name = dialog.get_input()
        if name:
            nb = notebook.create_notebook(name)
            self.current_id = nb["id"]
            self.refresh()

    def _delete(self):
        if not self.current_id:
            return
        if messagebox.askyesno("Sil", "Bu defteri silmek istiyor musun?"):
            notebook.delete_notebook(self.current_id)
            self.current_id = None
            self.refresh()

    def _rename(self):
        if not self.current_id:
            return
        new = self.rename_entry.get().strip()
        if not new:
            messagebox.showwarning("Uyarı", "Dosya adı boş olamaz.")
            return
        try:
            notebook.rename_notebook(self.current_id, new)
            dp = notebook.get_docx_path(self.current_id)
            self.refresh()
            if dp and dp.exists():
                messagebox.showinfo("Kaydedildi", f"Word dosyası olarak kaydedildi:\n{dp}\n\nAynı klasörde .docx uzantısıyla bulabilirsiniz.")
            else:
                messagebox.showinfo("Kaydedildi", f"Defter adı '{new}' olarak güncellendi.\nWord dosyası: {new}.docx")
        except Exception as e:
            messagebox.showerror("Hata", str(e))

    # called from ayah card — returns False if duplicate, else True
    def add_entry_external(self, entry: dict):
        # if no notebook, create default
        if not self.current_id:
            nbs = notebook.list_notebooks()
            if not nbs:
                nb = notebook.create_notebook("Genel")
                self.current_id = nb["id"]
            else:
                self.current_id = nbs[0]["id"]
        # mükerrer kontrol için önce say
        before = None
        try:
            nb0 = notebook.load_notebook(self.current_id)
            before = len(nb0["entries"]) if nb0 else 0
        except Exception:
            before = 0
        try:
            result = notebook.add_entry(self.current_id, entry)
            after = len(result["entries"]) if result else before
            self.refresh()
            # eğer sayı artmadıysa mükerrer
            if after == before:
                return False
            return True
        except FileNotFoundError:
            nb = notebook.create_notebook("Genel")
            self.current_id = nb["id"]
            result = notebook.add_entry(self.current_id, entry)
            self.refresh()
            return True
