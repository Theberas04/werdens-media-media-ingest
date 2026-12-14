"""Werdens Media Media Ingest desktop dashboard (Tkinter)."""
from __future__ import annotations

import os
import queue
import subprocess
import sys
import threading
from pathlib import Path

try:
    import tkinter as tk
    from tkinter import filedialog, messagebox, ttk
except ImportError:  # Keep the ingest core and contract tests importable without Tk.
    tk = None
    filedialog = messagebox = ttk = None

from werdens_media_ingest import ingest_card, verify_manifest

VIEWS = (
    ("overview", "Overzicht"),
    ("ingest", "Nieuwe ingest"),
    ("verify", "Kopie controleren"),
    ("documents", "Documenten"),
)
APP_VERSION = "0.2.0"
COLORS = {
    "background": "#f4f7fb",
    "surface": "#ffffff",
    "line": "#e3eaf4",
    "text": "#0f172a",
    "muted": "#64748b",
    "accent": "#2ea3f2",
    "accent_dark": "#1e73be",
    "accent_pale": "#eaf6ff",
    "success": "#16794b",
    "success_pale": "#eaf8f0",
    "warning": "#8a5a00",
    "warning_pale": "#fff7e6",
    "danger": "#b42318",
    "danger_pale": "#fff0ee",
}


def asset_path(relative: str) -> Path:
    """Resolve files both from source and from a PyInstaller one-file bundle."""
    base = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))
    return base / relative


class MediaIngestDashboard:
    """Small, local Windows desktop dashboard for the ingest workflows."""

    def __init__(self, root=None, *, test_mode: bool = False):
        if tk is None:
            raise RuntimeError("Tkinter ontbreekt; gebruik de Windows-dashboardbuild.")
        self.root = root or tk.Tk()
        self.test_mode = test_mode
        self.current_view = "overview"
        self.busy = False
        self.jobs: queue.Queue = queue.Queue()
        self.nav_buttons = {}
        self.ingest_vars = {
            key: tk.StringVar(master=self.root)
            for key in ("source", "ssd_a", "ssd_b", "card_id", "production")
        }
        self.confirm_var = tk.BooleanVar(master=self.root, value=False)
        self.manifest_var = tk.StringVar(master=self.root)
        self.status_var = tk.StringVar(master=self.root, value="Gereed voor een nieuwe taak")
        self.ingest_result_text = "Nog geen ingest gestart."
        self.verify_result_text = "Selecteer een manifest om een kopie te controleren."
        self.last_ingest = None
        self._active_progress = None
        self._logo = None

        self._configure_window()
        self._configure_styles()
        self._build_shell()
        self.show_view("overview")
        if not self.test_mode:
            self.root.after(120, self._drain_jobs)

    def _configure_window(self):
        self.root.title("Werdens Media Media Ingest")
        self.root.configure(bg=COLORS["background"])
        self.root.resizable(True, True)
        self.root.protocol("WM_DELETE_WINDOW", self._request_close)
        sw, sh = self.root.winfo_screenwidth(), self.root.winfo_screenheight()
        width = max(860, min(1180, sw - 60))
        height = max(620, min(780, sh - 100))
        x, y = max(0, (sw - width) // 2), max(0, (sh - height) // 2)
        self.root.geometry(f"{width}x{height}+{x}+{y}")
        self.root.minsize(min(860, width), min(620, height))

    def _configure_styles(self):
        style = ttk.Style(self.root)
        if "clam" in style.theme_names():
            style.theme_use("clam")
        style.configure(
            "Ingest.Horizontal.TProgressbar",
            troughcolor=COLORS["accent_pale"],
            background=COLORS["accent"],
            bordercolor=COLORS["accent_pale"],
            lightcolor=COLORS["accent"],
            darkcolor=COLORS["accent"],
        )

    def _build_shell(self):
        self.header = tk.Frame(self.root, bg=COLORS["surface"], height=76,
                               highlightbackground=COLORS["line"], highlightthickness=1)
        self.header.pack(side="top", fill="x")
        self.header.pack_propagate(False)
        brand = tk.Frame(self.header, bg=COLORS["surface"])
        brand.pack(side="left", padx=24, pady=10)
        logo_path = asset_path("werdens-media-logo.png")
        if logo_path.is_file():
            try:
                image = tk.PhotoImage(file=str(logo_path))
                divisor = max(1, (image.width() + 47) // 48, (image.height() + 39) // 40)
                self._logo = image.subsample(divisor, divisor)
                tk.Label(brand, image=self._logo, bg=COLORS["surface"]).pack(side="left", padx=(0, 12))
            except tk.TclError:
                self._logo = None
        wordmark = tk.Frame(brand, bg=COLORS["surface"])
        wordmark.pack(side="left", anchor="w")
        tk.Label(wordmark, text="WERDENS MEDIA", bg=COLORS["surface"], fg=COLORS["text"],
                 font=("Segoe UI", 11, "bold")).pack(anchor="w")
        tk.Label(wordmark, text="MEDIA INGEST", bg=COLORS["surface"], fg=COLORS["muted"],
                 font=("Segoe UI", 9)).pack(anchor="w", pady=(2, 0))

        right = tk.Frame(self.header, bg=COLORS["surface"])
        right.pack(side="right", padx=24)
        self.status_label = tk.Label(right, textvariable=self.status_var, bg=COLORS["success_pale"],
                                     fg=COLORS["success"], font=("Segoe UI", 9, "bold"),
                                     padx=12, pady=7)
        self.status_label.pack(side="left", padx=(0, 12))
        tk.Label(right, text=f"PILOT · v{APP_VERSION}", bg=COLORS["surface"],
                 fg=COLORS["muted"], font=("Segoe UI", 9, "bold")).pack(side="left")

        body = tk.Frame(self.root, bg=COLORS["background"])
        body.pack(fill="both", expand=True)
        self.sidebar = tk.Frame(body, bg=COLORS["surface"], width=220,
                                highlightbackground=COLORS["line"], highlightthickness=1)
        self.sidebar.pack(side="left", fill="y")
        self.sidebar.pack_propagate(False)
        tk.Label(self.sidebar, text="WERKRUIMTE", bg=COLORS["surface"], fg=COLORS["muted"],
                 font=("Segoe UI", 8, "bold")).pack(anchor="w", padx=20, pady=(23, 12))
        for view_id, label in VIEWS:
            button = tk.Button(self.sidebar, text=label, anchor="w", relief="flat", bd=0,
                               padx=16, pady=12, font=("Segoe UI", 10), cursor="hand2",
                               command=lambda key=view_id: self.show_view(key))
            button.pack(fill="x", padx=10, pady=2)
            self.nav_buttons[view_id] = button
        tk.Label(self.sidebar, text="Bronkaart blijft ongewijzigd.", bg=COLORS["surface"],
                 fg=COLORS["muted"], font=("Segoe UI", 8), wraplength=175,
                 justify="left").pack(side="bottom", anchor="w", padx=20, pady=20)

        content = tk.Frame(body, bg=COLORS["background"])
        content.pack(side="left", fill="both", expand=True)
        self.canvas = tk.Canvas(content, bg=COLORS["background"], highlightthickness=0)
        scrollbar = ttk.Scrollbar(content, orient="vertical", command=self.canvas.yview)
        self.canvas.configure(yscrollcommand=scrollbar.set)
        scrollbar.pack(side="right", fill="y")
        self.canvas.pack(side="left", fill="both", expand=True)
        self.page = tk.Frame(self.canvas, bg=COLORS["background"])
        self.page_window = self.canvas.create_window((0, 0), window=self.page, anchor="nw")
        self.page.bind("<Configure>", lambda _event: self.canvas.configure(scrollregion=self.canvas.bbox("all")))
        self.canvas.bind("<Configure>", lambda event: self.canvas.itemconfigure(self.page_window, width=event.width))
        self.canvas.bind_all("<MouseWheel>", self._mousewheel)

    def _mousewheel(self, event):
        if self.canvas.winfo_exists():
            self.canvas.yview_scroll(int(-event.delta / 120), "units")

    def show_view(self, view_id: str):
        if view_id not in dict(VIEWS):
            raise ValueError(f"Onbekend dashboardscherm: {view_id}")
        self.current_view = view_id
        for key, button in self.nav_buttons.items():
            active = key == view_id
            button.configure(
                bg=COLORS["accent_pale"] if active else COLORS["surface"],
                fg=COLORS["accent_dark"] if active else COLORS["text"],
                activebackground=COLORS["accent_pale"],
                activeforeground=COLORS["accent_dark"],
                font=("Segoe UI", 10, "bold" if active else "normal"),
            )
        for child in self.page.winfo_children():
            child.destroy()
        self.canvas.yview_moveto(0)
        {
            "overview": self._render_overview,
            "ingest": self._render_ingest,
            "verify": self._render_verify,
            "documents": self._render_documents,
        }[view_id]()

    def _heading(self, title: str, subtitle: str):
        frame = tk.Frame(self.page, bg=COLORS["background"])
        frame.pack(fill="x", padx=30, pady=(26, 18))
        tk.Label(frame, text="W E R D E N S   M E D I A   /   M E D I A   I N G E S T",
                 bg=COLORS["background"], fg=COLORS["accent_dark"],
                 font=("Segoe UI", 8, "bold")).pack(anchor="w", pady=(0, 8))
        tk.Label(frame, text=title, bg=COLORS["background"], fg=COLORS["text"],
                 font=("Segoe UI", 23, "bold")).pack(anchor="w")
        tk.Label(frame, text=subtitle, bg=COLORS["background"], fg=COLORS["muted"],
                 font=("Segoe UI", 10), wraplength=620, justify="left").pack(anchor="w", pady=(6, 0))

    def _card(self, parent, *, padx=18, pady=18):
        frame = tk.Frame(parent, bg=COLORS["surface"], padx=padx, pady=pady,
                         highlightbackground=COLORS["line"], highlightthickness=1)
        return frame

    def _primary_button(self, parent, text: str, command):
        return tk.Button(parent, text=text, command=command, bg=COLORS["accent_dark"],
                         fg=COLORS["surface"], activebackground=COLORS["accent"],
                         activeforeground=COLORS["surface"], relief="flat", bd=0,
                         padx=16, pady=9, font=("Segoe UI", 9, "bold"), cursor="hand2")

    def _secondary_button(self, parent, text: str, command):
        return tk.Button(parent, text=text, command=command, bg=COLORS["surface"],
                         fg=COLORS["accent_dark"], activebackground=COLORS["accent_pale"],
                         activeforeground=COLORS["accent_dark"], relief="solid", bd=1,
                         padx=13, pady=8, font=("Segoe UI", 9, "bold"), cursor="hand2",
                         highlightbackground=COLORS["line"])

    def _feature_card(self, parent, row: int, column: int, number: str, title: str,
                      description: str, action: str, view_id: str):
        card = self._card(parent, padx=20, pady=18)
        card.grid(row=row, column=column, sticky="nsew", padx=8, pady=8)
        tk.Label(card, text=number, bg=COLORS["accent_pale"], fg=COLORS["accent_dark"],
                 font=("Segoe UI", 9, "bold"), padx=9, pady=5).pack(anchor="w")
        tk.Label(card, text=title, bg=COLORS["surface"], fg=COLORS["text"],
                 font=("Segoe UI", 14, "bold")).pack(anchor="w", pady=(12, 4))
        tk.Label(card, text=description, bg=COLORS["surface"], fg=COLORS["muted"],
                 font=("Segoe UI", 9), wraplength=258, justify="left").pack(anchor="w", fill="x", pady=(0, 15))
        self._secondary_button(card, action, lambda: self.show_view(view_id)).pack(anchor="w")

    def _render_overview(self):
        self._heading("Media veilig innemen", "Kies een workflow. Controleer altijd de bronkaart en beide fysieke SSD's voordat je start.")
        summary = self._card(self.page, padx=20, pady=18)
        summary.pack(fill="x", padx=38, pady=(0, 12))
        tk.Label(summary, text="VEILIGE INGEST-WORKFLOW", bg=COLORS["surface"],
                 fg=COLORS["accent_dark"], font=("Segoe UI", 8, "bold")).pack(anchor="w")
        tk.Label(summary, text="Eén bronkaart  →  twee onafhankelijke kopieën  →  SHA-256-controle",
                 bg=COLORS["surface"], fg=COLORS["text"], font=("Segoe UI", 12, "bold"),
                 wraplength=760, justify="left").pack(anchor="w", pady=(8, 4))
        tk.Label(summary, text="De app formatteert geen schijven, wist geen bronbestanden en overschrijft geen bestaande productie-map.",
                 bg=COLORS["surface"], fg=COLORS["muted"], font=("Segoe UI", 9),
                 wraplength=760, justify="left").pack(anchor="w")

        grid = tk.Frame(self.page, bg=COLORS["background"])
        grid.pack(fill="x", padx=30, pady=(4, 18))
        grid.grid_columnconfigure(0, weight=1, uniform="features")
        grid.grid_columnconfigure(1, weight=1, uniform="features")
        self._feature_card(grid, 0, 0, "01", "Nieuwe ingest",
                           "Kies de kaartmap en twee bestaande bestemmingsmappen. De tool kopieert en verifieert beide.",
                           "Nieuwe ingest starten", "ingest")
        self._feature_card(grid, 0, 1, "02", "Kopie controleren",
                           "Lees een bestaand manifest terug en controleer bestanden, groottes en SHA-256-hashes.",
                           "Manifest controleren", "verify")
        self._feature_card(grid, 1, 0, "03", "Documenten",
                           "Open de gebruikershandleiding of het hardware- en bouwplan vanuit de app.",
                           "Documenten openen", "documents")
        info = self._card(grid, padx=20, pady=18)
        info.grid(row=1, column=1, sticky="nsew", padx=8, pady=8)
        tk.Label(info, text="BELANGRIJK", bg=COLORS["warning_pale"], fg=COLORS["warning"],
                 font=("Segoe UI", 9, "bold"), padx=9, pady=5).pack(anchor="w")
        tk.Label(info, text="Pilotversie", bg=COLORS["surface"], fg=COLORS["text"],
                 font=("Segoe UI", 14, "bold")).pack(anchor="w", pady=(12, 4))
        tk.Label(info, text="Nog niet gevalideerd met fysieke camera's, kaarten of kaartlezers. Test eerst met niet-kritische bestanden.",
                 bg=COLORS["surface"], fg=COLORS["muted"], font=("Segoe UI", 9),
                 wraplength=258, justify="left").pack(anchor="w")

    def _section(self, title: str, subtitle: str):
        self._heading(title, subtitle)

    def _folder_row(self, parent, label: str, var, key: str):
        row = tk.Frame(parent, bg=COLORS["surface"])
        row.pack(fill="x", pady=7)
        tk.Label(row, text=label, width=19, anchor="w", bg=COLORS["surface"],
                 fg=COLORS["text"], font=("Segoe UI", 9, "bold")).pack(side="left")
        entry = tk.Entry(row, textvariable=var, state="readonly", readonlybackground=COLORS["surface"],
                         fg=COLORS["text"], relief="solid", bd=1, highlightthickness=0,
                         font=("Segoe UI", 9))
        entry.pack(side="left", fill="x", expand=True, ipady=7, padx=(0, 8))
        self._secondary_button(row, "Bladeren…", lambda: self._choose_folder(key)).pack(side="right")

    def _text_row(self, parent, label: str, var):
        row = tk.Frame(parent, bg=COLORS["surface"])
        row.pack(fill="x", pady=7)
        tk.Label(row, text=label, width=19, anchor="w", bg=COLORS["surface"],
                 fg=COLORS["text"], font=("Segoe UI", 9, "bold")).pack(side="left")
        entry = tk.Entry(row, textvariable=var, bg=COLORS["surface"], fg=COLORS["text"],
                         insertbackground=COLORS["text"], relief="solid", bd=1,
                         font=("Segoe UI", 9))
        entry.pack(side="left", fill="x", expand=True, ipady=7)

    def _choose_folder(self, key: str):
        path = filedialog.askdirectory(title="Selecteer map", mustexist=True)
        if path:
            self.ingest_vars[key].set(path)

    def _render_ingest(self):
        self._section("Nieuwe ingest", "Geef de bronkaart en twee afzonderlijke SSD-bestemmingen op. Er wordt niets automatisch geselecteerd.")
        card = self._card(self.page, padx=22, pady=20)
        card.pack(fill="x", padx=38, pady=(0, 14))
        self._folder_row(card, "Bronkaartmap", self.ingest_vars["source"], "source")
        self._folder_row(card, "Bestemming SSD A", self.ingest_vars["ssd_a"], "ssd_a")
        self._folder_row(card, "Bestemming SSD B", self.ingest_vars["ssd_b"], "ssd_b")
        divider = tk.Frame(card, bg=COLORS["line"], height=1)
        divider.pack(fill="x", pady=(14, 12))
        self._text_row(card, "Kaart-ID", self.ingest_vars["card_id"])
        self._text_row(card, "Productie / draaidag", self.ingest_vars["production"])

        note = tk.Label(self.page,
                        text="VEILIGHEID  ·  De bronkaart blijft onaangeroerd. Gebruik twee fysiek onafhankelijke SSD's.",
                        bg=COLORS["warning_pale"], fg=COLORS["warning"],
                        font=("Segoe UI", 9, "bold"), padx=14, pady=12, anchor="w")
        note.pack(fill="x", padx=38, pady=(0, 10))
        check = tk.Checkbutton(self.page,
                               text="Ik heb bronkaart en twee afzonderlijke SSD's gecontroleerd.",
                               variable=self.confirm_var, bg=COLORS["background"],
                               activebackground=COLORS["background"], fg=COLORS["text"],
                               font=("Segoe UI", 9), selectcolor=COLORS["surface"],
                               anchor="w")
        check.pack(fill="x", padx=38, pady=(0, 12))
        actions = tk.Frame(self.page, bg=COLORS["background"])
        actions.pack(fill="x", padx=38, pady=(0, 12))
        self.ingest_button = self._primary_button(actions, "Start veilige ingest", self._start_ingest)
        self.ingest_button.pack(side="left")
        self.ingest_progress = ttk.Progressbar(actions, mode="indeterminate", length=160,
                                               style="Ingest.Horizontal.TProgressbar")
        self.ingest_progress.pack(side="left", padx=(14, 8))
        self.ingest_progress.pack_forget()
        self.ingest_status_label = tk.Label(actions, text="", bg=COLORS["background"],
                                             fg=COLORS["muted"], font=("Segoe UI", 9))
        self.ingest_status_label.pack(side="left")
        self.ingest_result = self._result_box(self.page, self.ingest_result_text)
        self.ingest_result.pack(fill="x", padx=38, pady=(0, 24))
        self._apply_busy_state()

    def _render_verify(self):
        self._section("Kopie controleren", "Selecteer het WERDENS_MEDIA_SHA256.json-bestand in één bestemmingsmap. De controle leest bestanden alleen.")
        card = self._card(self.page, padx=22, pady=20)
        card.pack(fill="x", padx=38, pady=(0, 14))
        tk.Label(card, text="Manifestbestand", bg=COLORS["surface"], fg=COLORS["text"],
                 font=("Segoe UI", 9, "bold")).pack(anchor="w", pady=(0, 8))
        row = tk.Frame(card, bg=COLORS["surface"])
        row.pack(fill="x")
        entry = tk.Entry(row, textvariable=self.manifest_var, state="readonly",
                         readonlybackground=COLORS["surface"], fg=COLORS["text"],
                         relief="solid", bd=1, font=("Segoe UI", 9))
        entry.pack(side="left", fill="x", expand=True, ipady=7, padx=(0, 8))
        self._secondary_button(row, "Manifest kiezen…", self._choose_manifest).pack(side="right")
        actions = tk.Frame(card, bg=COLORS["surface"])
        actions.pack(fill="x", pady=(14, 0))
        self.verify_button = self._primary_button(actions, "Controleer kopie", self._start_verify)
        self.verify_button.pack(side="left")
        self.verify_progress = ttk.Progressbar(actions, mode="indeterminate", length=160,
                                               style="Ingest.Horizontal.TProgressbar")
        self.verify_progress.pack(side="left", padx=(14, 8))
        self.verify_progress.pack_forget()
        self.verify_status_label = tk.Label(actions, text="", bg=COLORS["surface"],
                                            fg=COLORS["muted"], font=("Segoe UI", 9))
        self.verify_status_label.pack(side="left")
        self.verify_result = self._result_box(self.page, self.verify_result_text)
        self.verify_result.pack(fill="x", padx=38, pady=(0, 24))
        self._apply_busy_state()

    def _render_documents(self):
        self._section("Documenten", "Handleiding en onderdelenplan voor de huidige Werdens Media-pilot.")
        for filename, title, description, relative in (
            ("PDF 01", "Gebruikershandleiding", "Aansluiten, starten en veilig afronden van een ingest.", "docs/handleiding.pdf"),
            ("PDF 02", "Onderdelenlijst en bouwplan", "Hardwarekeuzes, aansluitingen en bouwplan voor de pilotopstelling.", "docs/bouwplan.pdf"),
        ):
            card = self._card(self.page, padx=22, pady=20)
            card.pack(fill="x", padx=38, pady=(0, 12))
            tk.Label(card, text=filename, bg=COLORS["accent_pale"], fg=COLORS["accent_dark"],
                     font=("Segoe UI", 8, "bold"), padx=9, pady=5).pack(anchor="w")
            tk.Label(card, text=title, bg=COLORS["surface"], fg=COLORS["text"],
                     font=("Segoe UI", 14, "bold")).pack(anchor="w", pady=(12, 4))
            tk.Label(card, text=description, bg=COLORS["surface"], fg=COLORS["muted"],
                     font=("Segoe UI", 9), wraplength=560, justify="left").pack(anchor="w", pady=(0, 14))
            self._secondary_button(card, "Open PDF", lambda p=relative: self._open_document(p)).pack(anchor="w")
        tk.Label(self.page, text="De hardwarekeuze moet nog aan de eigen cameramedia en kaartlezers worden getoetst.",
                 bg=COLORS["background"], fg=COLORS["muted"], font=("Segoe UI", 9),
                 wraplength=700, justify="left").pack(anchor="w", padx=38, pady=(0, 24))

    def _result_box(self, parent, text: str):
        holder = tk.Frame(parent, bg=COLORS["background"])
        widget = tk.Text(holder, height=8, wrap="word", bg=COLORS["surface"], fg=COLORS["text"],
                         relief="solid", bd=1, highlightbackground=COLORS["line"],
                         padx=14, pady=12, font=("Segoe UI", 9), state="normal")
        scrollbar = ttk.Scrollbar(holder, orient="vertical", command=widget.yview)
        widget.configure(yscrollcommand=scrollbar.set)
        widget.insert("1.0", text)
        widget.configure(state="disabled")
        widget.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        holder.text_widget = widget
        return holder

    def _set_box_text(self, widget, text: str):
        try:
            text_widget = getattr(widget, "text_widget", widget)
            if text_widget.winfo_exists():
                text_widget.configure(state="normal")
                text_widget.delete("1.0", "end")
                text_widget.insert("1.0", text)
                text_widget.configure(state="disabled")
        except tk.TclError:
            pass

    def _choose_manifest(self):
        path = filedialog.askopenfilename(
            title="Selecteer WERDENS_MEDIA_SHA256.json",
            filetypes=(("Werdens Media-manifest", "WERDENS_MEDIA_SHA256.json"), ("JSON", "*.json")),
        )
        if path:
            self.manifest_var.set(path)

    def _start_ingest(self):
        values = {key: value.get().strip() for key, value in self.ingest_vars.items()}
        if not all(values.values()):
            self._show_warning("Vul alle paden, kaart-ID en productie in.")
            return
        if not self.confirm_var.get():
            self._show_warning("Bevestig eerst dat bronkaart en twee aparte SSD's gecontroleerd zijn.")
            return
        if Path(values["ssd_a"]).resolve() == Path(values["ssd_b"]).resolve():
            self._show_warning("Kies twee verschillende bestemmingsmappen op onafhankelijke SSD's.")
            return
        self._launch_job(
            lambda: ingest_card(values["source"], [values["ssd_a"], values["ssd_b"]],
                                values["card_id"], values["production"]),
            job_type="ingest",
        )

    def _start_verify(self):
        manifest = self.manifest_var.get().strip()
        if not manifest:
            self._show_warning("Selecteer eerst het WERDENS_MEDIA_SHA256.json-bestand.")
            return
        self._launch_job(lambda: verify_manifest(manifest), job_type="verify")

    def _show_warning(self, text: str):
        self.status_var.set(text)
        self.status_label.configure(bg=COLORS["warning_pale"], fg=COLORS["warning"])
        if not self.test_mode:
            messagebox.showwarning("Controle nodig", text, parent=self.root)

    def _launch_job(self, operation, *, job_type: str):
        if self.busy:
            self._show_warning("Er loopt al een taak. Wacht tot die klaar is.")
            return
        self.busy = True
        self.job_type = job_type
        self.status_var.set("Bezig met kopiëren en controleren…" if job_type == "ingest" else "Manifest en bestanden controleren…")
        self.status_label.configure(bg=COLORS["accent_pale"], fg=COLORS["accent_dark"])
        self._apply_busy_state()

        def work():
            try:
                self.jobs.put(("ok", operation()))
            except Exception as exc:  # surfaced in the dashboard, never lost in a worker thread
                self.jobs.put(("error", f"{type(exc).__name__}: {exc}"))

        threading.Thread(target=work, daemon=True).start()

    def _apply_busy_state(self):
        if self.current_view == "ingest" and hasattr(self, "ingest_button"):
            self.ingest_button.configure(state="disabled" if self.busy else "normal")
            if self.busy and self.job_type == "ingest":
                self.ingest_progress.pack(side="left", padx=(14, 8))
                self.ingest_progress.start(12)
                self.ingest_status_label.configure(text="Kopiëren en SHA-256-verifiëren…")
            else:
                self.ingest_progress.stop()
                self.ingest_progress.pack_forget()
                self.ingest_status_label.configure(text="")
        if self.current_view == "verify" and hasattr(self, "verify_button"):
            self.verify_button.configure(state="disabled" if self.busy else "normal")
            if self.busy and self.job_type == "verify":
                self.verify_progress.pack(side="left", padx=(14, 8))
                self.verify_progress.start(12)
                self.verify_status_label.configure(text="Hashes vergelijken…")
            else:
                self.verify_progress.stop()
                self.verify_progress.pack_forget()
                self.verify_status_label.configure(text="")

    def _drain_jobs(self):
        self.pump_jobs()
        if not self.test_mode:
            self.root.after(120, self._drain_jobs)

    def pump_jobs(self) -> int:
        """Apply every finished job to the UI; returns how many were handled."""
        handled = 0
        while True:
            try:
                kind, payload = self.jobs.get_nowait()
            except queue.Empty:
                return handled
            self.busy = False
            handled += 1
            self._apply_result(kind, payload)

    def _apply_result(self, kind: str, payload):
        if kind == "error":
            self.status_var.set("Taak niet voltooid")
            self.status_label.configure(bg=COLORS["danger_pale"], fg=COLORS["danger"])
            message = f"FOUT\n{payload}\n\nEr is geen succesvolle verificatie gemeld. Controleer de doelmappen voordat je verdergaat."
            if self.job_type == "ingest":
                self.ingest_result_text = message
            else:
                self.verify_result_text = message
        elif self.job_type == "ingest":
            manifest = payload["manifest"]
            paths = "\n".join(f"• {path}/WERDENS_MEDIA_SHA256.json" for path in payload["destinations"])
            self.ingest_result_text = (
                f"INGEST GECONTROLEERD · {payload['status'].upper()}\n"
                f"Kaart: {payload['card_id']}  |  Productie: {payload['shoot']}\n"
                f"Bestanden: {payload['file_count']}  |  Bestemmingen: {manifest['verified_destinations']}\n"
                f"Manifesten:\n{paths}\n\nDe bronkaart is niet gewijzigd. Bewaar haar tot een extra kopie is gecontroleerd."
            )
            self.status_var.set(f"Ingest gecontroleerd · {payload['file_count']} bestanden")
            self.status_label.configure(bg=COLORS["success_pale"], fg=COLORS["success"])
            self.last_ingest = payload
        elif payload["status"] == "verified":
            self.verify_result_text = (
                f"CONTROLE GESLAAGD · {payload['checked_files']} bestanden\n"
                "Alle manifestbestanden komen overeen met de geregistreerde grootte en SHA-256-hash.\n"
                "Er zijn geen extra bestanden aangetroffen."
            )
            self.status_var.set("Kopie en manifest komen overeen")
            self.status_label.configure(bg=COLORS["success_pale"], fg=COLORS["success"])
        else:
            details = []
            for label, key in (("Ontbreekt", "missing_files"), ("Gewijzigd", "modified_files"), ("Niet in manifest", "extra_files")):
                details.extend(f"{label}: {name}" for name in payload[key])
            self.verify_result_text = (
                f"CONTROLE NIET GESLAAGD · {len(payload['mismatches'])} "
                f"{'afwijking' if len(payload['mismatches']) == 1 else 'afwijkingen'}"
                f" · {len(payload['extra_files'])} "
                f"{'extra bestand' if len(payload['extra_files']) == 1 else 'extra bestanden'}\n"
                + "\n".join(details)
            )
            self.status_var.set("Afwijkingen gevonden — controleer de kopie")
            self.status_label.configure(bg=COLORS["warning_pale"], fg=COLORS["warning"])
        self._apply_busy_state()
        if self.current_view == "ingest" and hasattr(self, "ingest_result"):
            self._set_box_text(self.ingest_result, self.ingest_result_text)
        if self.current_view == "verify" and hasattr(self, "verify_result"):
            self._set_box_text(self.verify_result, self.verify_result_text)

    def run_job_sync(self, operation, *, job_type: str):
        """Run one job in the calling thread and show the outcome (screenshot mode)."""
        self.job_type = job_type
        try:
            kind, payload = "ok", operation()
        except Exception as exc:
            kind, payload = "error", f"{type(exc).__name__}: {exc}"
        self.busy = False
        self._apply_result(kind, payload)
        self.root.update_idletasks()
        return kind, payload

    def _open_document(self, relative: str):
        path = asset_path(relative)
        if not path.is_file():
            self._show_warning(f"Document niet gevonden: {path.name}")
            return
        try:
            if os.name == "nt":
                os.startfile(str(path))
            elif sys.platform == "darwin":
                subprocess.Popen(["open", str(path)])
            else:
                subprocess.Popen(["xdg-open", str(path)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            self.status_var.set(f"Geopend: {path.name}")
            self.status_label.configure(bg=COLORS["success_pale"], fg=COLORS["success"])
        except OSError as exc:
            self._show_warning(f"Kon het PDF-document niet openen: {exc}")

    def _request_close(self):
        if self.busy:
            self._show_warning("Wacht tot de kopie of controle klaar is voordat je de app afsluit.")
            return
        self.root.destroy()

    def run(self):
        self.root.mainloop()
