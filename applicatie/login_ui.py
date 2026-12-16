"""Aanmeldscherm en eerste installatie voor Werdens Media Media Ingest."""
from __future__ import annotations

import tkinter as tk

from applicatie.accounts import AccountsStore, AuthError, ROLES
from applicatie.notifications import machine_naam

COLORS = {
    "background": "#f4f7fb",
    "surface": "#ffffff",
    "line": "#e3eaf4",
    "text": "#0f172a",
    "muted": "#64748b",
    "accent": "#2ea3f2",
    "accent_dark": "#1e73be",
    "accent_pale": "#eaf6ff",
    "danger": "#b42318",
    "danger_pale": "#fff0ee",
    "success": "#16794b",
}


class LoginWindow:
    """Vraagt wie er werkt en controleert het wachtwoord.

    Eerste keer: alleen het aanmaken van de beheerder. Daarna: kiezen uit de
    actieve gebruikers en aanmelden.
    """

    def __init__(self, master: tk.Misc, store: AccountsStore, on_success, logo=None, melder=None):
        self.master = master
        self.store = store
        self.on_success = on_success
        self.logo = logo
        self.melder = melder
        self.selected_id = None
        self.frame = tk.Frame(master, bg=COLORS["background"], width=900, height=620)
        self.frame.pack(fill="both", expand=True)
        self.frame.pack_propagate(False)
        try:
            master.geometry("900x620")
            master.minsize(700, 520)
        except tk.TclError:
            pass
        if store.needs_setup:
            self._build_setup()
        else:
            self._build_login()

    # ---------- gedeeld ----------

    def _card(self, titel: str, uitleg: str) -> tk.Frame:
        houder = tk.Frame(self.frame, bg=COLORS["background"])
        houder.place(relx=0.5, rely=0.5, anchor="center")
        kaart = tk.Frame(houder, bg=COLORS["surface"], padx=34, pady=30,
                         highlightbackground=COLORS["line"], highlightthickness=1)
        kaart.pack()
        if self.logo is not None:
            tk.Label(kaart, image=self.logo, bg=COLORS["surface"]).pack(anchor="w", pady=(0, 14))
        tk.Label(kaart, text="WERDENS MEDIA · MEDIA INGEST", bg=COLORS["surface"],
                 fg=COLORS["accent_dark"], font=("Segoe UI", 8, "bold")).pack(anchor="w")
        tk.Label(kaart, text=titel, bg=COLORS["surface"], fg=COLORS["text"],
                 font=("Segoe UI", 19, "bold")).pack(anchor="w", pady=(6, 4))
        tk.Label(kaart, text=uitleg, bg=COLORS["surface"], fg=COLORS["muted"], wraplength=430,
                 justify="left", font=("Segoe UI", 9)).pack(anchor="w", pady=(0, 16))
        self.melding = tk.Label(kaart, text="", bg=COLORS["surface"], fg=COLORS["danger"],
                                wraplength=430, justify="left", font=("Segoe UI", 9, "bold"))
        self.melding.pack(anchor="w", pady=(10, 0))
        return kaart

    def _invoer(self, kaart: tk.Frame, label: str, *, geheim: bool = False) -> tk.Entry:
        tk.Label(kaart, text=label, bg=COLORS["surface"], fg=COLORS["text"],
                 font=("Segoe UI", 9, "bold")).pack(anchor="w", pady=(10, 4))
        veld = tk.Entry(kaart, width=40, show="•" if geheim else "", relief="solid", bd=1,
                        bg=COLORS["surface"], fg=COLORS["text"], insertbackground=COLORS["text"],
                        font=("Segoe UI", 10))
        veld.pack(anchor="w", ipady=7)
        return veld

    def _knop(self, kaart: tk.Frame, tekst: str, opdracht) -> tk.Button:
        knop = tk.Button(kaart, text=tekst, command=opdracht, bg=COLORS["accent_dark"],
                         fg=COLORS["surface"], activebackground=COLORS["accent"],
                         activeforeground=COLORS["surface"], relief="flat", bd=0,
                         padx=18, pady=10, font=("Segoe UI", 10, "bold"), cursor="hand2")
        knop.pack(anchor="w", pady=(18, 0))
        return knop

    def _zeg(self, tekst: str, kleur: str | None = None):
        self.melding.configure(text=tekst, fg=kleur or COLORS["danger"])

    def sluit(self):
        self.frame.destroy()

    # ---------- eerste installatie ----------

    def _build_setup(self):
        kaart = self._card("Eerste installatie",
                           "Er is nog geen beheerder. Maak het beheerdersaccount aan dat alles mag instellen "
                           "en andere gebruikers toevoegt.")
        self.naam = self._invoer(kaart, "Naam van de beheerder")
        self.wachtwoord = self._invoer(kaart, "Wachtwoord (minimaal 8 tekens)", geheim=True)
        self.herhaal = self._invoer(kaart, "Wachtwoord nog een keer", geheim=True)
        self._knop(kaart, "Beheerder aanmaken", self._maak_beheerder)
        self.naam.focus_set()
        for veld in (self.naam, self.wachtwoord, self.herhaal):
            veld.bind("<Return>", lambda _event: self._maak_beheerder())

    def _maak_beheerder(self):
        if self.wachtwoord.get() != self.herhaal.get():
            self._zeg("De twee wachtwoorden zijn niet gelijk.")
            return
        try:
            gebruiker = self.store.setup_admin(self.naam.get(), self.wachtwoord.get())
        except (ValueError, PermissionError) as fout:
            self._zeg(str(fout))
            return
        self._zeg("Beheerder aangemaakt.", COLORS["success"])
        self.sluit()
        self.on_success(gebruiker)

    # ---------- aanmelden ----------

    def _build_login(self):
        kaart = self._card("Wie gaat er werken?",
                           "Kies je naam en vul je wachtwoord in. Wat je daarna mag doen, hangt af van je rol.")
        gebruikers = self.store.selectable()
        self.lijst = tk.Listbox(kaart, height=min(6, max(3, len(gebruikers))), width=40,
                                relief="solid", bd=1, bg=COLORS["surface"], fg=COLORS["text"],
                                selectbackground=COLORS["accent_pale"], selectforeground=COLORS["accent_dark"],
                                font=("Segoe UI", 10), highlightthickness=0, activestyle="none")
        for gebruiker in gebruikers:
            self.lijst.insert("end", f"{gebruiker['display_name']}  ·  {gebruiker['role_label']}"
                                     + ("   (wachtwoord wijzigen)" if gebruiker["must_change_password"] else ""))
        self.lijst.pack(anchor="w", pady=(0, 6), fill="x")
        if gebruikers:
            self.lijst.selection_set(0)
            self.lijst.activate(0)
        self.lijst.bind("<<ListboxSelect>>", self._kies)
        self.wachtwoord = self._invoer(kaart, "Wachtwoord", geheim=True)
        self.wachtwoord.bind("<Return>", lambda _event: self._meld_aan())
        self._knop(kaart, "Aanmelden", self._meld_aan)
        self.wachtwoord.focus_set()

    def _kies(self, _event=None):
        selectie = self.lijst.curselection()
        if selectie:
            self.selected_id = self.store.selectable()[selectie[0]]["id"]

    def _meld_aan(self):
        if self.selected_id is None:
            selectie = self.lijst.curselection()
            if not selectie:
                self._zeg("Kies eerst je naam in de lijst.")
                return
            self.selected_id = self.store.selectable()[selectie[0]]["id"]
        try:
            gebruiker = self.store.authenticate(self.selected_id, self.wachtwoord.get())
        except AuthError as fout:
            self._zeg(str(fout))
            self.wachtwoord.delete(0, "end")
            self._meld_afgewezen(str(fout))
            return
        except KeyError:
            self._zeg("Deze gebruiker bestaat niet meer. Herstart de software.")
            return
        self._meld_gelukt(gebruiker)
        self._zeg("Aangemeld.", COLORS["success"])
        self.sluit()
        self.on_success(gebruiker)

    def _meld_gelukt(self, gebruiker: dict) -> None:
        """Laat naar buiten weten wie zich aanmeldt, als dat is ingesteld."""
        if self.melder is None:
            return
        try:
            self.melder.meld_aanmelding(naam=gebruiker.get("display_name", "?"),
                                       rol=gebruiker.get("role_label") or gebruiker.get("role", "?"),
                                       gelukt=True, machine=machine_naam())
        except Exception:
            pass

    def _meld_afgewezen(self, reden: str) -> None:
        """Meld een mislukte aanmelding; dat kan op een geraden wachtwoord wijzen."""
        if self.melder is None:
            return
        try:
            naam = "?"
            if self.selected_id is not None:
                naam = self.store.find(self.selected_id).get("display_name", "?")
            self.melder.meld_aanmelding(naam=naam, rol="?", gelukt=False, reden=reden,
                                        machine=machine_naam())
        except Exception:
            pass


def rol_labels() -> list[tuple[str, str]]:
    return [(rol, gegevens["label"]) for rol, gegevens in ROLES.items()]
