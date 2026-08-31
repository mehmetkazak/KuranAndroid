import customtkinter as ctk

class SurahListPanel(ctk.CTkFrame):
    def __init__(self, master, on_select, **kwargs):
        super().__init__(master, **kwargs)
        self.on_select = on_select
        self.surahs = []
        self.filtered = []
        self.buttons = []

        title = ctk.CTkLabel(self, text="Sureler (114)", font=ctk.CTkFont(size=14, weight="bold"))
        title.pack(pady=(8,4))

        self.filter_entry = ctk.CTkEntry(self, placeholder_text="Sure ara...", height=30)
        self.filter_entry.pack(fill="x", padx=8, pady=(0,6))
        self.filter_entry.bind("<KeyRelease>", self._on_filter)

        self.scroll = ctk.CTkScrollableFrame(self)
        self.scroll.pack(fill="both", expand=True, padx=4, pady=4)

    def load_surahs(self, surahs):
        self.surahs = surahs
        self.filtered = list(surahs)
        self._render()

    def _on_filter(self, _event=None):
        q = self.filter_entry.get().strip().lower()
        if not q:
            self.filtered = list(self.surahs)
        else:
            self.filtered = [s for s in self.surahs if q in s["name_tr"].lower() or q in s["slug"].lower() or q in str(s["id"])]
        self._render()

    def _render(self):
        for w in self.scroll.winfo_children():
            w.destroy()
        self.buttons.clear()
        for s in self.filtered:
            txt = f"{s['id']}. {s['name_tr']}  • {s['ayah_count']} ayet"
            sub = f"{s['meaning']}  •  Sayfa {s['mushaf_page'] or '-'}"
            frame = ctk.CTkFrame(self.scroll, fg_color="#161b22", corner_radius=6)
            frame.pack(fill="x", pady=2, padx=2)
            btn = ctk.CTkButton(frame, text=txt, anchor="w", fg_color="transparent", text_color=("black","white"), hover_color="#21262d", command=lambda sid=s["id"]: self.on_select(sid))
            btn.pack(fill="x", padx=4, pady=(4,0))
            lbl = ctk.CTkLabel(frame, text=sub, font=ctk.CTkFont(size=10), text_color="#8b949e", anchor="w")
            lbl.pack(fill="x", padx=8, pady=(0,4))
            # clickable frame
            frame.bind("<Button-1>", lambda e, sid=s["id"]: self.on_select(sid))
