"""Werdens Media Media Ingest desktop dashboard (Tkinter)."""
from __future__ import annotations

import os
import queue
import re
import subprocess
import sys
import tempfile
import threading
from datetime import datetime, timezone
from pathlib import Path

try:
    import tkinter as tk
    from tkinter import filedialog, messagebox, ttk
except ImportError:  # Keep the ingest core and contract tests importable without Tk.
    tk = None
    filedialog = messagebox = ttk = None

from applicatie.accounts import KOFFER_DOEL, allowed_views, app_data_dir, can, role_label
from applicatie.app_settings import KOFFER_DOEL_REGEL, SettingsStore
from klant.delivery_report import bewijs_bij_ingest
from applicatie.history import bewaar_ingest, week_samenvatting
from applicatie.koffermeldpunt import MELDPUNT_POORT, Meldpunt, lees_meldpunt, meld_status
from applicatie.locatie import beschrijf as beschrijf_locatie
from applicatie.locatie import kaart_url as locatie_kaart_url
from applicatie.locatie import locatie_regel, maak_locatie
from applicatie.kofferstatus import (
    Hartslag, bouw_status, duur_tekst, haal_status_op, koffers_uit_instelling, lees_status,
    schijven_van, statushaam, statusregel,
)
from applicatie.notifications import Melder, machine_naam
from applicatie.statusserver import STANDAARD_POORT, StatusServer
from doorgifte.onedrive import STATUS_MISLUKT, STATUS_VOLTOOID, STATUS_WACHTEND, UploadError, UploadQueue
from werdens_media_ingest import ingest_card, ruimte_prognose_opdracht, verify_manifest

VIEWS = (
    ("overview", "Overzicht"),
    ("ingest", "Nieuwe ingest"),
    ("verify", "Kopie controleren"),
    ("onedrive", "OneDrive"),
    ("koffer", "Koffers"),
    ("documents", "Documenten"),
    ("settings", "Instellingen"),
    ("users", "Gebruikers"),
    ("audit", "Logboek"),
)
APP_VERSION = "0.9.40"

#: De documenten die het scherm Documenten toont: (nummer, titel, omschrijving, pad in de bundel).
#: Die is leeg: de PDF-documenten zijn op verzoek van de eigenaar uit de software en van de
#: schijven gehaald. Het scherm Documenten blijft bestaan maar toont eerlijk dat er geen document
#: is, in plaats van naar bestanden te verwijzen die er niet meer zijn.
DOCUMENTEN = ()
#: De kaarten op het overzicht: (werkruimte, titel, uitleg, knoptekst). Een kaart verschijnt alleen
#: als de rol die werkruimte mag; dat filtert het scherm zelf.
OVERZICHTSKAARTEN = (
    ("ingest", "Nieuwe ingest",
     "Kies de kaartmap en twee bestaande bestemmingsmappen. De tool kopieert en verifieert beide.",
     "Nieuwe ingest starten"),
    ("verify", "Kopie controleren",
     "Lees een bestaand manifest terug en controleer bestanden, groottes en SHA-256-hashes.",
     "Manifest controleren"),
    ("onedrive", "OneDrive",
     "Zie de uploadwachtrij, de status van de verbinding en zet gecontroleerde kopieën klaar voor de cloud.",
     "Uploadwachtrij openen"),
    ("koffer", "Koffers",
     "De flightcase: wat deze machine doet, wat de koffers op locatie melden en hoe vers dat is.",
     "Koffers openen"),
    ("documents", "Documenten",
     "De documenten van deze pilot, vanuit de app. Ze zijn op verzoek van de eigenaar uit de "
     "software gehaald; dit scherm meldt dat zelf.",
     "Documenten openen"),
)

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
    base = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parents[1]))
    return base / relative


def _grootte(aantal: int | None) -> str:
    if aantal is None:
        return "onbekend"
    waarde = float(aantal)
    for eenheid in ("B", "kB", "MB", "GB", "TB"):
        if waarde < 1024 or eenheid == "TB":
            return f"{waarde:.1f} {eenheid}" if eenheid != "B" else f"{int(waarde)} B"
        waarde /= 1024
    return f"{waarde:.1f} TB"


class MediaIngestDashboard:
    """Small, local Windows desktop dashboard for the ingest workflows."""

    def __init__(self, root=None, *, session: dict, store=None, settings=None, upload_queue=None,
                 test_mode: bool = False, on_logout=None):
        if tk is None:
            raise RuntimeError("Tkinter ontbreekt; gebruik de Windows-dashboardbuild.")
        if not session or "role" not in session:
            raise ValueError("Er is een aangemelde gebruiker nodig voor het dashboard.")
        self.root = root or tk.Tk()
        self.session = dict(session)
        self.store = store
        self.settings = settings or SettingsStore.load()
        self.queue = upload_queue
        self.on_logout = on_logout
        self.views = tuple((ruimte["soort"], ruimte["naam"])
                           for ruimte in self._beschikbare_werkruimtes())
        self.actieve_werkruimte: dict | None = None
        self.test_mode = test_mode
        self.current_view = "overview"
        self.busy = False
        self._lopend = 0
        self.jobs: queue.Queue = queue.Queue()
        self.nav_buttons = {}
        self.ingest_vars = {
            key: tk.StringVar(master=self.root)
            for key in ("source", "ssd_a", "ssd_b", "card_id", "production")
        }
        self.confirm_var = tk.BooleanVar(master=self.root,
                                         value=not bool(self.settings.get("require_ingest_confirmation")))
        self.upload_after_var = tk.BooleanVar(master=self.root,
                                              value=bool(self.settings.get("auto_upload")))
        self.skip_system_var = tk.BooleanVar(master=self.root,
                                            value=bool(self.settings.get("skip_system_files")))
        self.pause_event = threading.Event()
        self.cancel_event = threading.Event()
        self.ruimte_var = tk.StringVar(master=self.root, value="")
        self.manifest_var = tk.StringVar(master=self.root)
        self.status_var = tk.StringVar(master=self.root, value="Gereed voor een nieuwe taak")
        self.ingest_result_text = "Nog geen ingest gestart."
        self.verify_result_text = "Selecteer een manifest om een kopie te controleren."
        self.upload_result_text = "Nog geen upload uitgevoerd."
        self.last_ingest = None
        self.last_report = None
        self.planning = None
        self._active_progress = None
        self._voortgang: dict = {}
        self._inactiviteitswacht = None
        self._logo = None

        self._configure_window()
        self._configure_styles()
        self._build_shell()
        self.show_view("overview")
        if not self.test_mode:
            self.root.after(120, self._drain_jobs)

    def _beschikbare_werkruimtes(self) -> list[dict]:
        """De werkruimtes van de aangemelde rol, in de volgorde van de opslag.

        Zonder opslaglaag (proefmodus) valt het dashboard terug op de schermen die
        de rol volgens zijn bevoegdheden mag; zo blijft het gedrag hetzelfde.
        """
        rol = self.session["role"]
        if self.store is None:
            return [{"id": f"std-{view}", "naam": label, "soort": view, "bron": "",
                     "bestemming": "", "rollen": [rol]}
                    for view, label in VIEWS if view in allowed_views(rol)]
        return self.store.werkruimtes_voor(rol)

    def _open_werkruimte(self, ruimte: dict) -> None:
        """Een werkruimte openen; een eigen innameruimte vult bron en bestemming in."""
        self.actieve_werkruimte = dict(ruimte)
        self.show_view(ruimte["soort"])
        if ruimte["soort"] != "ingest":
            return
        if not ruimte.get("bron") and not ruimte.get("bestemming"):
            return
        if ruimte.get("bron"):
            self.ingest_vars["source"].set(ruimte["bron"])
        if ruimte.get("bestemming"):
            self.ingest_vars["ssd_a"].set(ruimte["bestemming"])
        melding = getattr(self, "ingest_melding", None)
        if melding is not None:
            try:
                melding.configure(
                    text=f"Werkruimte {ruimte['naam']}: bron en eerste bestemming ingevuld. "
                         "Kies de tweede bestemming op een andere schijf.",
                    fg=COLORS["accent_dark"])
            except tk.TclError:
                pass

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
        tk.Label(right, text=f"PILOT · v{APP_VERSION}", bg=COLORS["surface"],
                 fg=COLORS["muted"], font=("Segoe UI", 9, "bold")).pack(side="right", padx=(12, 0))
        chip = tk.Frame(right, bg=COLORS["accent_pale"])
        chip.pack(side="right")
        tk.Label(chip, text=self.session.get("display_name", "Onbekend"), bg=COLORS["accent_pale"],
                 fg=COLORS["accent_dark"], font=("Segoe UI", 9, "bold")).pack(side="left", padx=(10, 4), pady=6)
        tk.Label(chip, text=role_label(self.session["role"]), bg=COLORS["accent_pale"],
                 fg=COLORS["muted"], font=("Segoe UI", 8)).pack(side="left", padx=(0, 10), pady=6)
        if self.on_logout is not None:
            tk.Button(right, text="Afmelden", command=self._request_logout, relief="flat", bd=0,
                      bg=COLORS["surface"], fg=COLORS["accent_dark"], activebackground=COLORS["accent_pale"],
                      activeforeground=COLORS["accent_dark"], font=("Segoe UI", 9, "bold"),
                      cursor="hand2").pack(side="right", padx=(12, 0))
        self.status_label = tk.Label(right, textvariable=self.status_var, bg=COLORS["success_pale"],
                                     fg=COLORS["success"], font=("Segoe UI", 9, "bold"),
                                     padx=12, pady=7)
        self.status_label.pack(side="right", padx=(0, 12))

        body = tk.Frame(self.root, bg=COLORS["background"])
        body.pack(fill="both", expand=True)
        self.sidebar = tk.Frame(body, bg=COLORS["surface"], width=220,
                                highlightbackground=COLORS["line"], highlightthickness=1)
        self.sidebar.pack(side="left", fill="y")
        self.sidebar.pack_propagate(False)
        tk.Label(self.sidebar, text="WERKRUIMTE", bg=COLORS["surface"], fg=COLORS["muted"],
                 font=("Segoe UI", 8, "bold")).pack(anchor="w", padx=20, pady=(23, 12))
        for ruimte in self._beschikbare_werkruimtes():
            button = tk.Button(self.sidebar, text=ruimte["naam"], anchor="w", relief="flat", bd=0,
                               padx=16, pady=12, font=("Segoe UI", 10), cursor="hand2",
                               command=lambda r=ruimte: self._open_werkruimte(r))
            button.pack(fill="x", padx=10, pady=2)
            self.nav_buttons[ruimte["id"]] = (ruimte["soort"], button)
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
        if view_id not in dict(self.views):
            raise PermissionError("Je rol heeft geen toegang tot dit scherm.")
        self.current_view = view_id
        for _sleutel, (soort, button) in self.nav_buttons.items():
            active = soort == view_id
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
            "onedrive": self._render_onedrive,
            "koffer": self._render_koffer,
            "documents": self._render_documents,
            "settings": self._render_settings,
            "users": self._render_users,
            "audit": self._render_audit,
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

    def _koffer_samenvatting_tekst(self, eigen: str, regels: list[dict]) -> str:
        """Eén regel over de flightcase voor het overzicht, met de eerlijke gevallen erin.

        Wat de andere koffers melden komt van het meldpunt: dat is de enige weg waarlangs een koffer
        op een vreemd netwerk hier te zien is. Zijn er geen berichten, dan zegt de regel dat. Is er
        wel een bericht maar is het oud, dan zegt de regel dat ook: een koffer die stilvalt moet je
        van een koffer die niets doet kunnen onderscheiden.
        """
        vers = [r for r in regels if not r.get("verouderd")]
        if not regels:
            melding = ("Nog geen koffer heeft zich bij het meldpunt gemeld; elke koffer stuurt zijn "
                       "stand naar het meldpunt in de studio, dus staan hier geen standen dan is er "
                       "nog niets binnen of het meldpunt staat uit.")
        elif vers:
            oudste = max(float(r.get("leeftijd_seconden") or 0.0) for r in vers)
            melding = (f"{len(regels)} koffer(s) gemeld via het meldpunt, waarvan {len(vers)} met "
                       f"een vers bericht; het oudste verse bericht is {duur_tekst(oudste)} oud.")
            # Waar ze staan hoort erbij: een stand zegt wat een koffer doet, niet waar hij is.
            plaatsen = [f"{r.get('naam')} ({beschrijf_locatie((r.get('status') or {}).get('locatie'))})"
                        for r in vers[:3] if (r.get("status") or {}).get("locatie")]
            if plaatsen:
                melding += " Waar ze staan: " + "; ".join(plaatsen) + "."
        else:
            nieuwste = min(float(r.get("leeftijd_seconden") or 0.0) for r in regels)
            melding = (f"{len(regels)} koffer(s) gemeld via het meldpunt, maar geen enkel bericht is "
                       f"vers: het nieuwste is {duur_tekst(nieuwste)} oud.")
        return f"{eigen} {melding}"

    def _koffer_samenvatting(self):
        """De flightcase op het overzicht: deze machine plus de standen uit het meldpunt.

        De hartslag wordt hier bewust niet gestart. Wie het overzicht opent hoort geen dingen te
        laten gebeuren; het scherm leest wat er ligt en zegt het eerlijk als er nog geen stand is,
        met de verwijzing naar het scherm Koffers waar de hartslag wel begint.
        """
        kaart = self._card(self.page, padx=20, pady=16)
        kaart.pack(fill="x", padx=38, pady=(0, 12))
        tk.Label(kaart, text="DE FLIGHTCASE", bg=COLORS["surface"], fg=COLORS["accent_dark"],
                 font=("Segoe UI", 8, "bold")).pack(anchor="w")
        gelezen = lees_status(self._koffer_pad())
        if gelezen.get("gevonden"):
            eigen = statusregel(gelezen)
        else:
            eigen = ("Deze machine heeft nog geen stand weggeschreven; open het scherm Koffers om de "
                     "hartslag te starten.")
        tk.Label(kaart, text=self._koffer_samenvatting_tekst(eigen, lees_meldpunt(self._meldpunt_pad())),
                 bg=COLORS["surface"], fg=COLORS["text"], font=("Segoe UI", 10),
                 wraplength=760, justify="left").pack(anchor="w", pady=(6, 8))
        if "koffer" in dict(self.views):
            self._secondary_button(kaart, "Koffers openen",
                                   lambda: self.show_view("koffer")).pack(anchor="w")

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
        week = self._card(self.page, padx=20, pady=16)
        week.pack(fill="x", padx=38, pady=(0, 12))
        tk.Label(week, text="DEZE WEEK", bg=COLORS["surface"], fg=COLORS["accent_dark"],
                 font=("Segoe UI", 8, "bold")).pack(anchor="w")
        self.week_tekst = tk.Label(week, text=self._weekoverzicht_tekst(), bg=COLORS["surface"],
                                   fg=COLORS["text"], font=("Segoe UI", 10),
                                   wraplength=760, justify="left")
        self.week_tekst.pack(anchor="w", pady=(6, 8))
        self._secondary_button(week, "Weekoverzicht vernieuwen", self._ververs_weekoverzicht).pack(anchor="w")
        self._koffer_samenvatting()
        grid.grid_columnconfigure(0, weight=1, uniform="features")
        grid.grid_columnconfigure(1, weight=1, uniform="features")
        kaarten = list(OVERZICHTSKAARTEN)
        rij, kolom = 0, 0
        for nummer, (view_id, titel, uitleg, actie) in enumerate(
                (kaart for kaart in kaarten if kaart[0] in dict(self.views)), start=1):
            self._feature_card(grid, rij, kolom, f"{nummer:02d}", titel, uitleg, actie, view_id)
            kolom += 1
            if kolom == 2:
                rij, kolom = rij + 1, 0
        info = self._card(grid, padx=20, pady=18)
        info.grid(row=rij, column=0, columnspan=2, sticky="nsew", padx=8, pady=8)
        tk.Label(info, text="BELANGRIJK", bg=COLORS["warning_pale"], fg=COLORS["warning"],
                 font=("Segoe UI", 9, "bold"), padx=9, pady=5).pack(anchor="w")
        tk.Label(info, text="Pilotversie", bg=COLORS["surface"], fg=COLORS["text"],
                 font=("Segoe UI", 14, "bold")).pack(anchor="w", pady=(12, 4))
        tk.Label(info, text="Nog niet gevalideerd met fysieke camera's, kaarten of kaartlezers. Test eerst met niet-kritische bestanden.",
                 bg=COLORS["surface"], fg=COLORS["muted"], font=("Segoe UI", 9),
                 wraplength=560, justify="left").pack(anchor="w")
        tk.Label(info, text=f"Je bent aangemeld als {self.session.get('display_name', '?')} "
                            f"({role_label(self.session['role'])}). Wat je ziet en mag, hangt af van die rol.",
                 bg=COLORS["surface"], fg=COLORS["muted"], font=("Segoe UI", 9),
                 wraplength=560, justify="left").pack(anchor="w", pady=(6, 0))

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

    def _text_row(self, parent, label: str, var, label_breedte: int = 19, geheim: bool = False,
                  staat: str = "normal"):
        row = tk.Frame(parent, bg=COLORS["surface"])
        row.pack(fill="x", pady=7)
        tk.Label(row, text=label, width=label_breedte, anchor="w", bg=COLORS["surface"],
                 fg=COLORS["text"], font=("Segoe UI", 9, "bold")).pack(side="left")
        entry = tk.Entry(row, textvariable=var, bg=COLORS["surface"], fg=COLORS["text"],
                         insertbackground=COLORS["text"], relief="solid", bd=1,
                         font=("Segoe UI", 9), show="•" if geheim else "", state=staat)
        entry.pack(side="left", fill="x", expand=True, ipady=7)
        return entry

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
        check.pack(fill="x", padx=38, pady=(0, 6))
        if self.queue is not None and can(self.session["role"], "onedrive.upload"):
            tk.Checkbutton(self.page, text="Na deze ingest automatisch naar OneDrive uploaden",
                           variable=self.upload_after_var, bg=COLORS["background"],
                           activebackground=COLORS["background"], fg=COLORS["text"],
                           font=("Segoe UI", 9), selectcolor=COLORS["surface"], anchor="w").pack(
                fill="x", padx=38, pady=(0, 12))
        tk.Checkbutton(self.page, text="Systeembestanden en camera-thumbnails overslaan",
                       variable=self.skip_system_var, bg=COLORS["background"],
                       activebackground=COLORS["background"], fg=COLORS["text"],
                       font=("Segoe UI", 9), selectcolor=COLORS["surface"], anchor="w").pack(
            fill="x", padx=38, pady=(0, 4))
        tk.Label(self.page, text=self._tempo_tekst(), bg=COLORS["background"], fg=COLORS["muted"],
                 font=("Segoe UI", 9), wraplength=620, justify="left").pack(anchor="w", padx=38, pady=(0, 10))
        actions = tk.Frame(self.page, bg=COLORS["background"])
        actions.pack(fill="x", padx=38, pady=(0, 12))
        self.ingest_button = self._primary_button(actions, "Start veilige ingest", self._start_ingest)
        self.ingest_button.pack(side="left")
        self.ruimte_button = self._secondary_button(actions, "Ruimte vooraf bekijken",
                                                    self._start_ruimteprognose)
        self.ruimte_button.pack(side="left", padx=(10, 0))
        self.planning_button = self._secondary_button(actions, "Planning inlezen…", self._kies_planning)
        self.planning_button.pack(side="left", padx=(10, 0))
        self.pauze_button = self._secondary_button(actions, "Pauzeren", self._toggle_pauze)
        self.pauze_button.pack(side="left", padx=(10, 0))
        self.stop_button = self._secondary_button(actions, "Stoppen", self._stop_ingest)
        self.stop_button.pack(side="left", padx=(10, 0))
        self.bewijs_button = self._secondary_button(actions, "Afleverbewijs maken",
                                                    self._maak_afleverbewijs)
        self.bewijs_button.pack(side="left", padx=(10, 0))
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

    # --------------------------------------------------------------------------------------------
    # De flightcase: waar staat hij, wat doet hij, en hoe vers is dat bericht
    # --------------------------------------------------------------------------------------------

    def _koffer_pad(self) -> Path:
        """Waar de status van deze machine staat: de instelling, anders naast de gegevensmap."""
        ingesteld = str(self.settings.get("koffer_status_pad") or "").strip()
        if ingesteld:
            return Path(ingesteld).expanduser()
        return app_data_dir() / "kofferstatus.json"

    def _koffer_doel(self) -> Path | None:
        """Waar de status naartoe gaat zodat hij ook buiten het eigen netwerk te zien is."""
        doel = str(self.settings.get("koffer_publiceer_doel") or "").strip()
        return Path(doel).expanduser() if doel else None

    def _koffer_meld_adres(self) -> str:
        """Het meldpunt in de studio waar deze koffer zijn status naartoe stuurt (leeg = niet)."""
        return str(self.settings.get("koffer_meld_adres") or "").strip()

    def _koffer_meld_sleutel(self) -> str:
        """De gedeelde sleutel van het meldpunt; leeg betekent dat het meldpunt openstaat."""
        return str(self.settings.get("koffer_meld_sleutel") or "")

    def _mag_koffer_doel(self) -> bool:
        """Mag de aangemelde rol het doel (de website) van deze koffer zetten?"""
        rol = (getattr(self, "session", None) or {}).get("role")
        return bool(rol) and can(rol, KOFFER_DOEL)

    def _meld_adres_invoer(self) -> str:
        """Het adres dat nu in het veld staat, anders wat er bewaard is.

        Zo toetst de knop 'Verbinding testen' wat de beheerder heeft ingetypt en niet pas wat er na
        het bewaren in de instellingen staat.
        """
        velden = getattr(self, "instelling_vars", None)
        if velden and "koffer_meld_adres" in velden:
            try:
                return str(velden["koffer_meld_adres"].get()).strip()
            except Exception:  # noqa: BLE001 - een gesloten scherm mag de knop niet laten vallen
                pass
        return self._koffer_meld_adres()

    def _meld_sleutel_invoer(self) -> str:
        """De sleutel die nu in het veld staat, anders wat er bewaard is."""
        velden = getattr(self, "instelling_vars", None)
        if velden and "koffer_meld_sleutel" in velden:
            try:
                return str(velden["koffer_meld_sleutel"].get())
            except Exception:  # noqa: BLE001
                pass
        return self._koffer_meld_sleutel()

    def _test_koffer_verbinding(self):
        """Stuur één echt proefbericht naar de ingestelde website en toon de echte uitkomst.

        Geen verzonnen succes: het bericht gaat echt de deur uit via ``meld_status`` (dat gooit nooit
        een uitzondering), en wat er terugkomt — de gebruikte url, de HTTP-code en bij een fout de
        reden — is wat het scherm laat zien.
        """
        adres = self._meld_adres_invoer()
        if not adres:
            bericht = ("Vul eerst de website van het studio-dashboard in voordat je de verbinding "
                       "test (bijvoorbeeld \"192.168.1.100\" of \"https://studio.example/meld\").")
            self._toon_verbindingstest("Nog geen website ingevuld om te testen.", gelukt=False)
            self._show_warning(bericht)
            return
        sleutel = self._meld_sleutel_invoer()
        status = bouw_status(machine=machine_naam(), versie=APP_VERSION,
                             activiteit="proefmelding",
                             productie="Verbindingstest vanuit de instellingen van deze koffer")
        uitkomst = meld_status(status, adres, sleutel=sleutel)
        url = uitkomst.get("url") or "(geen adres)"
        code = uitkomst.get("code")
        if uitkomst.get("gemeld"):
            tekst = f"Proefbericht aangekomen op {url}"
            if code:
                tekst += f" (code {code})"
            tekst += ". Deze koffer kan zijn stand naar deze website sturen."
            self._toon_verbindingstest(tekst, gelukt=True)
        else:
            reden = uitkomst.get("reden") or "onbekende reden"
            tekst = f"Proefbericht niet aangekomen op {url}"
            if code:
                tekst += f" (code {code})"
            tekst += f": {reden}"
            self._toon_verbindingstest(tekst, gelukt=False)
            self._show_warning(tekst)
        self._ververs_koffers()

    def _toon_verbindingstest(self, tekst: str, *, gelukt: bool) -> None:
        """Bewaar de uitslag en zet hem op het scherm; zonder scherm blijft de uitslag leesbaar."""
        self.koffer_verbinding_tekst = tekst
        label = getattr(self, "koffer_verbinding_label", None)
        if label is None:
            return
        kleur = COLORS["success"] if gelukt else COLORS["danger"]
        try:
            label.configure(text=tekst, fg=kleur)
        except Exception:  # noqa: BLE001 - een opgeruimd scherm mag de knop niet laten vallen
            pass

    def _meldpunt_pad(self) -> Path:
        """Waar de standen van alle koffers staan: de instelling, anders naast de gegevensmap.

        Dit is de map die het meldpunt vult en die het dashboard leest. Staat er niets ingesteld, dan
        gebruikt deze machine zijn eigen gegevensmap; op de studiomachine zet Tom hier het liefst een
        map op een share neer, zodat een tweede scherm of een telefoon dezelfde standen ziet.
        """
        ingesteld = str(self.settings.get("koffer_meldpunt_pad") or "").strip()
        if ingesteld:
            return Path(ingesteld).expanduser()
        return app_data_dir() / "meldpunt"

    def _meldpunt_poort(self) -> int:
        """De poort waarop het meldpunt in de studio luistert."""
        return int(self.settings.get("koffer_meldpunt_poort") or MELDPUNT_POORT)

    def _locatie(self) -> dict:
        """Waar deze koffer staat, uit de instellingen. Leeg als er niets is ingevuld.

        Alleen dit scherm kan een plaats verzinnen die klopt; daarom is het een instelling en geen
        automatisch bepaalde waarde. Zonder naam, adres of coördinaten komt er niets terug, zodat de
        status van deze machine niet met een leeg vak "hier" lijkt te zeggen.
        """
        try:
            return maak_locatie(naam=self.settings.get("locatie_naam") or "",
                                adres=self.settings.get("locatie_adres") or "",
                                lat=self.settings.get("locatie_lat") or None,
                                lon=self.settings.get("locatie_lon") or None)
        except (ValueError, TypeError):
            # Halve of onleesbare coördinaten (bijvoorbeeld uit een met de hand bewerkt
            # instellingenbestand): dan houden we de naam en het adres, want die kloppen wel. De
            # afstand wordt dan niet berekend en dat zegt het scherm.
            try:
                return maak_locatie(naam=self.settings.get("locatie_naam") or "",
                                    adres=self.settings.get("locatie_adres") or "")
            except ValueError:
                return {}

    def _koffer_hartslag(self) -> Hartslag:
        """De hartslag van deze machine; hij wordt bij het eerste gebruik aangemaakt.

        De hartslag schrijft de status weg zolang het dashboard openstaat, ook als er niets gebeurt:
        juist een koffer die "niets doet" moet je van een koffer die uitgevallen is kunnen
        onderscheiden.
        """
        hartslag = getattr(self, "_hartslag", None)
        if hartslag is None:
            hartslag = Hartslag(self._koffer_pad(), machine=machine_naam(), versie=APP_VERSION,
                                doel=self._koffer_doel(), meld_adres=self._koffer_meld_adres(),
                                meld_sleutel=self._koffer_meld_sleutel())
            self._hartslag = hartslag
            locatie = self._locatie()
            if locatie:
                # Vanaf nu gaat de plaats mee in elk statusbericht, ook in het bericht dat naar het
                # meldpunt in de studio gaat; daar is de afstand tot de koffer dan te zien.
                hartslag.bijwerken(locatie=locatie)
            try:
                # Meteen een eerste bericht, zodat het scherm niet "geen bericht" toont terwijl de
                # koffer gewoon aanstaat; lukt het niet, dan meldt de hartslag dat zelf.
                hartslag.tik()
            except OSError:
                pass
            hartslag.start()
        return hartslag

    def _koffer_afgerond(self, kind: str, payload) -> None:
        """Na een ingest: zet de kofferstatus op rust en leg de uitkomst erin vast."""
        hartslag = getattr(self, "_hartslag", None)
        if hartslag is None:
            return
        gelukt = kind == "ok" and isinstance(payload, dict)
        hartslag.bijwerken(
            activiteit="rust" if gelukt else "fout",
            voortgang={},
            laatste_controle=(
                {"uitkomst": "geslaagd", "bestanden": payload.get("files_copied")}
                if gelukt else {"uitkomst": "mislukt", "reden": str(payload)[:200]}
            ),
        )
        try:
            # De uitkomst meteen wegschrijven; een kijker op afstand hoeft niet te wachten tot de
            # volgende hartslagronde.
            hartslag.tik()
        except OSError as fout:
            hartslag.fouten.append(f"status na de ingest wegschrijven mislukt: {fout}")

    def _koffer_stand(self, koffer: dict) -> dict:
        """De stand van één koffer: rechtstreeks als het kan, anders de laatst gepubliceerde.

        De koffer reist mee en hangt aan een vreemd netwerk; rechtstreeks vragen lukt dan niet. Is er
        een publiceerdoel ingesteld, dan leest het dashboard daar de laatst weggeschreven stand en
        zegt erbij hoe oud die is. Zonder dat doel is "geen antwoord" het eerlijke antwoord.
        """
        gelezen = haal_status_op(koffer["url"], timeout=2.0)
        if gelezen["gevonden"]:
            gelezen["naam"] = koffer["naam"]
            return gelezen
        doel = self._koffer_doel()
        if doel is not None:
            terugval = lees_status(doel / statushaam(koffer["naam"]))
            if terugval["gevonden"]:
                terugval["naam"] = koffer["naam"]
                terugval["reden"] = (f"niet rechtstreeks bereikbaar ({gelezen['reden']}); "
                                     "de laatst gepubliceerde stand wordt getoond")
                return terugval
        gelezen["naam"] = koffer["naam"]
        return gelezen

    def _render_koffer(self):
        self._section("Koffers",
                      "De flightcase met de kaartlezers en de SSD's verhuist met de productie mee. "
                      "Dit scherm laat zien wat deze machine doet en hoe vers dat bericht is, en "
                      "volgt de andere koffers rechtstreeks, via het meldpunt of via de laatst "
                      "gepubliceerde stand.")
        hartslag = self._koffer_hartslag()

        eigen = self._card(self.page, padx=22, pady=20)
        eigen.pack(fill="x", padx=38, pady=(0, 12))
        tk.Label(eigen, text="DEZE KOFFER", bg=COLORS["surface"], fg=COLORS["accent_dark"],
                 font=("Segoe UI", 8, "bold")).pack(anchor="w")
        self.koffer_eigen_label = tk.Label(eigen, text=statusregel(lees_status(hartslag.pad)),
                                           bg=COLORS["surface"], fg=COLORS["text"],
                                           font=("Segoe UI", 13, "bold"), wraplength=660,
                                           justify="left")
        self.koffer_eigen_label.pack(anchor="w", pady=(10, 4))
        self.koffer_eigen_detail = tk.Label(eigen, text="", bg=COLORS["surface"], fg=COLORS["muted"],
                                            font=("Segoe UI", 9), wraplength=660, justify="left")
        self.koffer_eigen_detail.pack(anchor="w", pady=(0, 12))
        self.koffer_locatie_label = tk.Label(eigen, text=self._koffer_locatie_tekst(),
                                             bg=COLORS["surface"], fg=COLORS["muted"],
                                             font=("Segoe UI", 9), wraplength=660, justify="left")
        self.koffer_locatie_label.pack(anchor="w", pady=(0, 12))
        knoppen = tk.Frame(eigen, bg=COLORS["surface"])
        knoppen.pack(anchor="w")
        self._secondary_button(knoppen, "Verversen", self._ververs_koffers).pack(side="left")
        self._secondary_button(knoppen, "Schijven meten", self._meet_schijven).pack(side="left", padx=8)
        self._secondary_button(knoppen, "Publiceren", self._publiceer_kofferstatus).pack(side="left")
        dienst = getattr(self, "_koffer_dienst", None)
        if dienst is None:
            self._secondary_button(knoppen, "Statusdienst starten",
                                   self._start_statusdienst).pack(side="left", padx=8)
        else:
            self._secondary_button(knoppen, "Statusdienst stoppen",
                                   self._stop_statusdienst).pack(side="left", padx=8)
        self.koffer_dienst_label = tk.Label(eigen, text=self._koffer_dienst_tekst(),
                                            bg=COLORS["surface"], fg=COLORS["muted"],
                                            font=("Segoe UI", 9), wraplength=660, justify="left")
        self.koffer_dienst_label.pack(anchor="w", pady=(10, 0))

        # --- Het meldpunt: hier komen de standen binnen van koffers die op een vreemd netwerk staan.
        meldpunt_kaart = self._card(self.page, padx=22, pady=20)
        meldpunt_kaart.pack(fill="x", padx=38, pady=(0, 12))
        tk.Label(meldpunt_kaart, text="VANUIT DE STUDIO (MELDPUNT)",
                 bg=COLORS["surface"], fg=COLORS["accent_dark"],
                 font=("Segoe UI", 8, "bold")).pack(anchor="w")
        tk.Label(meldpunt_kaart,
                 text=("Een koffer op een vreemd netwerk kan dit dashboard niet bereiken; daarom "
                       "stuurt elke koffer zijn status naar het meldpunt en leest dit scherm dat "
                       "meldpunt. De tijd tussen haakjes is de tijd sinds het meldpunt het bericht "
                       "aannam, niet het uur van de koffer zelf."),
                 bg=COLORS["surface"], fg=COLORS["muted"], font=("Segoe UI", 9), wraplength=660,
                 justify="left").pack(anchor="w", pady=(10, 4))
        self.meldpunt_lijst = tk.Frame(meldpunt_kaart, bg=COLORS["surface"])
        self.meldpunt_lijst.pack(fill="x", pady=(6, 0))
        self.meldpunt_knoppen = tk.Frame(meldpunt_kaart, bg=COLORS["surface"])
        self.meldpunt_knoppen.pack(anchor="w", pady=(12, 0))
        self._teken_meldpuntknoppen()
        self.meldpunt_label = tk.Label(meldpunt_kaart, text=self._meldpunt_tekst(),
                                       bg=COLORS["surface"], fg=COLORS["muted"],
                                       font=("Segoe UI", 9), wraplength=660, justify="left")
        self.meldpunt_label.pack(anchor="w", pady=(10, 0))

        self.koffer_lijst = tk.Frame(self.page, bg=COLORS["background"])
        self.koffer_lijst.pack(fill="x", padx=0, pady=(0, 24))
        self._ververs_koffers()

    def _meldpunt_tekst(self) -> str:
        """Wat het meldpunt doet, waar het staat en hoeveel koffers het volgt."""
        dienst = getattr(self, "_meldpunt_dienst", None)
        regels = lees_meldpunt(self._meldpunt_pad())
        vers = [r for r in regels if not r.get("verouderd")]
        if dienst is None:
            kop = (f"Het meldpunt staat uit. Start het om standen van koffers op een vreemd netwerk "
                   f"binnen te halen op poort {self._meldpunt_poort()}.")
        else:
            kop = (f"Het meldpunt luistert op poort {dienst.poort}. Een koffer buiten het netwerk "
                   f"meldt zich op {dienst.url}")
        return (f"{kop} De standen staan in {self._meldpunt_pad()}: {len(regels)} koffer(s), "
                f"waarvan {len(vers)} met een vers bericht.")

    def _teken_meldpunt(self):
        """Teken de standen die via het meldpunt binnenkwamen, met de leeftijd erbij."""
        houder = getattr(self, "meldpunt_lijst", None)
        if houder is None:
            return
        for kind in houder.winfo_children():
            kind.destroy()
        regels = lees_meldpunt(self._meldpunt_pad())
        if not regels:
            tk.Label(houder, text="Nog geen enkele koffer heeft zich bij dit meldpunt gemeld.",
                     bg=COLORS["surface"], fg=COLORS["muted"], font=("Segoe UI", 9),
                     wraplength=660, justify="left").pack(anchor="w")
            return
        for regel in regels:
            kleur = COLORS["danger"] if (not regel.get("gevonden") or regel.get("verouderd")) \
                else COLORS["text"]
            tk.Label(houder, text=statusregel(regel), bg=COLORS["surface"], fg=kleur,
                     font=("Segoe UI", 11, "bold"), wraplength=660,
                     justify="left").pack(anchor="w", pady=(6, 0))
            tk.Label(houder, text=self._koffer_locatie_regel(regel.get("status")),
                     bg=COLORS["surface"], fg=COLORS["muted"], font=("Segoe UI", 9), wraplength=660,
                     justify="left").pack(anchor="w")
            tk.Label(houder, text=self._koffer_detail(regel.get("status")), bg=COLORS["surface"],
                     fg=COLORS["muted"], font=("Segoe UI", 9), wraplength=660,
                     justify="left").pack(anchor="w")

    def _teken_meldpuntknoppen(self):
        """Zet de juiste knop neer: starten als het meldpunt uit staat, stoppen als het loopt.

        Alleen deze knoppenrij wordt opnieuw opgebouwd en niet het hele scherm, zodat het scherm
        niet verspringt als het meldpunt aan of uit gaat.
        """
        houder = getattr(self, "meldpunt_knoppen", None)
        if houder is None:
            return
        for kind in houder.winfo_children():
            kind.destroy()
        if getattr(self, "_meldpunt_dienst", None) is None:
            self._secondary_button(houder, "Meldpunt starten",
                                   self._start_meldpunt).pack(side="left")
        else:
            self._secondary_button(houder, "Meldpunt stoppen",
                                   self._stop_meldpunt).pack(side="left")
        self._secondary_button(houder, "Melden nu", self._meld_nu).pack(side="left", padx=8)

    def _start_meldpunt(self):
        """Zet het meldpunt aan, zodat koffers buiten het netwerk hier hun stand kwijt kunnen."""
        if getattr(self, "_meldpunt_dienst", None) is not None:
            self._show_warning("Het meldpunt loopt al.")
            return
        poort = self._meldpunt_poort()
        try:
            self._meldpunt_dienst = Meldpunt(self._meldpunt_pad(), poort=poort, host="0.0.0.0").start()
        except OSError as fout:
            self._show_warning(f"Het meldpunt kon niet starten op poort {poort}: {fout}")
            return
        self.status_var.set(f"Meldpunt luistert op poort {self._meldpunt_dienst.poort}.")
        self.status_label.configure(bg=COLORS["success_pale"], fg=COLORS["success"])
        self._teken_meldpuntknoppen()
        self._ververs_koffers()

    def _stop_meldpunt(self):
        dienst = getattr(self, "_meldpunt_dienst", None)
        if dienst is None:
            return
        dienst.stop()
        self._meldpunt_dienst = None
        self.status_var.set("Meldpunt gestopt.")
        self.status_label.configure(bg=COLORS["accent_pale"], fg=COLORS["accent_dark"])
        self._teken_meldpuntknoppen()
        self._ververs_koffers()

    def _meld_nu(self):
        """Stuur de status van deze machine één keer naar het meldpunt (of zeg dat het adres mist)."""
        adres = self._koffer_meld_adres()
        if not adres:
            self._show_warning("Stel eerst het meldadres in bij de instellingen: het adres van het "
                               "meldpunt in de studio, bijvoorbeeld \"192.168.1.100\".")
            return
        hartslag = self._koffer_hartslag()
        if not hartslag.meld_adres:
            # Het adres is net ingesteld terwijl de hartslag al liep; neem het over in plaats van
            # een tweede hartslag te beginnen.
            hartslag.meld_adres = adres
            hartslag.meld_sleutel = self._koffer_meld_sleutel()
        try:
            uitkomst = hartslag.tik()
        except OSError as fout:
            self._show_warning(f"De status kon niet worden weggeschreven: {fout}")
            return
        gemeld = uitkomst.get("gemeld") or {}
        if gemeld.get("gemeld"):
            self.status_var.set(f"Status gemeld aan het meldpunt ({gemeld['url']}).")
            self.status_label.configure(bg=COLORS["success_pale"], fg=COLORS["success"])
        else:
            self._show_warning("Melden lukte niet: " + str(gemeld.get("reden") or "onbekende reden"))
        self._ververs_koffers()

    def _koffer_dienst_tekst(self) -> str:
        """Wat er te zien is voor een scherm op de set: het adres van de statusdienst."""
        dienst = getattr(self, "_koffer_dienst", None)
        if dienst is None:
            poort = int(self.settings.get("koffer_poort") or STANDAARD_POORT)
            return (f"De statusdienst staat uit. Start hem om deze koffer op poort {poort} bereikbaar "
                    "te maken voor een scherm op de set of een telefoon in hetzelfde netwerk.")
        return (f"De statusdienst luistert op poort {dienst.poort}. Een scherm op de set opent "
                f"http://{machine_naam()}:{dienst.poort}/ en ziet de status zichzelf elke twintig "
                f"seconden verversen; het bestand staat op {dienst.url}")

    def _start_statusdienst(self):
        if getattr(self, "_koffer_dienst", None) is not None:
            self._show_warning("De statusdienst loopt al.")
            return
        poort = int(self.settings.get("koffer_poort") or STANDAARD_POORT)
        try:
            self._koffer_dienst = StatusServer(self._koffer_pad(), poort=poort, host="0.0.0.0").start()
        except OSError as fout:
            self._show_warning(f"De statusdienst kon niet starten op poort {poort}: {fout}")
            return
        self.status_var.set(f"Statusdienst luistert op poort {self._koffer_dienst.poort}.")
        self.status_label.configure(bg=COLORS["success_pale"], fg=COLORS["success"])
        self._render_koffer()

    def _stop_statusdienst(self):
        dienst = getattr(self, "_koffer_dienst", None)
        if dienst is None:
            return
        dienst.stop()
        self._koffer_dienst = None
        self.status_var.set("Statusdienst gestopt.")
        self.status_label.configure(bg=COLORS["accent_pale"], fg=COLORS["accent_dark"])
        self._render_koffer()

    def _publiceer_kofferstatus(self):
        """Zet de status van deze machine één keer op het publiceerdoel (share of cloudmap)."""
        doel = self._koffer_doel()
        if doel is None:
            self._show_warning("Stel eerst een publiceerdoel in bij de instellingen: een "
                               "netwerkshare of de map die naar de cloud synchroniseert.")
            return
        hartslag = self._koffer_hartslag()
        try:
            uitkomst = hartslag.tik()
        except OSError as fout:
            self._show_warning(f"De status kon niet worden weggeschreven: {fout}")
            return
        gepubliceerd = uitkomst.get("gepubliceerd")
        if gepubliceerd:
            self.status_var.set(f"Status gepubliceerd naar {gepubliceerd['pad']}.")
            self.status_label.configure(bg=COLORS["success_pale"], fg=COLORS["success"])
        else:
            self._show_warning("De status is lokaal weggeschreven, maar publiceren lukte niet: "
                               + "; ".join(hartslag.fouten[-1:]) if hartslag.fouten else
                               "De status is lokaal weggeschreven.")
        self._ververs_koffers()

    def _meet_schijven(self):
        """Meet de ruimte op de bestemmingen uit het innamescherm en zet die in de status."""
        paden = [self.ingest_vars["ssd_a"].get().strip(), self.ingest_vars["ssd_b"].get().strip()]
        paden = [pad for pad in paden if pad]
        if not paden:
            self._show_warning("Vul eerst de bestemmingen in op het scherm Nieuwe ingest.")
            return
        hartslag = self._koffer_hartslag()
        schijven = schijven_van(paden)
        hartslag.bijwerken(schijven=schijven)
        try:
            hartslag.tik()
        except OSError as fout:
            self._show_warning(f"De status kon niet worden weggeschreven: {fout}")
            return
        krap = [schijf["naam"] for schijf in schijven if schijf.get("oordeel") in ("krap", "let op")]
        self.status_var.set("Schijfruimte gemeten." + (f" Let op: {', '.join(krap)}." if krap else ""))
        self.status_label.configure(
            bg=COLORS["warning_pale"] if krap else COLORS["success_pale"],
            fg=COLORS["warning"] if krap else COLORS["success"])
        self._ververs_koffers()

    def _ververs_koffers(self):
        """Haal de stand van elke koffer op en teken de kaarten opnieuw."""
        hartslag = getattr(self, "_hartslag", None)
        if hartslag is not None and hasattr(self, "koffer_eigen_label"):
            gelezen = lees_status(hartslag.pad)
            self.koffer_eigen_label.configure(text=statusregel(gelezen),
                                              fg=COLORS["danger"] if gelezen["verouderd"] else COLORS["text"])
            self.koffer_eigen_detail.configure(text=self._koffer_detail(gelezen["status"]))
            self.koffer_locatie_label.configure(text=self._koffer_locatie_tekst())
            self.koffer_dienst_label.configure(text=self._koffer_dienst_tekst())
        if hasattr(self, "meldpunt_label"):
            self.meldpunt_label.configure(text=self._meldpunt_tekst())
            self._teken_meldpunt()
        houder = getattr(self, "koffer_lijst", None)
        if houder is None:
            return
        koffers = [k for k in koffers_uit_instelling(self.settings.get("koffers")) if "fout" not in k]
        fouten = [k["fout"] for k in koffers_uit_instelling(self.settings.get("koffers")) if "fout" in k]
        if self.test_mode or not koffers:
            # In proefmodus (en zonder kofferlijst) meteen tekenen: geen draad, geen wachttijd.
            self._teken_koffers(koffers, [self._koffer_stand(k) for k in koffers], fouten)
            return

        def werk():
            uitkomsten = [self._koffer_stand(koffer) for koffer in koffers]
            # Het ophalen gebeurt in een werkdraad; het tekenen gaat terug naar de hoofddraad,
            # zodat er nooit vanuit een tweede draad aan het venster wordt geraakt.
            try:
                self.root.after(0, lambda: self._teken_koffers(koffers, uitkomsten, fouten))
            except (RuntimeError, AttributeError):
                pass

        threading.Thread(target=werk, name="kofferstatus", daemon=True).start()

    def _koffer_locatie_tekst(self) -> str:
        """Waar deze koffer zelf staat, met de eerlijke gevallen erin.

        Zonder locatie zeggen we dat er niets is ingesteld en wat dat kost: de studio ziet de koffer
        dan wel met zijn stand, maar niet waar hij is. Een leeg vak zou als "hier" lezen.
        """
        locatie = self._locatie()
        if not locatie:
            return ("Locatie: nog niet ingesteld. Vul bij Instellingen in waar deze koffer staat; die "
                    "plaats gaat mee in elk statusbericht, zodat de studio kan zien waar hij is en "
                    "hoe ver hij van de studio staat.")
        return f"Locatie van deze koffer: {beschrijf_locatie(locatie)}"

    def _koffer_locatie_regel(self, status) -> str:
        """De plaats die een andere koffer meldt, en hoe ver die van deze machine staat."""
        locatie = (status or {}).get("locatie") or {}
        if not locatie:
            return "Locatie: niet gemeld (deze koffer stuurt zijn plaats nog niet mee)."
        return f"Locatie: {beschrijf_locatie(locatie, vanaf=self._locatie() or None)}"

    def _koffer_detail(self, status) -> str:
        """De regels onder een kofferregel: versie, voortgang, tempo, schijven en waarschuwingen."""
        if not status:
            return "Nog geen bericht ontvangen van deze koffer."
        stukken = []
        if status.get("versie"):
            stukken.append(f"versie {status['versie']}")
        voortgang = status.get("voortgang") or {}
        if voortgang.get("percent") is not None:
            stukken.append(f"{voortgang['percent']}% van {voortgang.get('files_total', '?')} bestanden")
        if voortgang.get("mbps"):
            stukken.append(f"{voortgang['mbps']} MB/s")
        if status.get("temperatuur"):
            stukken.append(f"{status['temperatuur']} °C")
        if status.get("bezig_seconden"):
            stukken.append(f"bezig sinds {round(status['bezig_seconden'])} s")
        schijven = status.get("schijven") or []
        for schijf in schijven[:4]:
            if schijf.get("meetbaar"):
                stukken.append(f"{schijf['naam']}: {schijf['vrij_procent']}% vrij ({schijf['oordeel']})")
            else:
                stukken.append(f"{schijf['naam']}: {schijf.get('reden', 'niet te meten')}")
        laatste = status.get("laatste_controle") or {}
        if laatste.get("uitkomst"):
            stukken.append(f"laatste ingest: {laatste['uitkomst']}")
        waarschuwingen = status.get("waarschuwingen") or []
        stukken.extend(f"let op: {melding}" for melding in waarschuwingen[:3])
        return "  ·  ".join(stukken) if stukken else "Geen bijzonderheden in het bericht."

    def _teken_koffers(self, koffers, uitkomsten, fouten=()):
        houder = getattr(self, "koffer_lijst", None)
        if houder is None:
            return
        for kind in houder.winfo_children():
            kind.destroy()
        for fout in fouten:
            tk.Label(houder, text=f"Let op: {fout}", bg=COLORS["warning_pale"], fg=COLORS["warning"],
                     font=("Segoe UI", 9), wraplength=660, justify="left",
                     padx=12, pady=8).pack(fill="x", padx=38, pady=(0, 8))
        if not koffers:
            kaart = self._card(houder, padx=22, pady=20)
            kaart.pack(fill="x", padx=38)
            tk.Label(kaart, text="ANDERE KOFFERS", bg=COLORS["surface"], fg=COLORS["accent_dark"],
                     font=("Segoe UI", 8, "bold")).pack(anchor="w")
            tk.Label(kaart, text="Er zijn nog geen koffers ingesteld. Vul ze in bij de instellingen "
                                'als "naam=adres", bijvoorbeeld "set=192.168.1.40". Met een '
                                "publiceerdoel blijft de laatst bekende stand zichtbaar als een "
                                "koffer op een ander netwerk zit.",
                     bg=COLORS["surface"], fg=COLORS["muted"], font=("Segoe UI", 9),
                     wraplength=660, justify="left").pack(anchor="w", pady=(10, 0))
            return
        for koffer, gelezen in zip(koffers, uitkomsten):
            kaart = self._card(houder, padx=22, pady=18)
            kaart.pack(fill="x", padx=38, pady=(0, 12))
            kop = tk.Frame(kaart, bg=COLORS["surface"])
            kop.pack(fill="x")
            tk.Label(kop, text=koffer["naam"].upper(), bg=COLORS["surface"], fg=COLORS["accent_dark"],
                     font=("Segoe UI", 8, "bold")).pack(side="left")
            bron = "rechtstreeks" if gelezen.get("bron") == "netwerk" else "laatst gepubliceerde stand"
            tk.Label(kop, text=bron, bg=COLORS["surface"], fg=COLORS["muted"],
                     font=("Segoe UI", 8)).pack(side="right")
            kleur = COLORS["danger"] if (not gelezen.get("gevonden") or gelezen.get("verouderd")) \
                else COLORS["text"]
            tk.Label(kaart, text=statusregel(gelezen), bg=COLORS["surface"], fg=kleur,
                     font=("Segoe UI", 12, "bold"), wraplength=660, justify="left").pack(anchor="w",
                                                                                          pady=(8, 4))
            tk.Label(kaart, text=self._koffer_locatie_regel(gelezen.get("status")),
                     bg=COLORS["surface"], fg=COLORS["muted"], font=("Segoe UI", 9), wraplength=660,
                     justify="left").pack(anchor="w")
            tk.Label(kaart, text=self._koffer_detail(gelezen.get("status")), bg=COLORS["surface"],
                     fg=COLORS["muted"], font=("Segoe UI", 9), wraplength=660,
                     justify="left").pack(anchor="w")

    def _render_documents(self):
        self._section("Documenten",
                      "Hier stonden de handleiding, het ontwerp, de onderdelenlijst, het meldpunt, "
                      "het bouwplan en de optieboeken van deze pilot. Die zijn op verzoek van de "
                      "eigenaar uit de software en van de schijven gehaald; er staan hier dus geen "
                      "documenten meer.")
        if not DOCUMENTEN:
            tk.Label(self.page,
                     text="Er staan geen documenten in deze installatie; ze zijn uit de software "
                          "gehaald.",
                     bg=COLORS["background"], fg=COLORS["muted"], font=("Segoe UI", 9),
                     wraplength=700, justify="left").pack(anchor="w", padx=38, pady=(0, 12))
        for nummer, titel, omschrijving, relatief in DOCUMENTEN:
            self._document_kaart(nummer, titel, omschrijving, relatief)
        self._section("Optieboeken",
                      "Hier stonden de boeken met de opties waaruit de software wordt gebouwd, het "
                      "oudste eerst. Die zijn eveneens uit de software en van de schijven gehaald.")
        boeken = self._optieboeken()
        if not boeken:
            tk.Label(self.page, text="Geen optieboeken in deze installatie.",
                     bg=COLORS["background"], fg=COLORS["muted"], font=("Segoe UI", 9),
                     wraplength=700, justify="left").pack(anchor="w", padx=38, pady=(0, 12))
        for nummer, titel, omschrijving, pad in boeken:
            self._document_kaart(nummer, titel, omschrijving, pad)
        tk.Label(self.page,
                 text="De hardwarekeuze moet nog aan de eigen cameramedia en kaartlezers worden getoetst.",
                 bg=COLORS["background"], fg=COLORS["muted"], font=("Segoe UI", 9),
                 wraplength=700, justify="left").pack(anchor="w", padx=38, pady=(0, 24))

    def _document_kaart(self, nummer: str, titel: str, omschrijving: str, relatief: str):
        """Eén document als kaart, met de knop om het te openen.

        Staat het bestand er niet (een oude installatie, of een bundel zonder documenten), dan zegt
        de kaart dat met de reden. Een knop die niets doet is erger dan een eerlijke melding.
        """
        pad = asset_path(relatief)
        aanwezig = pad.is_file()
        card = self._card(self.page, padx=22, pady=20)
        card.pack(fill="x", padx=38, pady=(0, 12))
        tk.Label(card, text=nummer, bg=COLORS["accent_pale"], fg=COLORS["accent_dark"],
                 font=("Segoe UI", 8, "bold"), padx=9, pady=5).pack(anchor="w")
        tk.Label(card, text=titel, bg=COLORS["surface"], fg=COLORS["text"],
                 font=("Segoe UI", 14, "bold")).pack(anchor="w", pady=(12, 4))
        tk.Label(card, text=omschrijving, bg=COLORS["surface"], fg=COLORS["muted"],
                 font=("Segoe UI", 9), wraplength=560, justify="left").pack(anchor="w", pady=(0, 14))
        if aanwezig:
            self._secondary_button(card, "Open PDF",
                                   lambda p=relatief: self._open_document(p)).pack(anchor="w")
        else:
            tk.Label(card, text=f"Niet gevonden in deze installatie: {pad.name}",
                     bg=COLORS["surface"], fg=COLORS["danger"], font=("Segoe UI", 9),
                     wraplength=560, justify="left").pack(anchor="w")

    def _optieboeken(self) -> list[tuple[str, str, str, str]]:
        """De optieboeken die in deze installatie liggen, het oudste boek eerst.

        Er wordt gezocht en niet geteld: een nieuw boek hoort vanzelf op dit scherm te staan zonder
        dat iemand hier een regel bij schrijft. De volgorde komt uit het eerste nummer in de
        bestandsnaam (het nummer waarmee het boek begint); het boek zonder nummer is het eerste.
        """
        map_ = asset_path("docs")
        if not map_.is_dir():
            return []

        def sleutel(pad: Path) -> tuple[int, int, str]:
            cijfers = re.findall(r"\d+", pad.stem)
            return (1, int(cijfers[0]), pad.name) if cijfers else (0, 0, pad.name)

        uit = []
        for pad in sorted(map_.glob("opties-*.pdf"), key=sleutel):
            naam = re.sub(r"(?<!\d)-(?!\d)", " ", pad.stem.replace("opties-", "").replace("_", " "))
            titel = f"Optieboek {naam}"
            uit.append((f"BOEK {len(uit) + 1}", titel,
                        "Alle opties uit dit boek, met nummer en omschrijving.",
                        f"docs/{pad.name}"))
        return uit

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

    def _tempo_tekst(self) -> str:
        rust = int(self.settings.get("file_delay_seconds"))
        plafond = int(self.settings.get("max_megabytes_per_second"))
        stromen = int(self.settings.get("streams"))
        buffer_mb = int(self.settings.get("buffer_bytes")) / 1024 / 1024
        volgorde = str(self.settings.get("file_order"))
        vervolg = "aan" if self.settings.get("resume_incomplete") else "uit"
        delen = [f"rust tussen bestanden {rust} s" if rust else "geen rust tussen bestanden",
                 f"plafond {plafond} MB/s" if plafond else "geen doorvoerplafond",
                 f"{stromen} bestand(en) tegelijk" if stromen > 1 else "één bestand tegelijk",
                 f"buffer {buffer_mb:g} MB" if buffer_mb else "buffer automatisch",
                 f"volgorde {volgorde}",
                 f"verdergaan na een onderbreking: {vervolg}"]
        return "Tempo en herstel · " + " · ".join(delen) + " · aan te passen bij Instellingen."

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
        if self.store is not None:
            rol = self.session["role"]
            buiten = [pad for pad in (values["source"], values["ssd_a"], values["ssd_b"])
                      if not self.store.mag_pad(rol, pad)]
            if buiten:
                self._show_warning(
                    "Deze rol mag niet in " + ", ".join(buiten) + " werken. Kies een werkruimte van "
                    "je rol of vraag een beheerder om die map toe te voegen.")
                return
        self.pause_event.clear()
        self.cancel_event.clear()
        self.pauze_button.configure(text="Pauzeren")
        rust = float(self.settings.get("file_delay_seconds"))
        plafond = float(self.settings.get("max_megabytes_per_second")) or None
        stromen = int(self.settings.get("streams"))
        buffer_bytes = int(self.settings.get("buffer_bytes")) or None
        volgorde = str(self.settings.get("file_order"))
        gezondheid = bool(self.settings.get("check_drive_health"))
        temperatuurgrens = float(self.settings.get("temperature_limit"))
        # Alles wat met tkinter te maken heeft wordt hier op de hoofddraad gelezen;
        # de taak zelf loopt in een werkdraad en mag geen venster aanraken.
        overslaan = bool(self.skip_system_var.get())
        hervatten = bool(self.settings.get("resume_incomplete"))
        pause_event, cancel_event = self.pause_event, self.cancel_event

        # Vanaf hier is de koffer te volgen: de hartslag meldt wat er loopt en hoe ver het is.
        hartslag = self._koffer_hartslag()
        hartslag.bijwerken(activiteit="inname", kaart=values["card_id"],
                           productie=values["production"],
                           schijven=schijven_van([values["ssd_a"], values["ssd_b"]]),
                           waarschuwingen=[], voortgang={})

        melder = self._melder()
        minuten = int(self.settings.get("inactivity_minutes") or 0)
        wacht = None
        if minuten > 0 and melder.heeft_kanaal():
            from applicatie.notifications import Inactiviteitswacht

            wacht = Inactiviteitswacht(melder, kaart=values["card_id"],
                                       drempel_seconden=minuten * 60,
                                       melden=self._meld_uitkomst)
            wacht.start()
        self._inactiviteitswacht = wacht

        def zet_voortgang(stand: dict) -> None:
            """Bewaar alleen de tellers; deze functie loopt in een werkdraad."""
            self._voortgang = dict(stand)
            hartslag.bijwerken(voortgang=dict(stand))
            if wacht is not None:
                wacht.tik(stand)

        self._launch_job(
            lambda: ingest_card(values["source"], [values["ssd_a"], values["ssd_b"]],
                                values["card_id"], values["production"],
                                skip_system_files=overslaan,
                                file_delay_seconds=rust,
                                max_megabytes_per_second=plafond,
                                streams=stromen,
                                buffer_bytes=buffer_bytes,
                                order=volgorde,
                                health_check=gezondheid,
                                temperature_limit=temperatuurgrens,
                                resume=hervatten,
                                progress=zet_voortgang,
                                pause_event=pause_event,
                                cancel_event=cancel_event),
            job_type="ingest",
        )

    def _start_ruimteprognose(self):
        values = {key: value.get().strip() for key, value in self.ingest_vars.items()}
        if not values["source"] or not values["ssd_a"] or not values["ssd_b"]:
            self._show_warning("Vul de bronkaart en beide SSD-bestemmingen in.")
            return
        overslaan = bool(self.skip_system_var.get())
        self._launch_job(
            lambda: ruimte_prognose_opdracht(values["source"], [values["ssd_a"], values["ssd_b"]],
                                             skip_system_files=overslaan),
            job_type="ruimte",
        )

    def _kies_planning(self):
        """Lees de draaiplanning in en vul kaart-ID en productie aan als ze nog leeg zijn."""
        pad = filedialog.askopenfilename(
            title="Kies de draaiplanning (CSV of ICS)",
            filetypes=(("Planning", "*.csv *.ics"), ("Alle bestanden", "*.*")),
        )
        if not pad:
            return
        try:
            from klant.planning import lees_planning, samenvatting, voor_datum, voorstel_voor_ingest

            planning = lees_planning(pad)
        except Exception as fout:
            self._show_warning(f"De planning kon niet worden gelezen: {fout}")
            return
        self.planning = planning
        voorstel = voorstel_voor_ingest(planning,
                                        productie=self.ingest_vars["production"].get(),
                                        kaart=self.ingest_vars["card_id"].get())
        if voorstel["gevonden"]:
            if not self.ingest_vars["card_id"].get().strip():
                self.ingest_vars["card_id"].set(voorstel["kaart"])
            if not self.ingest_vars["production"].get().strip():
                self.ingest_vars["production"].set(voorstel["productie"])
        overzicht = samenvatting(planning)
        regels = [f"PLANNING · {overzicht['datum']} · {overzicht['aantal']} draaidag(en)"]
        for regel in voor_datum(planning):
            kaarten = ", ".join(regel["kaarten"]) or "geen kaart in de planning"
            extra = f"  ·  {regel['operator']}" if regel["operator"] else ""
            klant = f"  ·  {regel['klant']}" if regel["klant"] else ""
            regels.append(f"• {regel['productie']}  —  {kaarten}{extra}{klant}")
        regels.extend(f"Let op: {melding}" for melding in planning["warnings"])
        self.ingest_result_text = "\n".join(regels)
        houder = getattr(self, "ingest_result", None)
        if houder is not None:
            self._set_box_text(houder, self.ingest_result_text)
        self.status_var.set(voorstel["melding"])
        self.status_label.configure(
            bg=COLORS["success_pale"] if voorstel["gevonden"] else COLORS["warning_pale"],
            fg=COLORS["success"] if voorstel["gevonden"] else COLORS["warning"])

    def _bewijs_map(self) -> Path | None:
        """Waar het afleverbewijs terechtkomt.

        De ingestelde map als die er is; anders een map ``Bewijs`` naast de
        productiemap op de eerste bestemming. Bewust niet ín de map met het
        manifest: anders ziet de controle op die kopie het bewijs als een extra
        bestand en meldt hij een afwijking.
        """
        ingesteld = str(self.settings.get("delivery_folder") or "").strip()
        if ingesteld:
            pad = Path(ingesteld).expanduser()
            if pad.is_dir():
                return pad
        if self.last_ingest:
            doelen = self.last_ingest.get("destinations") or []
            if doelen:
                return Path(str(doelen[0])).parent / "Bewijs"
        return None

    def _vang_schermafdruk(self) -> Path | None:
        """Leg het dashboard vast als JPEG. Lukt dat niet, dan komt het bewijs zonder beeld."""
        try:
            from PIL import ImageGrab
        except Exception:
            return None
        try:
            self.root.update_idletasks()
            x, y = self.root.winfo_rootx(), self.root.winfo_rooty()
            breedte, hoogte = self.root.winfo_width(), self.root.winfo_height()
            beeld = ImageGrab.grab(bbox=(x, y, x + breedte, y + hoogte))
            pad = Path(tempfile.gettempdir()) / "werdens-media-resultaat.jpg"
            beeld.convert("RGB").save(pad, format="JPEG", quality=88)
            return pad
        except Exception:
            return None

    def _schrijf_bewijs(self, resultaat: dict) -> dict | None:
        doel = self._bewijs_map()
        if doel is None:
            return None
        schermafdruk = self._vang_schermafdruk() if self.settings.get("delivery_screenshot") else None
        return bewijs_bij_ingest(resultaat, doel, schermafdruk=schermafdruk,
                                 ontvanger=str(self.settings.get("delivery_to") or ""))

    def _toon_bewijspaden(self, uitkomst: dict) -> None:
        """Zet de paden van het bewijs in het resultaatvenster, als dat er nog is.

        In de schermafdrukmodus wordt een scherm tussen twee stappen opgeruimd; het
        tekstvak kan dan al weg zijn. De tekst zelf wordt altijd bewaard, zodat het
        scherm bij het opnieuw opbouwen het juiste laat zien.
        """
        houder = getattr(self, "ingest_result", None)
        widget = getattr(houder, "text_widget", None)
        regel = (f"\n\nAfleverbewijs: {uitkomst['pdf']}\nHashlijst: {uitkomst['csv']}")
        self.ingest_result_text += regel
        if widget is None:
            return
        try:
            widget.configure(state="normal")
            widget.insert("end", regel)
            widget.configure(state="disabled")
            widget.see("end")
        except Exception:  # Het venster kan intussen zijn opgeruimd.
            return

    def _schrijf_bewijs_indien_gevraagd(self, resultaat: dict) -> None:
        if not self.settings.get("write_delivery_report"):
            return
        try:
            uitkomst = self._schrijf_bewijs(resultaat)
        except Exception as fout:
            self.status_var.set(f"Het afleverbewijs kon niet worden gemaakt: {fout}")
            return
        if uitkomst is not None:
            self._toon_bewijspaden(uitkomst)

    def _weekoverzicht_tekst(self) -> str:
        """Korte tekst van het weekoverzicht voor het overzichtsscherm."""
        overzicht = self.weekoverzicht()
        periode = overzicht["periode"]
        return (f"{periode['vanaf']} tot {periode['tot']} · {overzicht['cards']} kaart(en) · "
                f"{overzicht['files']} bestand(en) · {overzicht['terabytes']:.2f} TB verwerkt · "
                f"{overzicht['failed_ingests']} mislukte ingest(s) · "
                f"{overzicht['failed_uploads']} mislukte upload(s)"
                + (f" · meeste werk: {next(iter(overzicht['productions']))}"
                   if overzicht["productions"] else ""))

    def _ververs_weekoverzicht(self):
        if getattr(self, "week_tekst", None) is not None:
            self.week_tekst.configure(text=self._weekoverzicht_tekst())

    def _melder(self) -> Melder:
        return Melder(self.settings)

    def _meld_uitkomst(self, uitkomst: dict) -> None:
        if uitkomst.get("verstuurd"):
            self.status_var.set("Melding verstuurd naar de dienstdoende persoon")
        else:
            self.status_var.set(f"Melding niet verstuurd: {uitkomst.get('fout', 'onbekende reden')}")

    def _meld_geweigerd(self, handeling: str) -> None:
        """Laat de beheerder weten dat iemand iets probeerde wat zijn rol niet mag."""
        try:
            uitkomst = self._melder().meld_geweigerde_handeling(
                naam=self.session.get("display_name", "?"),
                rol=role_label(self.session.get("role", "?")),
                handeling=handeling.replace("_", " "),
                machine=machine_naam())
        except Exception as fout:  # noqa: BLE001 - een melding mag nooit de app laten vallen
            self.status_var.set(f"Melding niet verstuurd: {fout}")
            return
        self._meld_uitkomst(uitkomst)

    def _verwerk_geschiedenis(self, resultaat: dict) -> None:
        """Leg de ingest vast in de geschiedenis en meld het als er iets misging."""
        wacht, self._inactiviteitswacht = self._inactiviteitswacht, None
        if wacht is not None:
            wacht.stop()
        try:
            bewaar_ingest(resultaat)
        except Exception as fout:
            self.status_var.set(f"De geschiedenis kon niet worden bijgewerkt: {fout}")
            return
        melder = self._melder()
        if not melder.heeft_kanaal():
            return
        fouten = resultaat.get("failed_files") or []
        if fouten:
            if not self.settings.get("notify_on_failure"):
                return
            uitkomst = melder.meld_ingest_met_fouten(
                kaart=str(resultaat.get("card_id") or ""),
                productie=str(resultaat.get("shoot") or ""),
                bestanden=int(resultaat.get("file_count") or 0), fouten=len(fouten),
                details=", ".join(str(item.get("path")) for item in fouten[:5]))
        else:
            # Gebeurtenis 178: melden dat een ingest zonder fouten klaar is. Staat standaard uit
            # (het is er één per kaart); zet notify_on_ready of notify_kanalen aan om hem te krijgen.
            if not self.settings.get("notify_on_ready") and not self._kanaal_gekozen("gereed"):
                return
            doelen = resultaat.get("destinations") or []
            uitkomst = melder.meld_gereed(
                kaart=str(resultaat.get("card_id") or ""),
                productie=str(resultaat.get("shoot") or ""),
                bestanden=int(resultaat.get("file_count") or 0),
                omvang_bytes=int(resultaat.get("bytes") or 0),
                waar=str(doelen[0]) if doelen else "")
        self._meld_uitkomst(uitkomst)

    def _meld_volle_schijven(self, payload: dict) -> None:
        """Gebeurtenis 179: waarschuw als een bestemming bijna vol zit."""
        melder = self._melder()
        if not melder.heeft_kanaal():
            return
        drempel = int(self.settings.get("low_space_percent") or 10)
        for item in payload.get("space_prognosis", []):
            vrij = item.get("free_bytes")
            totaal = item.get("total_bytes")
            if not vrij or not totaal:
                continue
            if vrij / totaal * 100 >= drempel:
                continue
            try:
                uitkomst = melder.meld_volle_schijf(pad=str(item.get("destination") or ""),
                                                    vrij_bytes=int(vrij), totaal_bytes=int(totaal),
                                                    drempel=drempel)
            except Exception as fout:  # noqa: BLE001 - een melding mag nooit de app laten vallen
                self.status_var.set(f"Melding niet verstuurd: {fout}")
                return
            self._meld_uitkomst(uitkomst)

    def _kanaal_gekozen(self, gebeurtenis_sleutel: str) -> bool:
        """Of er voor deze gebeurtenis met zoveel woorden een kanaal is gekozen."""
        from applicatie.notifications import kanaalkeuze

        return bool(kanaalkeuze(self.settings).get(gebeurtenis_sleutel))

    def _meld_mislukte_controle(self, payload: dict) -> None:
        if not self.settings.get("notify_on_failure"):
            return
        melder = self._melder()
        if not melder.heeft_kanaal():
            return
        details = (f"Ontbreekt: {len(payload.get('missing_files') or [])}, "
                   f"gewijzigd: {len(payload.get('modified_files') or [])}, "
                   f"extra: {len(payload.get('extra_files') or [])}.")
        uitkomst = melder.meld_mislukte_controle(
            kaart=str(payload.get("card_id") or "onbekend"),
            productie=str(payload.get("shoot") or "onbekend"), details=details)
        self._meld_uitkomst(uitkomst)

    def weekoverzicht(self, dagen: int = 7) -> dict:
        """Het weekoverzicht uit de geschiedenis, met de mislukte uploads erbij."""
        uploads: list[dict] = []
        if self.queue is not None:
            try:
                uploads = list(self.queue.jobs())
            except Exception:
                uploads = []
        return week_samenvatting(dagen=dagen, uploads=uploads)

    def _maak_afleverbewijs(self):
        if not self.last_ingest:
            self._show_warning("Er is nog geen ingest om een afleverbewijs van te maken.")
            return
        if self._bewijs_map() is None:
            self._show_warning("Vul bij Instellingen een map in waar het bewijs moet komen te staan.")
            return
        try:
            uitkomst = self._schrijf_bewijs(self.last_ingest)
        except Exception as fout:
            self._show_warning(f"Het afleverbewijs kon niet worden gemaakt: {fout}")
            return
        if uitkomst is None:
            self._show_warning("Geen map gevonden voor het afleverbewijs.")
            return
        self._toon_bewijspaden(uitkomst)
        self.status_var.set("Afleverbewijs en hashlijst gemaakt")
        self.status_label.configure(bg=COLORS["success_pale"], fg=COLORS["success"])

    def _toggle_pauze(self):
        if self.pause_event.is_set():
            self.pause_event.clear()
            self.pauze_button.configure(text="Pauzeren")
            self.status_var.set("Ingest hervat")
        else:
            self.pause_event.set()
            self.pauze_button.configure(text="Doorgaan")
            self.status_var.set("Ingest gepauzeerd — de tussenstand blijft bewaard")

    def _stop_ingest(self):
        if not self.busy:
            return
        self.cancel_event.set()
        self.pause_event.clear()
        self.pauze_button.configure(text="Pauzeren")
        self.status_var.set("Stoppen… de tussenstand blijft bewaard om verder te gaan")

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
        self._lopend += 1
        self.busy = True
        self.job_type = job_type
        self.status_var.set("Bezig met kopiëren en controleren…" if job_type == "ingest" else "Bezig met de taak…")
        self.status_label.configure(bg=COLORS["accent_pale"], fg=COLORS["accent_dark"])
        self._apply_busy_state()

        def work():
            try:
                self.jobs.put((job_type, "ok", operation()))
            except Exception as exc:  # surfaced in the dashboard, never lost in a worker thread
                self.jobs.put((job_type, "error", f"{type(exc).__name__}: {exc}"))

        threading.Thread(target=work, daemon=True).start()

    def _apply_busy_state(self):
        if self.current_view == "ingest" and hasattr(self, "ingest_button"):
            self.ingest_button.configure(state="disabled" if self.busy else "normal")
            self.ruimte_button.configure(state="disabled" if self.busy else "normal")
            bezig_met_ingest = self.busy and getattr(self, "job_type", "") == "ingest"
            self.pauze_button.configure(state="normal" if bezig_met_ingest else "disabled")
            self.stop_button.configure(state="normal" if bezig_met_ingest else "disabled")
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
        self._update_tellers()
        if not self.test_mode:
            self.root.after(120, self._drain_jobs)

    def _update_tellers(self) -> None:
        """Toon de tellers van de lopende ingest: bestanden, omvang, tempo en tijd."""
        if not (self.busy and getattr(self, "job_type", "") == "ingest"):
            return
        stand = getattr(self, "_voortgang", None) or {}
        houder = getattr(self, "ingest_status_label", None)
        if houder is None or not stand:
            return
        regel = (f"{stand.get('files_done', 0)}/{stand.get('files_total', 0)} bestanden · "
                 f"{_grootte(stand.get('bytes_done', 0))} van {_grootte(stand.get('bytes_total', 0))} · "
                 f"{stand.get('mbps', 0):.1f} MB/s · {stand.get('seconds', 0):.0f}s")
        if stand.get("errors"):
            regel += f" · {stand['errors']} leesfout(en)"
        houder.configure(text=regel)

    def pump_jobs(self) -> int:
        """Verwerk elke afgeronde taak; geeft terug hoeveel er zijn verwerkt."""
        handled = 0
        while True:
            try:
                job_type, kind, payload = self.jobs.get_nowait()
            except queue.Empty:
                return handled
            self._lopend = max(0, self._lopend - 1)
            self.busy = self._lopend > 0
            handled += 1
            self._apply_result(kind, payload, job_type)

    def _apply_result(self, kind: str, payload, job_type: str):
        if job_type == "ingest":
            self._koffer_afgerond(kind, payload)
        if kind == "error":
            self.status_var.set("Taak niet voltooid")
            self.status_label.configure(bg=COLORS["danger_pale"], fg=COLORS["danger"])
            message = f"FOUT\n{payload}\n\nEr is geen succesvolle verificatie gemeld. Controleer de doelmappen voordat je verdergaat."
            if job_type == "ingest":
                self.ingest_result_text = message
            else:
                self.verify_result_text = message
        elif job_type == "ingest":
            manifest = payload["manifest"]
            paths = "\n".join(f"• {path}/WERDENS_MEDIA_SHA256.json" for path in payload["destinations"])
            extra = []
            if payload.get("skipped_files"):
                extra.append(f"Overgeslagen: {len(payload['skipped_files'])} systeembestand(en) of thumbnails")
            if payload.get("failed_files"):
                extra.append("Niet leesbaar:\n" + "\n".join(
                    f"• {item['path']} — {item['reason']}" for item in payload["failed_files"]))
            if payload.get("resumed_files"):
                extra.append(f"Verdergegaan met {payload['resumed_files']} bestand(en) uit een eerdere poging")
            if payload.get("throughput_mbps"):
                extra.append(f"Doorvoer: {payload['throughput_mbps']} MB/s")
            extra.extend(f"Let op: {melding}" for melding in payload.get("warnings", []))
            staart = ("\n\n" + "\n".join(extra)) if extra else ""
            self.ingest_result_text = (
                f"INGEST GECONTROLEERD · {payload['status'].upper()}\n"
                f"Kaart: {payload['card_id']}  |  Productie: {payload['shoot']}\n"
                f"Bestanden: {payload['file_count']}  |  Bestemmingen: {manifest['verified_destinations']}\n"
                f"Manifesten:\n{paths}{staart}\n\nDe bronkaart is niet gewijzigd. Bewaar haar tot een extra kopie is gecontroleerd."
            )
            self.status_var.set(f"Ingest gecontroleerd · {payload['file_count']} bestanden")
            self.status_label.configure(bg=COLORS["success_pale"], fg=COLORS["success"])
            self.last_ingest = payload
            self._queue_after_ingest(payload)
            self._schrijf_bewijs_indien_gevraagd(payload)
            self._verwerk_geschiedenis(payload)
        elif job_type == "ruimte":
            regels = "\n".join(
                f"• {item['destination']} — vrij {_grootte(item['free_bytes'])}"
                + (f", {item['used_percent']}% van de schijf nodig" if item.get("used_percent") is not None else "")
                + (f" (fout: {item['error']})" if item.get("error") else "")
                for item in payload.get("space_prognosis", []))
            self.ingest_result_text = (
                f"RUIMTEPROGNOSE · {'PAST' if payload['status'] == 'past' else 'NIET VOLDOENDE RUIMTE'}\n"
                f"Bestanden: {payload['files']}  |  Nodig: {_grootte(payload['needed_bytes'])}\n"
                f"{regels}\n"
                f"{'Eerst vol: ' + payload['first_to_fill'] if payload.get('first_to_fill') else ''}\n\n"
                "Deze controle kijkt alleen; er is niets gekopieerd."
            )
            self._meld_volle_schijven(payload)
            if payload["status"] == "past":
                self.status_var.set("De kaart past op beide bestemmingen")
                self.status_label.configure(bg=COLORS["success_pale"], fg=COLORS["success"])
            else:
                self.status_var.set("Onvoldoende ruimte op een bestemming")
                self.status_label.configure(bg=COLORS["warning_pale"], fg=COLORS["warning"])
        elif job_type == "upload":
            rapport = payload.get("report", payload)
            melding = self._upload_melding(rapport)
            self.last_report = rapport
            self.upload_result_text = melding
            if payload.get("queued"):
                self.ingest_result_text += "\n\nUpload: " + melding
            self.status_var.set("Upload bijgewerkt")
            self.status_label.configure(bg=COLORS["success_pale"], fg=COLORS["success"])
            self._refresh_onedrive_view()
        elif job_type == "verify" and payload.get("status") == "verified":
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
                details.extend(f"{label}: {name}" for name in payload.get(key, []))
            self.verify_result_text = (
                f"CONTROLE NIET GESLAAGD · {len(payload.get('mismatches', []))} "
                f"{'afwijking' if len(payload.get('mismatches', [])) == 1 else 'afwijkingen'}"
                f" · {len(payload.get('extra_files', []))} "
                f"{'extra bestand' if len(payload.get('extra_files', [])) == 1 else 'extra bestanden'}\n"
                + ("\n".join(details) or f"Onbekende uitkomst: {payload!r}")
            )
            self.status_var.set("Afwijkingen gevonden — controleer de kopie")
            self.status_label.configure(bg=COLORS["warning_pale"], fg=COLORS["warning"])
            self._meld_mislukte_controle(payload)
        self._apply_busy_state()
        if self.current_view == "ingest" and hasattr(self, "ingest_result"):
            self._set_box_text(self.ingest_result, self.ingest_result_text)
        if self.current_view == "verify" and hasattr(self, "verify_result"):
            self._set_box_text(self.verify_result, self.verify_result_text)

    def _upload_melding(self, rapport: dict) -> str:
        if not rapport.get("configured"):
            return ("Geen OneDrive-map ingesteld. De taken blijven in de wachtrij staan; "
                    "stel de map in bij Instellingen.")
        if not rapport.get("online"):
            return (f"Geen internet. {rapport['waiting']} taak/taken wachten; er is geen poging verbruikt.")
        melding = (f"Geüpload: {rapport['uploaded']} · mislukt: {rapport['failed']} · "
                   f"nog in wachtrij: {rapport['waiting']}")
        if rapport.get("errors"):
            melding += "\n" + "\n".join(f"• {fout}" for fout in rapport["errors"][:5])
        return melding

    def _queue_after_ingest(self, payload: dict):
        """Zet een geslaagde ingest in de uploadwachtrij als dat zo is ingesteld.

        Er gaat één kopie naar de cloud: beide SSD-kopieën zijn identiek, en van
        de tweede kopie zou alleen maar extra cloudruimte worden gebruikt.
        """
        if self.queue is None or not can(self.session["role"], "onedrive.upload"):
            return
        if not self.upload_after_var.get():
            self.ingest_result_text += "\n\nUpload: overgeslagen (automatisch uploaden staat uit)."
            return
        queue = self._sync_queue()
        primair = payload["destinations"][0]

        def werk():
            try:
                queue.add(primair, card_id=payload["card_id"], shoot=payload["shoot"])
            except UploadError as fout:
                return {"queued": [], "report": {"configured": True, "online": True, "uploaded": 0,
                                                 "failed": 0, "waiting": 0, "errors": [str(fout)]}}
            return {"queued": [primair], "report": queue.run_pending()}

        self._launch_job(werk, job_type="upload")

    def run_job_sync(self, operation, *, job_type: str):
        """Voer één taak direct uit en toon de uitkomst (voor test en schermafdruk)."""
        self.job_type = job_type
        try:
            kind, payload = "ok", operation()
        except Exception as exc:
            kind, payload = "error", f"{type(exc).__name__}: {exc}"
        self.busy = False
        self._apply_result(kind, payload, job_type)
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

    # ---------- OneDrive ----------

    def _onedrive_root(self):
        return self.settings.resolved_onedrive_root() if self.settings else None

    def _sync_queue(self):
        """Koppel de wachtrij aan de huidige instellingen."""
        if self.queue is None or self.settings is None:
            return self.queue
        root = self._onedrive_root()
        self.queue.onedrive_root = root
        self.queue.remote_folder = self.settings.get("remote_folder")
        self.queue.remote_template = self.settings.get("remote_template") or "{productie}/{kaart}"
        self.queue.max_attempts = int(self.settings.get("max_attempts"))
        return self.queue

    def _render_onedrive(self):
        self._section("OneDrive", "Uploads gaan naar de map die de OneDrive-app op deze pc synchroniseert. "
                                  "Zonder internet blijft de taak staan en verbruikt hij geen poging.")
        status = self._card(self.page, padx=22, pady=18)
        status.pack(fill="x", padx=38, pady=(0, 12))
        root = self._onedrive_root()
        self.onedrive_status = tk.Label(status, text="", bg=COLORS["surface"], fg=COLORS["text"],
                                        font=("Segoe UI", 10, "bold"), anchor="w", justify="left")
        self.onedrive_status.pack(anchor="w")
        tk.Label(status, text=(f"Map: {root}" if root else
                               "Geen OneDrive-map gevonden. Installeer en meld de OneDrive-app aan, "
                               "of stel de map in bij Instellingen."),
                 bg=COLORS["surface"], fg=COLORS["muted"], font=("Segoe UI", 9),
                 wraplength=620, justify="left").pack(anchor="w", pady=(6, 0))
        acties = tk.Frame(status, bg=COLORS["surface"])
        acties.pack(anchor="w", pady=(14, 0))
        self._primary_button(acties, "Nu uploaden", self._upload_now).pack(side="left")
        self._secondary_button(acties, "Opnieuw proberen", self._retry_upload).pack(side="left", padx=(8, 0))
        self._secondary_button(acties, "Map in wachtrij zetten…", self._add_to_queue).pack(side="left", padx=(8, 0))
        self._secondary_button(acties, "Map openen", self._open_onedrive_folder).pack(side="left", padx=(8, 0))

        lijst = self._card(self.page, padx=22, pady=18)
        lijst.pack(fill="x", padx=38, pady=(0, 12))
        tk.Label(lijst, text="WACHTRIJ", bg=COLORS["surface"], fg=COLORS["accent_dark"],
                 font=("Segoe UI", 8, "bold")).pack(anchor="w")
        self.queue_box = tk.Text(lijst, height=9, bg=COLORS["surface"], fg=COLORS["text"],
                                 relief="solid", bd=1, padx=12, pady=10,
                                 font=("DejaVu Sans Mono", 9), wrap="none")
        self.queue_box.pack(fill="x", pady=(8, 0))
        self._refresh_onedrive_view()

    @staticmethod
    def _wachtijd(moment: str) -> str:
        """Hoe lang staat deze uploadtaak al te wachten? Oudste taken gaan voor."""
        if not moment:
            return "?"
        try:
            geplaatst = datetime.fromisoformat(str(moment))
        except ValueError:
            return "?"
        if geplaatst.tzinfo is None:
            geplaatst = geplaatst.replace(tzinfo=timezone.utc)
        minuten = max(0.0, (datetime.now(timezone.utc) - geplaatst).total_seconds() / 60)
        if minuten < 60:
            return f"{minuten:.0f}m"
        if minuten < 60 * 24:
            return f"{minuten / 60:.0f}u"
        return f"{minuten / 60 / 24:.0f}d"

    def _refresh_onedrive_view(self):
        if not hasattr(self, "queue_box"):
            return
        queue = self._sync_queue()
        if queue is None:
            tekst = "Geen wachtrij beschikbaar."
        else:
            jobs = sorted(queue.jobs(), key=lambda job: str(job.get("added_utc", "")))
            regels = [f"{'KAART':<14}{'PRODUCTIE':<20}{'STATUS':<12}{'POGINGEN':<9}{'WACHT':<8}LAATSTE MELDING"]
            for job in jobs:
                pogingen = f"{job['attempts']}/{queue.max_attempts}"
                regels.append(f"{job['card_id'][:13]:<14}{job['shoot'][:19]:<20}"
                              f"{job['status']:<12}{pogingen:<9}"
                              f"{self._wachtijd(job.get('added_utc', '')):<8}{job['last_error'][:34]}")
            if not jobs:
                regels.append("(nog geen uploads in de wachtrij)")
            tekst = "\n".join(regels)
        self._set_box_text(self.queue_box, tekst)
        if hasattr(self, "onedrive_status"):
            self.onedrive_status.configure(text=self._onedrive_summary())

    def _onedrive_summary(self) -> str:
        root = self._onedrive_root()
        if root is None:
            return "OneDrive is niet ingesteld"
        try:
            queue = self._sync_queue()
            wachtend = len(queue.pending()) if queue else 0
        except Exception:
            wachtend = 0
        return (f"OneDrive-map gevonden · {wachtend} taak/taken in de wachtrij · "
                f"upload na een ingest: {'aan' if self.settings.get('auto_upload') else 'uit'}")

    def _upload_now(self):
        if not can(self.session["role"], "onedrive.upload"):
            self._show_warning("Je rol mag niet uploaden.")
            return
        queue = self._sync_queue()
        if queue is None:
            self._show_warning("Er is nog geen uploadwachtrij.")
            return
        if self._onedrive_root() is None:
            self._show_warning("Geen OneDrive-map gevonden. Stel die eerst in bij Instellingen.")
            return
        self._launch_job(lambda: queue.run_pending(), job_type="upload")

    def _retry_upload(self):
        queue = self._sync_queue()
        if queue is None:
            return
        mislukt = [job for job in queue.jobs() if job["status"] == STATUS_MISLUKT]
        if not mislukt:
            self._show_warning("Er zijn geen mislukte uploads om opnieuw te proberen.")
            return
        for job in mislukt:
            queue.reset(job["id"])
        self._refresh_onedrive_view()
        self._launch_job(lambda: queue.run_pending(), job_type="upload")

    def _add_to_queue(self):
        queue = self._sync_queue()
        if queue is None:
            self._show_warning("Er is nog geen uploadwachtrij.")
            return
        map_pad = filedialog.askdirectory(title="Kies de gecontroleerde kopie (met WERDENS_MEDIA_SHA256.json)")
        if not map_pad:
            return
        from tkinter import simpledialog

        kaart = simpledialog.askstring("Kaart-ID", "Kaart-ID voor deze map:", parent=self.root)
        if not kaart:
            return
        productie = simpledialog.askstring("Productie", "Productie of draaidag:", parent=self.root)
        if not productie:
            return
        try:
            queue.add(map_pad, card_id=kaart.strip(), shoot=productie.strip())
        except UploadError as fout:
            self._show_warning(str(fout))
            return
        self.status_var.set("Map in de uploadwachtrij gezet")
        self.status_label.configure(bg=COLORS["success_pale"], fg=COLORS["success"])
        self._refresh_onedrive_view()

    def _open_onedrive_folder(self):
        root = self._onedrive_root()
        if root is None:
            self._show_warning("Geen OneDrive-map gevonden.")
            return
        pad = root / str(self.settings.get("remote_folder"))
        pad.mkdir(parents=True, exist_ok=True)
        try:
            if os.name == "nt":
                os.startfile(str(pad))
            else:
                subprocess.Popen(["xdg-open", str(pad)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        except OSError as fout:
            self._show_warning(f"Kon de map niet openen: {fout}")

    # ---------- instellingen ----------

    def _render_settings(self):
        self._section("Instellingen", "Deze instellingen gelden voor deze machine en worden naast de accounts bewaard.")
        kaart = self._card(self.page, padx=22, pady=20)
        kaart.pack(fill="x", padx=38, pady=(0, 12))

        tk.Label(kaart, text="OneDrive-map", bg=COLORS["surface"], fg=COLORS["text"],
                 font=("Segoe UI", 9, "bold")).pack(anchor="w", pady=(0, 6))
        rij = tk.Frame(kaart, bg=COLORS["surface"])
        rij.pack(fill="x")
        self.instelling_vars = {
            "onedrive_root": tk.StringVar(master=self.root, value=str(self.settings.get("onedrive_root"))),
            "remote_folder": tk.StringVar(master=self.root, value=str(self.settings.get("remote_folder"))),
            "remote_template": tk.StringVar(master=self.root,
                                            value=str(self.settings.get("remote_template"))),
            "max_attempts": tk.IntVar(master=self.root, value=int(self.settings.get("max_attempts"))),
            "check_interval_seconds": tk.IntVar(master=self.root,
                                                value=int(self.settings.get("check_interval_seconds"))),
            "file_delay_seconds": tk.IntVar(master=self.root,
                                            value=int(self.settings.get("file_delay_seconds"))),
            "max_megabytes_per_second": tk.IntVar(
                master=self.root, value=int(self.settings.get("max_megabytes_per_second"))),
            "streams": tk.IntVar(master=self.root, value=int(self.settings.get("streams"))),
            "buffer_mb": tk.IntVar(
                master=self.root, value=int(int(self.settings.get("buffer_bytes")) / 1024 / 1024)),
            "file_order": tk.StringVar(master=self.root, value=str(self.settings.get("file_order"))),
            "temperature_limit": tk.IntVar(master=self.root,
                                           value=int(self.settings.get("temperature_limit"))),
            "delivery_folder": tk.StringVar(master=self.root,
                                            value=str(self.settings.get("delivery_folder"))),
            "delivery_to": tk.StringVar(master=self.root, value=str(self.settings.get("delivery_to"))),
            "notify_method": tk.StringVar(master=self.root, value=str(self.settings.get("notify_method"))),
            "notify_webhook_url": tk.StringVar(master=self.root,
                                               value=str(self.settings.get("notify_webhook_url"))),
            "notify_sms_apikey": tk.StringVar(master=self.root,
                                              value=str(self.settings.get("notify_sms_apikey"))),
            "notify_sms_sender": tk.StringVar(master=self.root,
                                              value=str(self.settings.get("notify_sms_sender"))),
            "notify_sms_to": tk.StringVar(master=self.root,
                                          value=str(self.settings.get("notify_sms_to"))),
            "notify_smtp_server": tk.StringVar(master=self.root,
                                               value=str(self.settings.get("notify_smtp_server"))),
            "notify_smtp_port": tk.IntVar(master=self.root,
                                          value=int(self.settings.get("notify_smtp_port"))),
            "notify_smtp_user": tk.StringVar(master=self.root,
                                             value=str(self.settings.get("notify_smtp_user"))),
            "notify_smtp_password": tk.StringVar(
                master=self.root, value=str(self.settings.get("notify_smtp_password"))),
            "notify_smtp_from": tk.StringVar(master=self.root,
                                             value=str(self.settings.get("notify_smtp_from"))),
            "notify_smtp_to": tk.StringVar(master=self.root,
                                           value=str(self.settings.get("notify_smtp_to"))),
            "notify_slack_webhook_url": tk.StringVar(
                master=self.root, value=str(self.settings.get("notify_slack_webhook_url"))),
            "notify_teams_webhook_url": tk.StringVar(
                master=self.root, value=str(self.settings.get("notify_teams_webhook_url"))),
            "notify_telegram_token": tk.StringVar(
                master=self.root, value=str(self.settings.get("notify_telegram_token"))),
            "notify_telegram_chat": tk.StringVar(
                master=self.root, value=str(self.settings.get("notify_telegram_chat"))),
            "notify_rss_pad": tk.StringVar(master=self.root,
                                           value=str(self.settings.get("notify_rss_pad"))),
            "notify_lampje_poort": tk.StringVar(
                master=self.root, value=str(self.settings.get("notify_lampje_poort"))),
            "notify_kanalen": tk.StringVar(master=self.root,
                                           value=str(self.settings.get("notify_kanalen"))),
            "low_space_percent": tk.IntVar(master=self.root,
                                           value=int(self.settings.get("low_space_percent"))),
            "inactivity_minutes": tk.IntVar(
                master=self.root, value=int(self.settings.get("inactivity_minutes"))),
            "koffer_status_pad": tk.StringVar(
                master=self.root, value=str(self.settings.get("koffer_status_pad"))),
            "koffer_publiceer_doel": tk.StringVar(
                master=self.root, value=str(self.settings.get("koffer_publiceer_doel"))),
            "koffer_poort": tk.IntVar(
                master=self.root, value=int(self.settings.get("koffer_poort") or STANDAARD_POORT)),
            "koffer_meld_adres": tk.StringVar(
                master=self.root, value=str(self.settings.get("koffer_meld_adres"))),
            "koffer_meld_sleutel": tk.StringVar(
                master=self.root, value=str(self.settings.get("koffer_meld_sleutel"))),
            "koffer_meldpunt_pad": tk.StringVar(
                master=self.root, value=str(self.settings.get("koffer_meldpunt_pad"))),
            "koffer_meldpunt_poort": tk.IntVar(
                master=self.root, value=int(self.settings.get("koffer_meldpunt_poort") or MELDPUNT_POORT)),
            "koffers": tk.StringVar(master=self.root, value=str(self.settings.get("koffers"))),
            "locatie_naam": tk.StringVar(master=self.root,
                                         value=str(self.settings.get("locatie_naam"))),
            "locatie_adres": tk.StringVar(master=self.root,
                                          value=str(self.settings.get("locatie_adres"))),
            "locatie_lat": tk.StringVar(master=self.root, value=str(self.settings.get("locatie_lat"))),
            "locatie_lon": tk.StringVar(master=self.root, value=str(self.settings.get("locatie_lon"))),
        }
        tk.Entry(rij, textvariable=self.instelling_vars["onedrive_root"], relief="solid", bd=1,
                 bg=COLORS["surface"], fg=COLORS["text"], font=("Segoe UI", 9)).pack(
            side="left", fill="x", expand=True, ipady=7, padx=(0, 8))
        self._secondary_button(rij, "Bladeren…", self._kies_onedrive_map).pack(side="left")
        self._secondary_button(rij, "Automatisch zoeken", self._zoek_onedrive_map).pack(side="left", padx=(8, 0))
        self._text_row(kaart, "Mapnaam in de cloud", self.instelling_vars["remote_folder"])
        self._text_row(kaart, "Padsjabloon in de cloud", self.instelling_vars["remote_template"])
        tk.Label(kaart, text=("Beschikbaar in het sjabloon: {klant}, {productie}, {kaart}, {datum}, "
                              "{jaar} en {maand}. Bijvoorbeeld: {klant}/{jaar}/{productie}."),
                 bg=COLORS["surface"], fg=COLORS["muted"], font=("Segoe UI", 8, "italic"),
                 wraplength=620, justify="left").pack(anchor="w", pady=(2, 0))

        self.instelling_checks = {
            "auto_upload": tk.BooleanVar(master=self.root, value=bool(self.settings.get("auto_upload"))),
            "require_ingest_confirmation": tk.BooleanVar(
                master=self.root, value=bool(self.settings.get("require_ingest_confirmation"))),
            "upload_only_when_online": tk.BooleanVar(
                master=self.root, value=bool(self.settings.get("upload_only_when_online"))),
            "skip_system_files": tk.BooleanVar(
                master=self.root, value=bool(self.settings.get("skip_system_files"))),
            "resume_incomplete": tk.BooleanVar(
                master=self.root, value=bool(self.settings.get("resume_incomplete"))),
            "check_drive_health": tk.BooleanVar(
                master=self.root, value=bool(self.settings.get("check_drive_health"))),
            "write_delivery_report": tk.BooleanVar(
                master=self.root, value=bool(self.settings.get("write_delivery_report"))),
            "delivery_screenshot": tk.BooleanVar(
                master=self.root, value=bool(self.settings.get("delivery_screenshot"))),
            "notify_on_failure": tk.BooleanVar(
                master=self.root, value=bool(self.settings.get("notify_on_failure"))),
            "notify_on_signin": tk.BooleanVar(
                master=self.root, value=bool(self.settings.get("notify_on_signin"))),
            "notify_on_ready": tk.BooleanVar(
                master=self.root, value=bool(self.settings.get("notify_on_ready"))),
            "notify_on_denied": tk.BooleanVar(
                master=self.root, value=bool(self.settings.get("notify_on_denied"))),
        }
        for sleutel, tekst in (("auto_upload", "Na een geslaagde ingest automatisch uploaden naar OneDrive"),
                               ("require_ingest_confirmation", "Bij elke ingest een bevestiging vragen"),
                               ("upload_only_when_online", "Alleen uploaden als er internet is"),
                               ("skip_system_files", "Systeembestanden, thumbnails en tijdelijke bestanden overslaan"),
                               ("check_drive_health", "Bestemmingsschijven controleren en tijdens de ingest op temperatuur volgen"),
                               ("write_delivery_report", "Na elke ingest automatisch een afleverbewijs (PDF) en hashlijst (CSV) maken"),
                               ("delivery_screenshot", "De schermafdruk van het resultaat in het afleverbewijs zetten"),
                               ("notify_on_failure", "Melden wanneer een controle of ingest mislukt"),
                               ("notify_on_signin", "Melden bij elke geslaagde aanmelding"),
                               ("notify_on_denied", "Melden wanneer iemand iets probeert dat zijn rol niet mag"),
                               ("notify_on_ready", "Ook melden als een ingest zonder fouten klaar is (één per kaart)"),
                               ("resume_incomplete", "Na een onderbreking verdergaan waar de ingest gebleven was")):
            tk.Checkbutton(kaart, text=tekst, variable=self.instelling_checks[sleutel],
                           bg=COLORS["surface"], activebackground=COLORS["surface"], fg=COLORS["text"],
                           selectcolor=COLORS["surface"], font=("Segoe UI", 9), anchor="w").pack(
                fill="x", pady=(10, 0))

        nummers = tk.Frame(kaart, bg=COLORS["surface"])
        nummers.pack(fill="x", pady=(14, 0))
        tk.Label(nummers, text="Pogingen per upload", bg=COLORS["surface"], fg=COLORS["text"],
                 font=("Segoe UI", 9, "bold")).pack(side="left")
        tk.Spinbox(nummers, from_=1, to=10, width=4, textvariable=self.instelling_vars["max_attempts"],
                   relief="solid", bd=1, font=("Segoe UI", 9)).pack(side="left", padx=(8, 16))
        tk.Label(nummers, text="Controle-interval (s)", bg=COLORS["surface"], fg=COLORS["text"],
                 font=("Segoe UI", 9, "bold")).pack(side="left")
        tk.Spinbox(nummers, from_=15, to=3600, width=6, textvariable=self.instelling_vars["check_interval_seconds"],
                   relief="solid", bd=1, font=("Segoe UI", 9)).pack(side="left", padx=(8, 0))

        tempo = tk.Frame(kaart, bg=COLORS["surface"])
        tempo.pack(fill="x", pady=(14, 0))
        tk.Label(tempo, text="Rust tussen bestanden (s)", bg=COLORS["surface"], fg=COLORS["text"],
                 font=("Segoe UI", 9, "bold")).pack(side="left")
        tk.Spinbox(tempo, from_=0, to=60, width=4, textvariable=self.instelling_vars["file_delay_seconds"],
                   relief="solid", bd=1, font=("Segoe UI", 9)).pack(side="left", padx=(8, 16))
        tk.Label(tempo, text="Plafond (MB/s, 0 = vrij)", bg=COLORS["surface"],
                 fg=COLORS["text"], font=("Segoe UI", 9, "bold")).pack(side="left")
        tk.Spinbox(tempo, from_=0, to=20000, width=6,
                   textvariable=self.instelling_vars["max_megabytes_per_second"],
                   relief="solid", bd=1, font=("Segoe UI", 9)).pack(side="left", padx=(8, 0))

        stromen = tk.Frame(kaart, bg=COLORS["surface"])
        stromen.pack(fill="x", pady=(14, 0))
        tk.Label(stromen, text="Bestanden tegelijk", bg=COLORS["surface"], fg=COLORS["text"],
                 font=("Segoe UI", 9, "bold")).pack(side="left")
        tk.Spinbox(stromen, from_=1, to=8, width=4, textvariable=self.instelling_vars["streams"],
                   relief="solid", bd=1, font=("Segoe UI", 9)).pack(side="left", padx=(8, 16))
        tk.Label(stromen, text="Buffer (MB, 0 = zelf)", bg=COLORS["surface"],
                 fg=COLORS["text"], font=("Segoe UI", 9, "bold")).pack(side="left")
        tk.Spinbox(stromen, from_=0, to=64, width=4, textvariable=self.instelling_vars["buffer_mb"],
                   relief="solid", bd=1, font=("Segoe UI", 9)).pack(side="left", padx=(8, 16))
        tk.Label(stromen, text="Volgorde", bg=COLORS["surface"], fg=COLORS["text"],
                 font=("Segoe UI", 9, "bold")).pack(side="left")
        tk.OptionMenu(stromen, self.instelling_vars["file_order"],
                      "klein-eerst", "groot-eerst", "map").pack(side="left", padx=(8, 0))

        warm = tk.Frame(kaart, bg=COLORS["surface"])
        warm.pack(fill="x", pady=(14, 0))
        tk.Label(warm, text="Waarschuwen vanaf schijftemperatuur (°C)", bg=COLORS["surface"],
                 fg=COLORS["text"], font=("Segoe UI", 9, "bold")).pack(side="left")
        tk.Spinbox(warm, from_=30, to=80, width=4, textvariable=self.instelling_vars["temperature_limit"],
                   relief="solid", bd=1, font=("Segoe UI", 9)).pack(side="left", padx=(8, 0))

        self._text_row(kaart, "Map voor afleverbewijs en hashlijst", self.instelling_vars["delivery_folder"],
                       )
        self._text_row(kaart, "Naam ontvanger op het bewijs", self.instelling_vars["delivery_to"],
                       )

        meldingen = tk.Frame(kaart, bg=COLORS["surface"])
        meldingen.pack(fill="x", pady=(14, 0))
        tk.Label(meldingen, text="Melden bij een mislukte controle", bg=COLORS["surface"],
                 fg=COLORS["text"], font=("Segoe UI", 9, "bold")).pack(side="left")
        from applicatie.notifications import KANAAL_SLEUTELS

        tk.OptionMenu(meldingen, self.instelling_vars["notify_method"],
                      "uit", *sorted(KANAAL_SLEUTELS)).pack(side="left", padx=(8, 12))
        tk.Label(meldingen, text="Webhook-adres", bg=COLORS["surface"], fg=COLORS["text"],
                 font=("Segoe UI", 9, "bold")).pack(side="left")
        tk.Entry(meldingen, textvariable=self.instelling_vars["notify_webhook_url"], width=40,
                 relief="solid", bd=1, bg=COLORS["surface"], fg=COLORS["text"],
                 font=("Segoe UI", 9)).pack(side="left", padx=(8, 0))
        sms = tk.Frame(kaart, bg=COLORS["surface"])
        sms.pack(fill="x", pady=(10, 0))
        tk.Label(sms, text="CheapConnect-sleutel", bg=COLORS["surface"], fg=COLORS["text"],
                 font=("Segoe UI", 9, "bold")).pack(side="left")
        tk.Entry(sms, textvariable=self.instelling_vars["notify_sms_apikey"], width=18, show="•",
                 relief="solid", bd=1, bg=COLORS["surface"], fg=COLORS["text"],
                 font=("Segoe UI", 9)).pack(side="left", padx=(8, 12))
        tk.Label(sms, text="Afzender", bg=COLORS["surface"], fg=COLORS["text"],
                 font=("Segoe UI", 9, "bold")).pack(side="left")
        tk.Entry(sms, textvariable=self.instelling_vars["notify_sms_sender"], width=12,
                 relief="solid", bd=1, bg=COLORS["surface"], fg=COLORS["text"],
                 font=("Segoe UI", 9)).pack(side="left", padx=(8, 12))
        tk.Label(sms, text="Mobiel nummer", bg=COLORS["surface"], fg=COLORS["text"],
                 font=("Segoe UI", 9, "bold")).pack(side="left")
        tk.Entry(sms, textvariable=self.instelling_vars["notify_sms_to"], width=14,
                 relief="solid", bd=1, bg=COLORS["surface"], fg=COLORS["text"],
                 font=("Segoe UI", 9)).pack(side="left", padx=(8, 0))

        kanalen = tk.Frame(kaart, bg=COLORS["surface"])
        kanalen.pack(fill="x", pady=(14, 0))
        self.kanalen_kader = kanalen  # zodat de schermafdrukronde dit blok in beeld kan zetten
        tk.Label(kanalen, text="Kanaal per gebeurtenis (JSON)", bg=COLORS["surface"],
                 fg=COLORS["text"], font=("Segoe UI", 9, "bold")).pack(side="left")
        tk.Entry(kanalen, textvariable=self.instelling_vars["notify_kanalen"], width=46,
                 relief="solid", bd=1, bg=COLORS["surface"], fg=COLORS["text"],
                 font=("Segoe UI", 9)).pack(side="left", padx=(8, 0))
        tk.Label(kanalen, text="bijv. {\"gereed\": \"push\", \"fout\": \"sms\"}",
                 bg=COLORS["surface"], fg=COLORS["muted"], font=("Segoe UI", 8)).pack(side="left",
                                                                                  padx=(8, 0))

        self._text_row(kaart, "E-mailserver (SMTP)", self.instelling_vars["notify_smtp_server"])
        self._text_row(kaart, "E-mail afzender", self.instelling_vars["notify_smtp_from"])
        self._text_row(kaart, "E-mail ontvanger", self.instelling_vars["notify_smtp_to"])
        self._text_row(kaart, "E-mail gebruikersnaam", self.instelling_vars["notify_smtp_user"])
        self._text_row(kaart, "E-mail wachtwoord", self.instelling_vars["notify_smtp_password"],
                       geheim=True)
        self._text_row(kaart, "Slack webhook-adres",
                       self.instelling_vars["notify_slack_webhook_url"])
        self._text_row(kaart, "Teams webhook-adres",
                       self.instelling_vars["notify_teams_webhook_url"])
        self._text_row(kaart, "Telegram bot-token", self.instelling_vars["notify_telegram_token"],
                       geheim=True)
        self._text_row(kaart, "Telegram chat-id", self.instelling_vars["notify_telegram_chat"])
        self._text_row(kaart, "RSS-feedbestand", self.instelling_vars["notify_rss_pad"])

        grenzen = tk.Frame(kaart, bg=COLORS["surface"])
        grenzen.pack(fill="x", pady=(14, 0))
        tk.Label(grenzen, text="Waarschuwen als een schijf voller is dan (%)", bg=COLORS["surface"],
                 fg=COLORS["text"], font=("Segoe UI", 9, "bold")).pack(side="left")
        tk.Spinbox(grenzen, from_=1, to=50, width=4,
                   textvariable=self.instelling_vars["low_space_percent"], relief="solid", bd=1,
                   font=("Segoe UI", 9)).pack(side="left", padx=(8, 16))
        tk.Label(grenzen, text="Melden bij stilstand na (minuten, 0 = uit)", bg=COLORS["surface"],
                 fg=COLORS["text"], font=("Segoe UI", 9, "bold")).pack(side="left")
        tk.Spinbox(grenzen, from_=0, to=240, width=4,
                   textvariable=self.instelling_vars["inactivity_minutes"], relief="solid", bd=1,
                   font=("Segoe UI", 9)).pack(side="left", padx=(8, 0))

        tk.Label(kaart, text="Meer bestanden tegelijk gaat sneller; klein-eerst zet de kleine bestanden "
                             "eerst klaar, zodat een preview snel compleet is. Bij sms loopt de melding "
                             "via CheapConnect; die sleutel staat alleen in de gegevensmap van deze "
                             "machine.",
                 bg=COLORS["surface"], fg=COLORS["muted"], font=("Segoe UI", 8),
                 wraplength=620, justify="left").pack(anchor="w", pady=(10, 0))
        self._primary_button(kaart, "Instellingen bewaren", self._bewaar_instellingen).pack(anchor="w", pady=(18, 0))
        self.settings_melding = tk.Label(kaart, text="", bg=COLORS["surface"], fg=COLORS["muted"],
                                         font=("Segoe UI", 9), wraplength=620, justify="left")
        self.settings_melding.pack(anchor="w", pady=(10, 0))

        # --- De flightcase: waar de status van deze machine staat en hoe hij naar de studio gaat.
        koffer_kaart = self._card(self.page, padx=22, pady=20)
        koffer_kaart.pack(fill="x", padx=38, pady=(0, 24))
        tk.Label(koffer_kaart, text="Flightcase en meldpunt", bg=COLORS["surface"],
                 fg=COLORS["text"], font=("Segoe UI", 11, "bold")).pack(anchor="w", pady=(0, 6))
        self._text_row(koffer_kaart, "Statusbestand van deze machine",
                       self.instelling_vars["koffer_status_pad"])
        self._text_row(koffer_kaart, "Publiceren naar (share of cloudmap)",
                       self.instelling_vars["koffer_publiceer_doel"])
        koffer_nummers = tk.Frame(koffer_kaart, bg=COLORS["surface"])
        koffer_nummers.pack(fill="x", pady=(14, 0))
        tk.Label(koffer_nummers, text="Poort van de statusdienst", bg=COLORS["surface"],
                 fg=COLORS["text"], font=("Segoe UI", 9, "bold")).pack(side="left")
        tk.Spinbox(koffer_nummers, from_=1, to=65535, width=7,
                   textvariable=self.instelling_vars["koffer_poort"], relief="solid", bd=1,
                   font=("Segoe UI", 9)).pack(side="left", padx=(8, 16))
        tk.Label(koffer_nummers, text="Poort van het meldpunt", bg=COLORS["surface"],
                 fg=COLORS["text"], font=("Segoe UI", 9, "bold")).pack(side="left")
        tk.Spinbox(koffer_nummers, from_=1, to=65535, width=7,
                   textvariable=self.instelling_vars["koffer_meldpunt_poort"], relief="solid", bd=1,
                   font=("Segoe UI", 9)).pack(side="left", padx=(8, 0))
        # De website van het studio-dashboard: hier stuurt deze koffer zijn stand naartoe. Het adres
        # mag kaal zijn (dan vult meld_url het standaardpad /meld en de meldpoort aan) of een
        # volledige url met een eigen pad zijn. Alleen een beheerder mag dit zetten; voor andere
        # rollen staan het adres en de sleutel daarom op alleen-lezen met de regel eronder.
        doel_mag = self._mag_koffer_doel()
        veldstaat = "normal" if doel_mag else "disabled"
        tk.Label(koffer_kaart, text="Website van het studio-dashboard", bg=COLORS["surface"],
                 fg=COLORS["text"], font=("Segoe UI", 11, "bold")).pack(anchor="w", pady=(16, 2))
        tk.Label(koffer_kaart,
                 text=("Hier stuurt deze koffer zijn stand naartoe: de website van het "
                       "studio-dashboard op een eigen adres. Een kaal adres of een adres met poort "
                       "krijgt automatisch het standaardpad /meld en de meldpoort; een volledige url "
                       "met een eigen pad blijft zoals hij is."),
                 bg=COLORS["surface"], fg=COLORS["muted"], font=("Segoe UI", 8),
                 wraplength=620, justify="left").pack(anchor="w", pady=(0, 6))
        self.koffer_meld_adres_entry = self._text_row(
            koffer_kaart, "Website waar deze koffer zijn stand naartoe stuurt",
            self.instelling_vars["koffer_meld_adres"], label_breedte=50, staat=veldstaat)
        self.koffer_meld_sleutel_entry = self._text_row(
            koffer_kaart, "Gedeelde sleutel van het meldpunt (leeg = open)",
            self.instelling_vars["koffer_meld_sleutel"], staat=veldstaat)
        if doel_mag:
            testrij = tk.Frame(koffer_kaart, bg=COLORS["surface"])
            testrij.pack(anchor="w", pady=(6, 0))
            self._secondary_button(testrij, "Verbinding testen",
                                   self._test_koffer_verbinding).pack(side="left")
            self.koffer_verbinding_label = tk.Label(koffer_kaart, text="", bg=COLORS["surface"],
                                                    fg=COLORS["muted"], font=("Segoe UI", 9),
                                                    wraplength=620, justify="left")
            self.koffer_verbinding_label.pack(anchor="w", pady=(6, 0))
        else:
            tk.Label(koffer_kaart, text=KOFFER_DOEL_REGEL, bg=COLORS["surface"],
                     fg=COLORS["warning"], font=("Segoe UI", 9, "bold"),
                     wraplength=620, justify="left").pack(anchor="w", pady=(8, 0))
        self._text_row(koffer_kaart, "Map waarin het meldpunt de standen bewaart",
                       self.instelling_vars["koffer_meldpunt_pad"])
        self._text_row(koffer_kaart, "Andere koffers (naam=adres)",
                       self.instelling_vars["koffers"])
        # Waar deze koffer staat. Twee tekstvelden en twee getallen; de coördinaten mogen leeg
        # blijven, dan is de plaats wel te lezen maar de afstand niet te berekenen — en dat zegt het
        # scherm dan ook met zoveel woorden.
        self._text_row(koffer_kaart, "Locatie van deze koffer (bijvoorbeeld \"Set 2 — Hilversum\")",
                       self.instelling_vars["locatie_naam"])
        self._text_row(koffer_kaart, "Adres van die locatie (vrij veld)",
                       self.instelling_vars["locatie_adres"])
        coordinaten = tk.Frame(koffer_kaart, bg=COLORS["surface"])
        coordinaten.pack(fill="x", pady=(14, 0))
        tk.Label(coordinaten, text="Breedtegraad", bg=COLORS["surface"], fg=COLORS["text"],
                 font=("Segoe UI", 9, "bold")).pack(side="left")
        tk.Entry(coordinaten, textvariable=self.instelling_vars["locatie_lat"], width=14,
                 relief="solid", bd=1, bg=COLORS["surface"], fg=COLORS["text"],
                 font=("Segoe UI", 9)).pack(side="left", padx=(8, 16))
        tk.Label(coordinaten, text="Lengtegraad", bg=COLORS["surface"], fg=COLORS["text"],
                 font=("Segoe UI", 9, "bold")).pack(side="left")
        tk.Entry(coordinaten, textvariable=self.instelling_vars["locatie_lon"], width=14,
                 relief="solid", bd=1, bg=COLORS["surface"], fg=COLORS["text"],
                 font=("Segoe UI", 9)).pack(side="left", padx=(8, 0))
        tk.Label(koffer_kaart,
                 text=("De plaats van deze koffer gaat mee in elk statusbericht. In het dashboard van "
                       "de studio en in Werdens Monitor is dan te zien waar elke koffer staat, hoe "
                       "ver die van de studio is en welke kant op. Laat de coördinaten leeg als je ze "
                       "niet weet: dan blijft de naam wel zichtbaar en wordt de afstand eerlijk niet "
                       "berekend."),
                 bg=COLORS["surface"], fg=COLORS["muted"], font=("Segoe UI", 8),
                 wraplength=620, justify="left").pack(anchor="w", pady=(10, 0))
        tk.Label(koffer_kaart,
                 text=("Een koffer op een vreemd netwerk kan dit dashboard niet bereiken. Zet daarom "
                       "op de machine in de studio het meldpunt aan (scherm Koffers) en vul hier het "
                       "meldadres in: dan stuurt elke koffer zijn stand naar de studio en zie je alle "
                       "koffers op één scherm, met de leeftijd van elk bericht erbij."),
                 bg=COLORS["surface"], fg=COLORS["muted"], font=("Segoe UI", 8),
                 wraplength=620, justify="left").pack(anchor="w", pady=(10, 0))

    def _kies_onedrive_map(self):
        pad = filedialog.askdirectory(title="Kies de OneDrive-map")
        if pad:
            self.instelling_vars["onedrive_root"].set(pad)

    def _zoek_onedrive_map(self):
        from doorgifte.onedrive import detect_onedrive_root

        gevonden = detect_onedrive_root()
        if gevonden is None:
            self.settings_melding.configure(text="Geen OneDrive-map gevonden op deze pc.", fg=COLORS["danger"])
            return
        self.instelling_vars["onedrive_root"].set(str(gevonden))
        self.settings_melding.configure(text=f"Gevonden: {gevonden}", fg=COLORS["success"])

    def _koffer_doel_waarden(self) -> dict:
        """Het doel en de sleutel van deze koffer voor de bewaaractie.

        Alleen een beheerder mag ze zetten; voor andere rollen blijven ze buiten de bewaaractie,
        zodat het scherm ze niet stilzwijgend overschrijft (en de opslaglaag ze zou weigeren).
        """
        if not self._mag_koffer_doel():
            return {}
        return {
            "koffer_meld_adres": self.instelling_vars["koffer_meld_adres"].get().strip(),
            "koffer_meld_sleutel": self.instelling_vars["koffer_meld_sleutel"].get().strip(),
        }

    def _bewaar_instellingen(self):
        try:
            self.settings.update(
                rol=self.session["role"],
                onedrive_root=self.instelling_vars["onedrive_root"].get().strip(),
                remote_folder=self.instelling_vars["remote_folder"].get().strip(),
                remote_template=self.instelling_vars["remote_template"].get().strip() or "{productie}/{kaart}",
                max_attempts=int(self.instelling_vars["max_attempts"].get()),
                check_interval_seconds=int(self.instelling_vars["check_interval_seconds"].get()),
                file_delay_seconds=int(self.instelling_vars["file_delay_seconds"].get()),
                max_megabytes_per_second=int(self.instelling_vars["max_megabytes_per_second"].get()),
                streams=int(self.instelling_vars["streams"].get()),
                buffer_bytes=int(self.instelling_vars["buffer_mb"].get()) * 1024 * 1024,
                file_order=self.instelling_vars["file_order"].get().strip(),
                temperature_limit=int(self.instelling_vars["temperature_limit"].get()),
                delivery_folder=self.instelling_vars["delivery_folder"].get().strip(),
                delivery_to=self.instelling_vars["delivery_to"].get().strip(),
                notify_method=self.instelling_vars["notify_method"].get().strip(),
                notify_webhook_url=self.instelling_vars["notify_webhook_url"].get().strip(),
                notify_sms_apikey=self.instelling_vars["notify_sms_apikey"].get().strip(),
                notify_sms_sender=self.instelling_vars["notify_sms_sender"].get().strip(),
                notify_sms_to=self.instelling_vars["notify_sms_to"].get().strip(),
                notify_smtp_server=self.instelling_vars["notify_smtp_server"].get().strip(),
                notify_smtp_port=int(self.instelling_vars["notify_smtp_port"].get()),
                notify_smtp_user=self.instelling_vars["notify_smtp_user"].get().strip(),
                notify_smtp_password=self.instelling_vars["notify_smtp_password"].get().strip(),
                notify_smtp_from=self.instelling_vars["notify_smtp_from"].get().strip(),
                notify_smtp_to=self.instelling_vars["notify_smtp_to"].get().strip(),
                notify_slack_webhook_url=self.instelling_vars[
                    "notify_slack_webhook_url"].get().strip(),
                notify_teams_webhook_url=self.instelling_vars[
                    "notify_teams_webhook_url"].get().strip(),
                notify_telegram_token=self.instelling_vars["notify_telegram_token"].get().strip(),
                notify_telegram_chat=self.instelling_vars["notify_telegram_chat"].get().strip(),
                notify_rss_pad=self.instelling_vars["notify_rss_pad"].get().strip(),
                notify_lampje_poort=self.instelling_vars["notify_lampje_poort"].get().strip(),
                notify_kanalen=self.instelling_vars["notify_kanalen"].get().strip(),
                low_space_percent=int(self.instelling_vars["low_space_percent"].get()),
                inactivity_minutes=int(self.instelling_vars["inactivity_minutes"].get()),
                koffer_status_pad=self.instelling_vars["koffer_status_pad"].get().strip(),
                koffer_publiceer_doel=self.instelling_vars["koffer_publiceer_doel"].get().strip(),
                koffer_poort=int(self.instelling_vars["koffer_poort"].get()),
                **self._koffer_doel_waarden(),
                koffer_meldpunt_pad=self.instelling_vars["koffer_meldpunt_pad"].get().strip(),
                koffer_meldpunt_poort=int(self.instelling_vars["koffer_meldpunt_poort"].get()),
                koffers=self.instelling_vars["koffers"].get().strip(),
                locatie_naam=self.instelling_vars["locatie_naam"].get().strip(),
                locatie_adres=self.instelling_vars["locatie_adres"].get().strip(),
                locatie_lat=self.instelling_vars["locatie_lat"].get().strip(),
                locatie_lon=self.instelling_vars["locatie_lon"].get().strip(),
                **{sleutel: var.get() for sleutel, var in self.instelling_checks.items()},
            )
        except (ValueError, KeyError, PermissionError) as fout:
            self.settings_melding.configure(text=str(fout), fg=COLORS["danger"])
            return
        self.upload_after_var.set(bool(self.settings.get("auto_upload")))
        self.skip_system_var.set(bool(self.settings.get("skip_system_files")))
        self.confirm_var.set(not bool(self.settings.get("require_ingest_confirmation")))
        self._sync_queue()
        self.settings_melding.configure(text="Instellingen bewaard.", fg=COLORS["success"])
        hartslag = getattr(self, "_hartslag", None)
        if hartslag is not None:
            # De plaats van deze koffer is net veranderd; hij hoort meteen in het volgende
            # statusbericht te staan en niet pas na een herstart.
            hartslag.bijwerken(locatie=self._locatie())
            label = getattr(self, "koffer_locatie_label", None)
            if label is not None:
                label.configure(text=self._koffer_locatie_tekst())
        self.status_var.set("Instellingen bewaard")
        self.status_label.configure(bg=COLORS["success_pale"], fg=COLORS["success"])

    # ---------- gebruikers ----------

    def _render_users(self):
        self._section("Gebruikers en rechten",
                      "Bepaal wie mag innemen, controleren, uploaden of instellen. De laatste beheerder kan zichzelf niet degraderen.")
        if self.store is None:
            tk.Label(self.page, text="Gebruikersbeheer is niet beschikbaar in deze modus.",
                     bg=COLORS["background"], fg=COLORS["muted"], font=("Segoe UI", 9)).pack(anchor="w", padx=38)
            return
        overzicht = self._card(self.page, padx=22, pady=18)
        overzicht.pack(fill="x", padx=38, pady=(0, 12))
        tk.Label(overzicht, text="BESTAANDE GEBRUIKERS", bg=COLORS["surface"], fg=COLORS["accent_dark"],
                 font=("Segoe UI", 8, "bold")).pack(anchor="w")
        self.users_box = tk.Text(overzicht, height=7, bg=COLORS["surface"], fg=COLORS["text"],
                                 relief="solid", bd=1, padx=12, pady=10,
                                 font=("DejaVu Sans Mono", 9), wrap="none")
        self.users_box.pack(fill="x", pady=(8, 10))
        keuze = tk.Frame(overzicht, bg=COLORS["surface"])
        keuze.pack(fill="x")
        tk.Label(keuze, text="Geselecteerde gebruiker", bg=COLORS["surface"], fg=COLORS["text"],
                 font=("Segoe UI", 9, "bold")).pack(side="left")
        self.user_pick = ttk.Combobox(keuze, state="readonly", width=42, font=("Segoe UI", 9))
        self.user_pick.pack(side="left", padx=(10, 0))
        self.user_pick.bind("<<ComboboxSelected>>", lambda _e: self._show_selected_user())

        acties = tk.Frame(overzicht, bg=COLORS["surface"])
        acties.pack(fill="x", pady=(12, 0))
        knoppen = (("Rol wijzigen", self._change_role), ("Account aan/uit", self._toggle_active),
                   ("Ontgrendelen", self._unlock_user), ("Wachtwoord opnieuw instellen", self._reset_password),
                   ("Reserve aanwijzen", self._wijs_reserve_aan),
                   ("Functietitel wijzigen", self._change_functietitel),
                   ("Verwijderen", self._delete_user))
        for index, (tekst, opdracht) in enumerate(knoppen):
            self._secondary_button(acties, tekst, opdracht).grid(
                row=index // 3, column=index % 3, sticky="w", padx=(0, 8), pady=(0, 6))

        nieuw = self._card(self.page, padx=22, pady=18)
        nieuw.pack(fill="x", padx=38, pady=(0, 12))
        tk.Label(nieuw, text="NIEUWE GEBRUIKER", bg=COLORS["surface"], fg=COLORS["accent_dark"],
                 font=("Segoe UI", 8, "bold")).pack(anchor="w", pady=(0, 6))
        self.new_user_vars = {
            "display_name": tk.StringVar(master=self.root),
            "password": tk.StringVar(master=self.root),
            "role": tk.StringVar(master=self.root, value="operator"),
            "functietitel": tk.StringVar(master=self.root),
        }
        self.new_user_must_change = tk.BooleanVar(master=self.root, value=True)
        self._text_row(nieuw, "Naam", self.new_user_vars["display_name"])
        rij = tk.Frame(nieuw, bg=COLORS["surface"])
        rij.pack(fill="x", pady=7)
        tk.Label(rij, text="Rol", width=19, anchor="w", bg=COLORS["surface"], fg=COLORS["text"],
                 font=("Segoe UI", 9, "bold")).pack(side="left")
        ttk.Combobox(rij, state="readonly", width=30, textvariable=self.new_user_vars["role"],
                     values=[f"{rol} — {gegevens['label']}" for rol, gegevens in self._role_options()],
                     font=("Segoe UI", 9)).pack(side="left")
        tk.Label(rij, text="(kies uit de lijst)", bg=COLORS["surface"], fg=COLORS["muted"],
                 font=("Segoe UI", 8)).pack(side="left", padx=(10, 0))
        titelrij = tk.Frame(nieuw, bg=COLORS["surface"])
        titelrij.pack(fill="x", pady=7)
        tk.Label(titelrij, text="Functietitel", width=19, anchor="w", bg=COLORS["surface"],
                 fg=COLORS["text"], font=("Segoe UI", 9, "bold")).pack(side="left")
        ttk.Combobox(titelrij, state="readonly", width=30,
                     textvariable=self.new_user_vars["functietitel"],
                     values=self._functietitel_options(), font=("Segoe UI", 9)).pack(side="left")
        tk.Label(titelrij, text="(wat iemand op de set doet; mag leeg blijven)", bg=COLORS["surface"],
                 fg=COLORS["muted"], font=("Segoe UI", 8)).pack(side="left", padx=(10, 0))
        self._text_row(nieuw, "Wachtwoord", self.new_user_vars["password"])
        tk.Checkbutton(nieuw, text="Gebruiker moet het wachtwoord bij de eerste aanmelding wijzigen",
                       variable=self.new_user_must_change, bg=COLORS["surface"],
                       activebackground=COLORS["surface"], fg=COLORS["text"],
                       selectcolor=COLORS["surface"], font=("Segoe UI", 9), anchor="w").pack(fill="x", pady=(10, 0))
        self._primary_button(nieuw, "Gebruiker toevoegen", self._create_user).pack(anchor="w", pady=(16, 0))
        self.users_melding = tk.Label(nieuw, text="", bg=COLORS["surface"], fg=COLORS["muted"],
                                      font=("Segoe UI", 9), wraplength=620, justify="left")
        self.users_melding.pack(anchor="w", pady=(10, 0))

        ruimtes = self._card(self.page, padx=22, pady=18)
        ruimtes.pack(fill="x", padx=38, pady=(0, 12))
        tk.Label(ruimtes, text="WERKRUIMTES PER ROL", bg=COLORS["surface"], fg=COLORS["accent_dark"],
                 font=("Segoe UI", 8, "bold")).pack(anchor="w")
        tk.Label(ruimtes,
                 text="Een werkruimte is een scherm met een eigen naam; bij innemen horen er ook een bron- en "
                      "een bestemmingsmap bij. Vink aan welke rollen de werkruimte mogen gebruiken. Rechten "
                      "blijven leidend: een werkruimte kan een scherm weghalen of hernoemen, maar nooit meer "
                      "geven dan de rol sowieso mag.",
                 bg=COLORS["surface"], fg=COLORS["muted"], font=("Segoe UI", 9),
                 wraplength=620, justify="left").pack(anchor="w", pady=(6, 10))
        self.ruimte_box = tk.Text(ruimtes, height=8, bg=COLORS["surface"], fg=COLORS["text"],
                                  relief="solid", bd=1, padx=12, pady=10,
                                  font=("DejaVu Sans Mono", 8), wrap="none")
        self.ruimte_box.pack(fill="x", pady=(0, 10))

        keuze = tk.Frame(ruimtes, bg=COLORS["surface"])
        keuze.pack(fill="x")
        tk.Label(keuze, text="Geselecteerde werkruimte", bg=COLORS["surface"], fg=COLORS["text"],
                 font=("Segoe UI", 9, "bold")).pack(side="left")
        self.ruimte_pick = ttk.Combobox(keuze, state="readonly", width=40, font=("Segoe UI", 9))
        self.ruimte_pick.pack(side="left", padx=(10, 0))
        self.ruimte_pick.bind("<<ComboboxSelected>>", lambda _e: self._show_selected_ruimte())

        self.ruimte_rollen_vars = {rol: tk.BooleanVar(master=self.root)
                                   for rol, _gegevens in self._role_options()}
        rolrij = tk.Frame(ruimtes, bg=COLORS["surface"])
        rolrij.pack(fill="x", pady=(12, 0))
        tk.Label(rolrij, text="Mag gebruiken", width=19, anchor="w", bg=COLORS["surface"],
                 fg=COLORS["text"], font=("Segoe UI", 9, "bold")).pack(side="left")
        for rol, gegevens in self._role_options():
            tk.Checkbutton(rolrij, text=gegevens["label"], variable=self.ruimte_rollen_vars[rol],
                           bg=COLORS["surface"], activebackground=COLORS["surface"], fg=COLORS["text"],
                           selectcolor=COLORS["surface"], font=("Segoe UI", 9)).pack(side="left", padx=(12, 0))
        ruimte_knoppen = tk.Frame(ruimtes, bg=COLORS["surface"])
        ruimte_knoppen.pack(fill="x", pady=(12, 0))
        self._primary_button(ruimte_knoppen, "Toewijzing bewaren",
                             self._bewaar_ruimte_rollen).pack(side="left")
        self._secondary_button(ruimte_knoppen, "Werkruimte verwijderen",
                               self._verwijder_ruimte).pack(side="left", padx=(8, 0))

        eigen = tk.Frame(ruimtes, bg=COLORS["surface"])
        eigen.pack(fill="x", pady=(18, 0))
        tk.Label(eigen, text="NIEUWE WERKRUIMTE", bg=COLORS["surface"], fg=COLORS["accent_dark"],
                 font=("Segoe UI", 8, "bold")).pack(anchor="w", pady=(0, 6))
        self.nieuwe_ruimte_vars = {
            "naam": tk.StringVar(master=self.root),
            "soort": tk.StringVar(master=self.root, value=self._soort_labels()[0]),
            "bron": tk.StringVar(master=self.root),
            "bestemming": tk.StringVar(master=self.root),
        }
        self._text_row(eigen, "Naam", self.nieuwe_ruimte_vars["naam"])
        soortrij = tk.Frame(eigen, bg=COLORS["surface"])
        soortrij.pack(fill="x", pady=7)
        tk.Label(soortrij, text="Soort", width=19, anchor="w", bg=COLORS["surface"],
                 fg=COLORS["text"], font=("Segoe UI", 9, "bold")).pack(side="left")
        ttk.Combobox(soortrij, state="readonly", width=38, textvariable=self.nieuwe_ruimte_vars["soort"],
                     values=self._soort_labels(), font=("Segoe UI", 9)).pack(side="left")
        self._map_row(eigen, "Bronmap", self.nieuwe_ruimte_vars["bron"])
        self._map_row(eigen, "Bestemmingsmap", self.nieuwe_ruimte_vars["bestemming"])
        tk.Label(eigen, text="De mapvelden zijn alleen nodig bij een innameruimte; laat ze leeg voor "
                             "een scherm zonder vaste mappen.",
                 bg=COLORS["surface"], fg=COLORS["muted"], font=("Segoe UI", 8),
                 wraplength=620, justify="left").pack(anchor="w", pady=(4, 0))
        self._primary_button(eigen, "Werkruimte toevoegen", self._maak_ruimte).pack(anchor="w", pady=(14, 0))
        self.ruimte_melding = tk.Label(eigen, text="", bg=COLORS["surface"], fg=COLORS["muted"],
                                       font=("Segoe UI", 9), wraplength=620, justify="left")
        self.ruimte_melding.pack(anchor="w", pady=(10, 0))
        self._refresh_ruimtes()
        self._refresh_users()

    @staticmethod
    def _functietitel_options() -> list[str]:
        """De functietitels uit de naslag (500-boek 81-100), met een lege keuze vooraan."""
        from naslag.naslag import ROLLEN

        return [""] + [r.naam for r in ROLLEN]

    @staticmethod
    def _role_options():
        from applicatie.accounts import ROLES

        return list(ROLES.items())

    @staticmethod
    def _soort_labels() -> list[str]:
        from applicatie.accounts import WERKRUIMTE_LABELS

        return [f"{label} ({soort})" for soort, label in WERKRUIMTE_LABELS.items()]

    @staticmethod
    def _soort_uit_label(label: str) -> str:
        return label.rsplit("(", 1)[-1].rstrip(")").strip()

    def _map_row(self, parent, label: str, var):
        """Een mapveld met een keuzeknop, voor een werkruimte met vaste mappen."""
        row = tk.Frame(parent, bg=COLORS["surface"])
        row.pack(fill="x", pady=7)
        tk.Label(row, text=label, width=19, anchor="w", bg=COLORS["surface"],
                 fg=COLORS["text"], font=("Segoe UI", 9, "bold")).pack(side="left")
        tk.Entry(row, textvariable=var, bg=COLORS["surface"], fg=COLORS["text"],
                 insertbackground=COLORS["text"], relief="solid", bd=1,
                 font=("Segoe UI", 9)).pack(side="left", fill="x", expand=True, ipady=7, padx=(0, 8))
        self._secondary_button(row, "Bladeren…",
                               lambda: self._kies_map_voor(var, label)).pack(side="right")

    def _kies_map_voor(self, var, titel: str):
        pad = filedialog.askdirectory(title=f"Kies de map voor {titel}", mustexist=True)
        if pad:
            var.set(pad)

    # ---------- werkruimtes beheren ----------

    def _ruimte_labels(self) -> list[str]:
        return [f"{ruimte['naam']} — {ruimte['soort']}"
                + (" — standaard" if ruimte.get("standaard") else "")
                for ruimte in self.store.werkruimtes()]

    def _refresh_ruimtes(self):
        if not hasattr(self, "ruimte_box"):
            return
        from applicatie.accounts import werkruimte_tabel

        self._set_box_text(self.ruimte_box,
                           "\n".join(werkruimte_tabel(self.store, met_samenvatting=False)))
        self.ruimte_pick.configure(values=self._ruimte_labels())
        if self._ruimte_labels() and not self.ruimte_pick.get():
            self.ruimte_pick.set(self._ruimte_labels()[0])
        self._show_selected_ruimte()

    def _geselecteerde_ruimte(self) -> dict | None:
        keuze = self.ruimte_pick.get()
        for ruimte, label in zip(self.store.werkruimtes(), self._ruimte_labels()):
            if label == keuze:
                return ruimte
        return None

    def _show_selected_ruimte(self):
        ruimte = self._geselecteerde_ruimte()
        if ruimte is None or not hasattr(self, "ruimte_rollen_vars"):
            return
        for rol, var in self.ruimte_rollen_vars.items():
            var.set(rol in ruimte.get("rollen", []))

    def _bewaar_ruimte_rollen(self):
        ruimte = self._geselecteerde_ruimte()
        if ruimte is None:
            self.ruimte_melding.configure(text="Kies eerst een werkruimte.", fg=COLORS["danger"])
            return
        gekozen = [rol for rol, var in self.ruimte_rollen_vars.items() if var.get()]
        try:
            self._with_admin(self.store.werkruimte_rollen, ruimte["id"], gekozen)
        except (ValueError, PermissionError) as fout:
            self.ruimte_melding.configure(text=str(fout), fg=COLORS["danger"])
            return
        self.ruimte_melding.configure(
            text=f"{ruimte['naam']} is nu van: {', '.join(gekozen) or 'geen enkele rol'}. "
                 "Iemand die nu aanmeldt ziet de nieuwe indeling.",
            fg=COLORS["success"])
        self._refresh_ruimtes()
        self._ververs_navigatie()

    def _verwijder_ruimte(self):
        ruimte = self._geselecteerde_ruimte()
        if ruimte is None:
            self.ruimte_melding.configure(text="Kies eerst een werkruimte.", fg=COLORS["danger"])
            return
        if not messagebox.askyesno("Werkruimte verwijderen",
                                  f"{ruimte['naam']} weghalen? Rollen die hem gebruiken raken dit scherm kwijt."):
            return
        try:
            self._with_admin(self.store.werkruimte_verwijderen, ruimte["id"])
        except (ValueError, KeyError, PermissionError) as fout:
            self.ruimte_melding.configure(text=str(fout), fg=COLORS["danger"])
            return
        self.ruimte_melding.configure(text=f"{ruimte['naam']} is verwijderd.", fg=COLORS["success"])
        self.ruimte_pick.set("")
        self._refresh_ruimtes()
        self._ververs_navigatie()

    def _maak_ruimte(self):
        waarden = {sleutel: var.get().strip() for sleutel, var in self.nieuwe_ruimte_vars.items()}
        gekozen = [rol for rol, var in self.ruimte_rollen_vars.items() if var.get()]
        try:
            ruimte = self._with_admin(
                self.store.werkruimte_toevoegen, waarden["naam"],
                self._soort_uit_label(waarden["soort"]),
                bron=waarden["bron"], bestemming=waarden["bestemming"], rollen=gekozen)
        except (ValueError, PermissionError) as fout:
            self.ruimte_melding.configure(text=str(fout), fg=COLORS["danger"])
            return
        for var in self.nieuwe_ruimte_vars.values():
            var.set("")
        self.nieuwe_ruimte_vars["soort"].set(self._soort_labels()[0])
        self.ruimte_melding.configure(
            text=f"Werkruimte {ruimte['naam']} toegevoegd voor {', '.join(ruimte['rollen']) or 'geen rol'}. "
                 "Wie aanmeldt ziet hem in de navigatie.",
            fg=COLORS["success"])
        self._refresh_ruimtes()
        self._ververs_navigatie()

    def _ververs_navigatie(self):
        """De navigatie opnieuw opbouwen na een wijziging in de werkruimtes."""
        try:
            for kind in self.sidebar.winfo_children():
                kind.destroy()
            self.nav_buttons.clear()
            self.views = tuple((ruimte["soort"], ruimte["naam"])
                               for ruimte in self._beschikbare_werkruimtes())
            tk.Label(self.sidebar, text="WERKRUIMTE", bg=COLORS["surface"], fg=COLORS["muted"],
                     font=("Segoe UI", 8, "bold")).pack(anchor="w", padx=20, pady=(23, 12))
            for ruimte in self._beschikbare_werkruimtes():
                knop = tk.Button(self.sidebar, text=ruimte["naam"], anchor="w", relief="flat", bd=0,
                                 padx=16, pady=12, font=("Segoe UI", 10), cursor="hand2",
                                 command=lambda r=ruimte: self._open_werkruimte(r))
                knop.pack(fill="x", padx=10, pady=2)
                self.nav_buttons[ruimte["id"]] = (ruimte["soort"], knop)
            tk.Label(self.sidebar, text="Bronkaart blijft ongewijzigd.", bg=COLORS["surface"],
                     fg=COLORS["muted"], font=("Segoe UI", 8), wraplength=175,
                     justify="left").pack(side="bottom", anchor="w", padx=20, pady=20)
            self.show_view(self.current_view if self.current_view in dict(self.views) else "overview")
        except tk.TclError:
            # Een scherm dat al is opgeruimd mag de handeling niet laten mislukken.
            pass

    def _user_labels(self) -> list[str]:
        labels = []
        for user in self.store.users():
            if not user.get("active", True):
                toestand = "uit"
            elif self.store.is_locked(user["id"]):
                toestand = "GEBLOKKEERD"
            else:
                toestand = "actief"
            labels.append(f"{user['display_name']} — {role_label(user['role'])} — {toestand}")
        return labels

    def _selected_user_id(self) -> str | None:
        keuze = self.user_pick.get()
        labels = self._user_labels()
        if keuze not in labels:
            return None
        return self.store.users()[labels.index(keuze)]["id"]

    def _show_selected_user(self):
        user_id = self._selected_user_id()
        if user_id is None:
            return
        user = self.store.find(user_id)
        self.users_melding.configure(
            text=(f"Geselecteerd: {user['display_name']} · rol {role_label(user['role'])} · "
                  f"functie {user.get('functietitel') or 'geen'} · "
                  f"pogingen {user.get('failed_attempts', 0)} · aangemaakt {user.get('created_utc', '?')}"
                  + (" · reservebeheerder" if user.get("reserve") else "")),
            fg=COLORS["muted"])

    def _refresh_users(self):
        if not hasattr(self, "users_box"):
            return
        regels = [f"{'NAAM':<24}{'ROL':<13}{'FUNCTIE':<26}{'STATUS':<14}{'POGINGEN':<10}RESERVE"]
        for user, label in zip(self.store.users(), self._user_labels()):
            onderdelen = label.split(" — ")
            regels.append(f"{user['display_name'][:23]:<24}{role_label(user['role'])[:12]:<13}"
                          f"{user.get('functietitel', '')[:25]:<26}"
                          f"{onderdelen[-1][:13]:<14}{user.get('failed_attempts', 0):<10}"
                          f"{'ja' if user.get('reserve') else '-'}")
        self._set_box_text(self.users_box, "\n".join(regels))
        self.user_pick.configure(values=self._user_labels())
        if self._user_labels() and not self.user_pick.get():
            self.user_pick.set(self._user_labels()[0])

    def _with_admin(self, functie, *argumenten, **sleutels):
        try:
            resultaat = functie(*argumenten, actor=self.session, **sleutels)
        except (PermissionError, ValueError, KeyError) as fout:
            self.users_melding.configure(text=str(fout), fg=COLORS["danger"])
            if isinstance(fout, PermissionError):
                self._meld_geweigerd(functie.__name__)
            return None
        self._refresh_users()
        return resultaat

    def _create_user(self):
        rol = self.new_user_vars["role"].get().split(" ")[0]
        resultaat = self._with_admin(self.store.create_user, self.new_user_vars["display_name"].get(), rol,
                                     self.new_user_vars["password"].get(),
                                     must_change_password=self.new_user_must_change.get(),
                                     functietitel=self.new_user_vars["functietitel"].get())
        if resultaat is None:
            return
        self.users_melding.configure(text=f"{resultaat['display_name']} toegevoegd als {resultaat['role_label']}.",
                                     fg=COLORS["success"])
        self.new_user_vars["display_name"].set("")
        self.new_user_vars["password"].set("")

    def _change_functietitel(self):
        """De functietitel van de gekozen gebruiker zetten (leeg mag)."""
        from tkinter import simpledialog

        user_id = self._selected_user_id()
        if user_id is None:
            self.users_melding.configure(text="Kies eerst een gebruiker.", fg=COLORS["danger"])
            return
        user = self.store.find(user_id)
        titel = simpledialog.askstring(
            "Functietitel",
            f"Functietitel van {user['display_name']} (leeg laten mag):\n\n"
            + "\n".join(self._functietitel_options()[1:]),
            initialvalue=user.get("functietitel", ""), parent=self.root)
        if titel is None:
            return
        resultaat = self._with_admin(self.store.set_functietitel, user_id, titel)
        if resultaat is None:
            return
        self.users_melding.configure(
            text=f"Functietitel van {resultaat['display_name']} is nu "
                 f"{resultaat['functietitel'] or 'geen'}.", fg=COLORS["success"])

    def _wijs_reserve_aan(self):
        """Wijs de gekozen gebruiker aan als reservebeheerder."""
        user_id = self._selected_user_id()
        if user_id is None:
            self.users_melding.configure(text="Kies eerst een gebruiker.", fg=COLORS["danger"])
            return
        if self._with_admin(self.store.wijs_reserve_aan, user_id) is not None:
            self.users_melding.configure(
                text=(f"{self.store.find(user_id)['display_name']} is nu de reservebeheerder; "
                      "die kan de beheerderstaak overnemen."),
                fg=COLORS["success"])

    def _change_role(self):
        user_id = self._selected_user_id()
        if user_id is None:
            self.users_melding.configure(text="Kies eerst een gebruiker.", fg=COLORS["danger"])
            return
        from tkinter import simpledialog

        rol = simpledialog.askstring("Rol wijzigen",
                                     "Nieuwe rol (beheerder, operator, controleur of kijker):",
                                     parent=self.root, initialvalue=self.store.find(user_id)["role"])
        if not rol:
            return
        if self._with_admin(self.store.set_role, user_id, rol.strip().lower()) is not None:
            self.users_melding.configure(text="Rol gewijzigd.", fg=COLORS["success"])

    def _toggle_active(self):
        user_id = self._selected_user_id()
        if user_id is None:
            self.users_melding.configure(text="Kies eerst een gebruiker.", fg=COLORS["danger"])
            return
        nieuw = not self.store.find(user_id).get("active", True)
        if self._with_admin(self.store.set_active, user_id, nieuw) is not None:
            self.users_melding.configure(text=f"Account {'aan' if nieuw else 'uit'}gezet.", fg=COLORS["success"])

    def _reset_password(self):
        user_id = self._selected_user_id()
        if user_id is None:
            self.users_melding.configure(text="Kies eerst een gebruiker.", fg=COLORS["danger"])
            return
        from tkinter import simpledialog

        wachtwoord = simpledialog.askstring("Wachtwoord opnieuw instellen",
                                            "Nieuw wachtwoord (minimaal 8 tekens):",
                                            parent=self.root, show="•")
        if not wachtwoord:
            return
        if self._with_admin(self.store.reset_password, user_id, wachtwoord) is not None:
            self.users_melding.configure(text="Wachtwoord opnieuw ingesteld; wijzigen bij eerste aanmelding.",
                                         fg=COLORS["success"])

    def _unlock_user(self):
        user_id = self._selected_user_id()
        if user_id is None:
            self.users_melding.configure(text="Kies eerst een gebruiker.", fg=COLORS["danger"])
            return
        if self._with_admin(self.store.unlock, user_id) is not None:
            self.users_melding.configure(text="Account ontgrendeld.", fg=COLORS["success"])

    def _delete_user(self):
        user_id = self._selected_user_id()
        if user_id is None:
            self.users_melding.configure(text="Kies eerst een gebruiker.", fg=COLORS["danger"])
            return
        if not self.test_mode and not messagebox.askyesno(
                "Gebruiker verwijderen",
                f"{self.store.find(user_id)['display_name']} definitief verwijderen?", parent=self.root):
            return
        try:
            self.store.delete_user(user_id, actor=self.session)
        except (PermissionError, ValueError, KeyError) as fout:
            self.users_melding.configure(text=str(fout), fg=COLORS["danger"])
            return
        self._refresh_users()
        self.users_melding.configure(text="Gebruiker verwijderd.", fg=COLORS["success"])

    # ---------- logboek ----------

    def _render_audit(self):
        self._section("Logboek", "Wie deed wat, wanneer en met welk resultaat. Filter op gebruiker, "
                                 "kaart, productie, actie en datum. Alleen een beheerder ziet dit scherm.")
        kaart = self._card(self.page, padx=22, pady=18)
        kaart.pack(fill="x", padx=38, pady=(0, 12))
        if self.store is None:
            tk.Label(kaart, text="Geen logboek beschikbaar.", bg=COLORS["surface"],
                     fg=COLORS["muted"], font=("Segoe UI", 9)).pack(anchor="w")
            return
        if getattr(self, "audit_filters", None) is None:
            self.audit_filters = {
                "actor": tk.StringVar(master=self.root),
                "target": tk.StringVar(master=self.root),
                "action": tk.StringVar(master=self.root),
                "vanaf": tk.StringVar(master=self.root),
                "tot": tk.StringVar(master=self.root),
            }
        zoek = tk.Frame(kaart, bg=COLORS["surface"])
        zoek.pack(fill="x", pady=(0, 8))
        for sleutel, label, breedte in (("actor", "Gebruiker", 12),
                                        ("target", "Kaart/productie", 16),
                                        ("action", "Actie", 12),
                                        ("vanaf", "Vanaf", 10),
                                        ("tot", "Tot", 10)):
            tk.Label(zoek, text=label, bg=COLORS["surface"], fg=COLORS["muted"],
                     font=("Segoe UI", 8, "bold")).pack(side="left", padx=(0 if sleutel == "actor" else 8, 4))
            tk.Entry(zoek, textvariable=self.audit_filters[sleutel], width=breedte, relief="solid", bd=1,
                     bg=COLORS["surface"], fg=COLORS["text"], font=("Segoe UI", 9)).pack(side="left")
        knoppen = tk.Frame(kaart, bg=COLORS["surface"])
        knoppen.pack(fill="x", pady=(0, 10))
        self._primary_button(knoppen, "Zoeken", self._toon_logboek).pack(side="left")
        self._secondary_button(knoppen, "Filters wissen", self._wis_logboekfilters).pack(side="left", padx=(8, 0))
        self._secondary_button(knoppen, "Vernieuwen", self._render_audit).pack(side="left", padx=(8, 0))
        self.audit_teller = tk.Label(knoppen, text="", bg=COLORS["surface"], fg=COLORS["muted"],
                                     font=("Segoe UI", 9))
        self.audit_teller.pack(side="left", padx=(12, 0))
        tk.Label(knoppen, text="datums als jjjj-mm-dd", bg=COLORS["surface"], fg=COLORS["muted"],
                 font=("Segoe UI", 8, "italic")).pack(side="left", padx=(12, 0))
        self.audit_box = tk.Text(kaart, height=18, bg=COLORS["surface"], fg=COLORS["text"],
                                 relief="solid", bd=1, padx=12, pady=10,
                                 font=("DejaVu Sans Mono", 9), wrap="none")
        self.audit_box.pack(fill="x")
        self._toon_logboek()

    def _toon_logboek(self):
        """Vul het logboek met de regels die bij de filters passen."""
        if self.store is None or getattr(self, "audit_box", None) is None:
            return
        filters = {sleutel: var.get().strip() for sleutel, var in self.audit_filters.items()}
        regels = self.store.audit_filtered(actor=filters["actor"], action=filters["action"],
                                          target=filters["target"], vanaf=filters["vanaf"],
                                          tot=filters["tot"])
        totaal = len(self.store.audit_log())
        inhoud = [f"{'TIJD':<21}{'WIE':<18}{'ACTIE':<30}{'DOEL':<26}RESULTAAT"]
        for regel in regels[-400:]:
            inhoud.append(f"{regel['utc'][:19]:<21}{regel['actor'][:17]:<18}{regel['action'][:29]:<30}"
                          f"{regel['target'][:25]:<26}{regel['result']}")
        if not regels:
            inhoud.append("Geen regels die bij deze filters passen.")
        self._set_box_text(self.audit_box, "\n".join(inhoud))
        actief = any(filters.values())
        oordeel = self.store.controleer_verzegeling()
        if oordeel["ok"]:
            verzegeling = f" · logboek verzegeld: {oordeel['verzegeld']} regels"
            if oordeel["ongezegeld"]:
                verzegeling += f" ({oordeel['ongezegeld']} van voor deze versie)"
        else:
            verzegeling = f" · LET OP: het logboek klopt niet bij regel {oordeel['regel']}"
        self.audit_teller.configure(
            text=(f"{len(regels)} van {totaal} regels" + (" (gefilterd)" if actief else "")
                  + verzegeling),
            fg=COLORS["danger"] if not oordeel["ok"] else COLORS["muted"])

    def _wis_logboekfilters(self):
        for var in getattr(self, "audit_filters", {}).values():
            var.set("")
        self._toon_logboek()

    def _request_logout(self):
        if self.busy:
            self._show_warning("Wacht tot de lopende taak klaar is voordat je afmeldt.")
            return
        if not self.test_mode and not messagebox.askyesno("Afmelden", "Wil je afmelden?", parent=self.root):
            return
        if self.on_logout is not None:
            self.on_logout()

    def _request_close(self):
        if self.busy:
            self._show_warning("Wacht tot de kopie of controle klaar is voordat je de app afsluit.")
            return
        # De diensten en de hartslag netjes afsluiten; anders houdt deze machine zijn poort vast
        # terwijl het venster weg is, en dat merk je pas als je de app opnieuw opstart.
        for naam in ("_koffer_dienst", "_meldpunt_dienst"):
            dienst = getattr(self, naam, None)
            if dienst is not None:
                try:
                    dienst.stop()
                except OSError:
                    pass
                setattr(self, naam, None)
        hartslag = getattr(self, "_hartslag", None)
        if hartslag is not None:
            try:
                hartslag.stop()
            except OSError:
                pass
        self.root.destroy()

    def run(self):
        self.root.mainloop()
