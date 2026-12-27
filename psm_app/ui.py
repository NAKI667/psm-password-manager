import argparse
import math
import secrets
import time
import tkinter as tk
from tkinter import ttk

from .clipboard import TemporaryCopy
from .security import generate_password, password_strength_label
from .storage import VaultStore, VaultError

IDLE_SECONDS = 300
VIOLET = "#6D28D9"


class PasswordManagerApp:
    def __init__(self, root, demo=False, demo_only=False):
        self.root = root
        self.demo_only = demo_only
        self.demo = self.en = False
        self.session = self.store = None
        self.query = ""
        self.selected = None
        self.page = "start"
        self.length = 16
        self.groups = [True] * 4
        self.generated = ""
        self.clip = TemporaryCopy(root)
        self.style = ttk.Style(root)
        self.style.theme_use("clam")
        self.bg, self.panel, self.field_bg = "#080809", "#111113", "#1b1b20"
        self.fg, self.dim, self.line, self.ink, self.wash = "#f7f6fa", "#aaa9b6", "#35343d", "#b99aff", "#291c40"
        root.configure(bg=self.bg)
        root.option_add("*selectBackground", VIOLET)
        root.option_add("*selectForeground", "white")
        root.option_add("*highlightThickness", 0)
        self.style.configure("Vertical.TScrollbar", background=self.line, troughcolor=self.panel,
                             bordercolor=self.panel, lightcolor=self.line, darkcolor=self.line,
                             arrowcolor=self.fg)
        self.style.map("Vertical.TScrollbar", background=[("pressed", VIOLET), ("active", self.wash)])
        if root.tk.call("tk", "windowingsystem") == "win32":
            import ctypes
            try:
                hwnd = ctypes.windll.user32.GetParent(ctypes.c_void_p(root.winfo_id()))
                ctypes.windll.dwmapi.DwmSetWindowAttribute(
                    ctypes.c_void_p(hwnd), 20, ctypes.byref(ctypes.c_int(1)), 4)
            except (AttributeError, OSError):
                pass
        root.title("PSM   ·   NAKI")
        root.geometry("1080x714")
        root.minsize(890, 630)
        root.protocol("WM_DELETE_WINDOW", self.destroy)
        for event in ("<KeyPress>", "<ButtonPress>", "<Motion>", "<MouseWheel>"):
            root.bind_all(event, self.activity, add="+")
        root.bind("<Control-k>", self.quick)
        root.bind("<Escape>", self.escape)
        if demo or demo_only:
            self.start_demo()
        else:
            self.render()
        self.tick()

    def activity(self, event=None):
        if self.session:
            now = time.monotonic()
            if event is not None and now >= self.deadline:
                self.lock()
                return "break"
            self.deadline = now + IDLE_SECONDS

    def tick(self):
        if self.session and time.monotonic() >= self.deadline:
            self.lock()
        self.timer = self.root.after(1000, self.tick)

    def release(self):
        self.clip.clear()
        self.session = None
        if self.store:
            self.store.close()
        self.store = self.selected = None
        self.query = self.generated = self.prefill = ""
        self.search = None
        self.demo = False

    def destroy(self):
        self.root.after_cancel(self.timer)
        self.release()
        self.root.destroy()

    def lock(self):
        self.release()
        self.go("start")

    def start_demo(self):
        self.release()
        self.demo = True
        self.store = VaultStore(":memory:")
        key = secrets.token_urlsafe()
        self.store.initialize(key)
        self.session = self.store.unlock(key)
        for name in ("Orbit", "Luma", "Forma", "Mori", "Vela"):
            self.session.add_entry(name, f"demo@{name.lower()}.example",
                                   generate_password(), "PSM  /  DEMO")
        self.activity()
        self.go("vault")

    def local(self):
        if self.demo_only or self.demo:
            return
        self.store = VaultStore()
        self.go("unlock")

    def t(self, tr, en):
        return en if self.en else tr

    def frame(self, parent, color=None, side="top", fill="x", expand=False, **pack):
        obj = tk.Frame(parent, bg=color or parent["bg"])
        obj.pack(side=side, fill=fill, expand=expand, **pack)
        return obj

    def label(self, parent, text, size=14, color=None, bold=False, **pack):
        obj = tk.Label(parent, text=text, font=("Segoe UI", -size, "bold" if bold else "normal"),
                       bg=parent["bg"], fg=color or self.fg, anchor="w", padx=0, pady=0)
        obj.pack(**pack)
        return obj

    def button(self, parent, text, command, primary=False, side="left", active=False, **pack):
        bg = VIOLET if primary else self.wash if active else parent["bg"]
        obj = tk.Button(parent, text=text, command=command, cursor="hand2",
                        font=("Segoe UI", -14, "bold" if primary else "normal"),
                        bg=bg, fg="white" if primary else self.ink if active else self.fg,
                        activebackground=self.wash, activeforeground=self.ink,
                        relief="flat", bd=0, padx=14, pady=9, highlightthickness=0)
        obj.pack(side=side, **pack)
        return obj

    def field(self, parent, value="", secret=False):
        box = self.frame(parent, self.field_bg, pady=5)
        obj = tk.Entry(box, bg=self.field_bg, fg=self.fg, insertbackground=self.fg,
                       relief="flat", font=("Segoe UI", -16), show="•" if secret else "",
                       exportselection=False, selectbackground=VIOLET)
        obj.pack(fill="x", padx=12, pady=9)
        obj.insert(0, value)
        return obj

    def dial(self, parent, size):
        c = tk.Canvas(parent, width=size, height=size, bg=parent["bg"], highlightthickness=0)
        c.pack(side="right")
        r = size / 2
        for n in (.96, .89, .67, .46):
            c.create_oval(r*(1-n), r*(1-n), r*(1+n), r*(1+n), outline=self.line)
        for i in range(80):
            a = i * math.pi / 40
            x, y = math.cos(a)*r, math.sin(a)*r
            f = .72 if i % 5 == 0 else .79
            c.create_line(r+x*f, r+y*f, r+x*.86, r+y*.86, fill=self.ink)
        c.create_arc(.33*r, .33*r, 1.67*r, 1.67*r, start=90, extent=92,
                     style="arc", outline=VIOLET, width=4)
        c.create_line(r, r, r, r*1.17, fill=self.ink, width=6)
        c.create_oval(.9*r, .83*r, 1.1*r, 1.03*r, fill=self.ink, outline="")

    def go(self, page):
        self.page = page
        self.render()

    def quick(self, event=None):
        if self.session and self.page in ("vault", "generator", "palette"):
            self.go("palette")
        return "break"

    def escape(self, event):
        if self.page == "unlock":
            self.lock()
        elif self.session and self.page != "vault":
            self.go("vault")

    def toggle_language(self):
        self.en = not self.en
        self.render()

    def render(self):
        for child in self.root.winfo_children():
            child.destroy()
        self.root.configure(bg=self.bg)
        t = self.t
        bar = self.frame(self.root, padx=30, pady=16)
        self.label(bar, "PSM", 23, self.ink, True, side="left", padx=(0, 18))
        if self.session and self.page == "edit":
            self.button(bar, t("Kilitle", "Lock"), self.lock, side="right", active=True)
        elif self.session:
            for page, name in (("vault", t("Kasa", "Vault")), ("palette", t("Hızlı ara", "Search")+"   Ctrl+K"),
                               ("generator", t("Üretici", "Generator"))):
                self.button(bar, name, lambda p=page: self.go(p), active=self.page == page)
            self.button(bar, t("Kilitle", "Lock"), self.lock, side="right", active=True)
        if self.page not in ("edit", "unlock"):
            self.button(bar, "TR" if self.en else "EN", self.toggle_language, side="right")
        tk.Frame(self.root, bg=self.line, height=1).pack(fill="x")
        foot = self.frame(self.root, side="bottom", padx=36, pady=15)
        self.status = self.label(foot, "", 13, self.ink, side="right")
        self.label(foot, "DEMO   /   "+t("Geçici örnekler", "Temporary samples") if self.demo or self.demo_only
                   else t("Yerel kasa", "Local vault"), 13, self.dim, side="left")
        if self.session:
            self.label(foot, t("5 dk sonra otomatik kilit", "Auto-lock after 5 min"), 13, self.dim,
                       side="left", padx=20)
        self.body = self.frame(self.root, fill="both", expand=True, padx=36, pady=(24, 0))
        getattr(self, self.page)()

    def center(self, width):
        box = tk.Frame(self.body, bg=self.panel)
        box.place(relx=.5, rely=.5, anchor="center", width=width)
        return self.frame(box, padx=32, pady=26)

    def start(self):
        box = self.center(560)
        top = self.frame(box, pady=(0, 22))
        self.dial(top, 138)
        self.label(top, "PSM   /   NAKI", 13, self.ink, True, anchor="w", pady=(22, 6))
        self.label(top, self.t("Parola kasası", "Password vault"), 35, bold=True, anchor="w")
        if not self.demo_only:
            self.button(box, self.t("Yerel kasayı aç", "Open local vault"), self.local, True, "top", fill="x")
        self.button(box, self.t("Demoyu başlat", "Launch demo"), self.start_demo, self.demo_only, "top",
                    active=True, fill="x", pady=10)
        self.label(box, self.t("Demo kapanınca örnek kayıtlar silinir.", "Demo entries disappear on exit."), 14, self.dim)

    def unlock(self):
        t = self.t
        setup = not self.store.is_initialized()
        box = self.center(494)
        self.label(box, t("Kasa oluştur", "Create vault") if setup else t("Kasa kilitli", "Vault locked"),
                   30, bold=True, anchor="w", pady=(0, 18))
        self.label(box, t("Ana parola", "Master password"), color=self.dim, anchor="w")
        password = self.field(box, secret=True)
        password.focus_set()
        if setup:
            self.label(box, t("Tekrar gir · en az 10 karakter", "Confirm · 10 characters minimum"),
                       color=self.dim, anchor="w")
            confirm = self.field(box, secret=True)

        def submit(event=None):
            try:
                if not self.store.is_initialized():
                    if password.get() != confirm.get() or len(password.get()) < 10:
                        self.status.config(text=t("Uzunluğu ve eşleşmeyi kontrol et.", "Check length and confirmation."))
                        return
                    self.store.initialize(password.get())
                self.session = self.store.unlock(password.get())
            except VaultError:
                self.status.config(text=t("Kasa açılamadı.", "Could not unlock vault."))
                return
            self.activity()
            self.go("vault")

        box2 = self.frame(box, pady=(15, 0))
        self.button(box2, t("Geri", "Back"), self.lock)
        self.button(box2, t("Devam", "Continue"), submit, True, "right")
        (confirm if setup else password).bind("<Return>", submit)

    def vault(self):
        left = self.frame(self.body, self.panel, "left", "y", padx=(0, 2))
        self.details = self.frame(self.body, self.panel, "left", "both", True)
        col = self.frame(left, fill="both", expand=True, padx=21, pady=20)
        top = self.frame(col, pady=(0, 12))
        self.label(top, self.t("Kasam", "My vault"), 25, bold=True, side="left")
        self.button(top, self.t("+  Yeni", "+  New"), lambda: self.editor(False), True, "right")
        self.search_panel(col, False)

    def palette(self):
        box = self.center(680)
        self.label(box, self.t("Hızlı erişim", "Quick access"), 32, bold=True, anchor="w", pady=(0, 10))
        self.search_panel(box, True)
        self.label(box, self.t("↑ ↓   Seç          Enter   Aç          Esc   Geri",
                               "↑ ↓   Select          Enter   Open          Esc   Back"),
                   14, self.dim, anchor="w", pady=(12, 0))

    def search_panel(self, col, quick):
        self.label(col, self.t("Kayıtlarda ara", "Search entries"), 13, self.dim, anchor="w")
        search = self.field(col, "" if quick else self.query)
        self.search = search
        area = self.frame(col, fill="both", expand=True, pady=(8, 0))
        self.style.configure("Vault.Treeview", rowheight=44, font=("Segoe UI", -16),
                             background=self.panel, fieldbackground=self.panel, foreground=self.fg,
                             borderwidth=0, relief="flat", lightcolor=self.panel, darkcolor=self.panel)
        self.style.map("Vault.Treeview", background=[("selected", self.wash)],
                       foreground=[("selected", self.ink)])
        items = ttk.Treeview(area, style="Vault.Treeview", columns=("title",), show="",
                             height=5, selectmode="browse")
        items.column("title", width=270, stretch=True)
        scroll = ttk.Scrollbar(area, command=items.yview)
        items.configure(yscrollcommand=scroll.set)
        items.pack(side="left", fill="both", expand=True)
        ids = []

        def select(event=None):
            if not ids or not items.selection():
                return
            self.selected = int(items.selection()[0])
            if quick:
                self.query = ""
                self.go("vault")
            else:
                self.show_details()

        def move(step):
            if ids:
                current = int(items.selection()[0]) if items.selection() else ids[0]
                key = str(ids[(ids.index(current) + step) % len(ids)])
                items.selection_set(key)
                items.focus(key)
                items.see(key)
                if not quick:
                    select()
            return "break"

        def refresh():
            if not quick:
                self.query = search.get()
            ids.clear()
            items.delete(*items.get_children())
            for row in self.session.list_entries(search.get()):
                ids.append(row.entry_id)
                title = row.service + ("    ·    " + row.username if quick else "")
                items.insert("", "end", iid=str(row.entry_id), values=("   " + title,))
            if len(ids) > 5:
                scroll.pack(side="right", fill="y")
            else:
                scroll.pack_forget()
            if ids:
                index = ids.index(self.selected) if self.selected in ids else 0
                key = str(ids[index])
                items.selection_set(key)
                items.focus(key)
                items.see(key)
                if not quick:
                    select()
            else:
                items.insert("", "end", values=(self.t("   Kayıt yok", "   No entries"),))
                if not quick:
                    self.selected = None
                    self.show_details()

        def click(event):
            key = items.identify_row(event.y)
            if key and ids:
                items.selection_set(key)
                select()
            return "break"

        items.bind("<Button-1>", click)
        items.bind("<Return>", select)
        items.bind("<Up>", lambda e: move(-1))
        items.bind("<Down>", lambda e: move(1))
        query_var = tk.StringVar(master=search, value=search.get())
        search.configure(textvariable=query_var)
        search.query_var = query_var
        trace = query_var.trace_add("write", lambda *_: refresh())
        search.bind("<Destroy>", lambda e: query_var.trace_remove("write", trace))
        search.bind("<Return>", lambda e: select() if ids else None)
        search.bind("<Down>", lambda e: move(1))
        search.bind("<Up>", lambda e: move(-1))
        search.focus_set()
        refresh()

    def copy(self, value):
        ok = self.clip.copy(value)
        self.status.config(text=self.t("Kopyalandı · 20 sn", "Copied · 20 s") if ok
                           else self.t("Pano kullanılamıyor", "Clipboard unavailable"))

    def show_details(self):
        for w in self.details.winfo_children():
            w.destroy()
        box = self.frame(self.details, padx=32, pady=24, fill="both", expand=True)
        t = self.t
        if not self.selected:
            self.label(box, t("Kayıt seçilmedi", "No entry selected"), 21, self.dim)
            return
        entry = self.session.get_entry(self.selected)
        top = self.frame(box, pady=(0, 16))
        self.dial(top, 134)
        self.label(top, t("KASA   /   KAYIT", "VAULT   /   ENTRY"), 12, self.ink, True,
                   anchor="w", pady=(24, 6))
        self.label(top, entry.service, 32, bold=True, fill="x")
        for title, value, secret in [(t("Kullanıcı adı", "Username"), entry.username, False),
                                     (t("Parola", "Password"), entry.password, True)]:
            tk.Frame(box, bg=self.line, height=1).pack(fill="x")
            self.label(box, title, 13, self.dim, anchor="w", pady=(10, 0))
            row = self.frame(box, pady=(0, 10))
            self.button(row, t("Kopyala", "Copy"), lambda v=value: self.copy(v), side="right", active=True)
            if secret:
                def reveal():
                    visible = bool(pw["show"])
                    pw.config(show="" if visible else "•")
                    switch.config(text=t("Gizle", "Hide") if visible else t("Göster", "Show"))
                switch = self.button(row, t("Göster", "Show"), reveal, side="right")
            pw = tk.Entry(row, font=("Segoe UI", -17), width=8, relief="flat", fg=self.fg,
                          bg=self.panel, readonlybackground=self.panel, show="•" if secret else "", exportselection=False)
            pw.insert(0, value)
            pw.config(state="readonly")
            pw.pack(fill="x", expand=True, side="left")
        buttons = self.frame(box, side="bottom")
        self.button(buttons, t("Düzenle", "Edit"), lambda: self.editor(True), True)
        self.button(buttons, t("Sil", "Delete"), lambda: self.go("delete"), side="right")
        self.label(box, t("Not", "Notes"), 13, self.dim, anchor="w")
        notes = tk.Text(box, height=3, width=10, font=("Segoe UI", -15), relief="flat",
                        bg=self.panel, fg=self.fg, wrap="word", exportselection=False)
        notes.insert("1.0", entry.notes)
        notes.config(state="disabled")
        notes.pack(fill="both", expand=True, pady=5)

    def delete(self):
        box = self.center(500)
        self.label(box, self.t("Kayıt silinsin mi?", "Delete this entry?"), 24, bold=True)
        self.label(box, self.session.get_entry(self.selected).service, 17, self.dim, pady=20)

        def remove():
            self.session.delete_entry(self.selected)
            self.selected = None
            self.go("vault")

        self.button(box, self.t("Vazgeç", "Cancel"), lambda: self.go("vault"))
        self.button(box, self.t("Sil", "Delete"), remove, True, "right")

    def editor(self, existing, value=""):
        self.existing = existing
        self.prefill = value
        self.go("edit")

    def edit(self):
        box = self.center(570)
        t = self.t
        entry = self.session.get_entry(self.selected) if self.existing else None
        self.label(box, t("Kaydı düzenle", "Edit entry") if entry else t("Yeni kayıt", "New entry"),
                   24, bold=True, anchor="w", pady=(0, 12))
        fields = []
        for key, title in (("service", t("Servis", "Service")), ("username", t("Kullanıcı adı", "Username")),
                           ("password", t("Parola", "Password"))):
            self.label(box, title, 13, self.dim, anchor="w")
            fields.append(self.field(box, getattr(entry, key, "") if key != "password" or entry
                                     else self.prefill, key == "password"))
        self.prefill = ""
        service, user, pw = fields
        service.focus_set()
        options = self.frame(box)
        self.button(options, t("Göster / Gizle", "Show / Hide"),
                    lambda: pw.config(show="" if pw["show"] else "•"))

        def renew():
            pw.delete(0, "end")
            pw.insert(0, generate_password())

        self.button(options, t("Parola üret", "Generate"), renew, side="right", active=True)
        self.label(box, t("Not", "Notes"), 13, self.dim, anchor="w")
        notes = tk.Text(box, height=3, width=10, bg=self.field_bg, fg=self.fg, insertbackground=self.fg,
                        relief="flat", font=("Segoe UI", -15), exportselection=False)
        notes.insert("1.0", entry.notes if entry else "")
        notes.pack(fill="x", pady=6)

        def save():
            values = service.get(), user.get(), pw.get(), notes.get("1.0", "end-1c")
            try:
                if entry:
                    self.session.update_entry(entry.entry_id, *values)
                else:
                    self.selected = self.session.add_entry(*values)
            except VaultError:
                self.status.config(text=t("Zorunlu alanları doldur.", "Complete required fields."))
                return
            self.query = ""
            self.go("vault")

        self.button(box, t("Vazgeç", "Cancel"), lambda: self.go("vault"))
        self.button(box, t("Kaydet", "Save"), save, True, "right")

    def generator(self):
        t = self.t
        box = self.center(770)
        self.label(box, t("Parola üretici", "Password generator"), 31, bold=True, anchor="w")
        result = self.frame(box, self.field_bg, pady=(20, 8))
        display = self.label(result, "", 28, self.ink, True, padx=12, pady=24)
        display.configure(font=("Consolas", -26, "bold"))
        strength = self.label(box, "", 14, self.dim, anchor="w")
        length = self.label(box, "", 16, bold=True, anchor="w", pady=(16, 0))

        def refresh(*args):
            self.generated = generate_password(self.length, use_lower=self.groups[0], use_upper=self.groups[1],
                                               use_digits=self.groups[2], use_symbols=self.groups[3])
            display.config(text=self.generated)
            label = password_strength_label(self.generated)
            strength.config(text={"Zayıf": "Weak", "Orta": "Medium", "Güçlü": "Strong",
                                  "Çok güçlü": "Very strong"}.get(label, label) if self.en else label)
            length.config(text=t("Uzunluk", "Length")+f"   {self.length}")

        def slide(value):
            self.length = int(value)
            refresh()

        scale = tk.Scale(box, from_=8, to=44, orient="horizontal", showvalue=False, bg=self.panel,
                         troughcolor=self.field_bg, activebackground=VIOLET, highlightthickness=0,
                         bd=0, sliderrelief="flat", sliderlength=24)
        scale.set(self.length)
        scale.config(command=slide, bg=VIOLET)
        scale.pack(fill="x", pady=12)
        options = self.frame(box, pady=(5, 24))

        def flip(i):
            if sum(self.groups) == 1 and self.groups[i]:
                return
            self.groups[i] = not self.groups[i]
            self.render()

        for i, text in enumerate(("a–z", "A–Z", "0–9", "# ! %")):
            self.button(options, ("✓   " if self.groups[i] else "     ")+text, lambda n=i: flip(n),
                        active=self.groups[i], padx=(0, 8))
        self.button(box, t("Yenile", "Regenerate"), refresh, True)
        self.button(box, t("Kopyala", "Copy"), lambda: self.copy(self.generated))
        self.button(box, t("Yeni kayıtta kullan", "Use in new entry"),
                    lambda: self.editor(False, self.generated), side="right", active=True)
        refresh()


def main(demo_only=False):
    parser = argparse.ArgumentParser()
    parser.add_argument("--demo", action="store_true")
    args = parser.parse_args()
    root = tk.Tk()
    PasswordManagerApp(root, args.demo, demo_only)
    root.mainloop()
