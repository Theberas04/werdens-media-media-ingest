"""Instellingen van Werdens Media Media Ingest.

De instellingen staan naast accounts.json in de gegevensmap van de app, niet in
de programmamap en niet in de repository.
"""
from __future__ import annotations

import json
from pathlib import Path

from applicatie.accounts import app_data_dir

SETTINGS_NAME = "settings.json"

DEFAULTS: dict = {
    "onedrive_root": "",
    "remote_folder": "Werdens Media Ingest",
    "remote_template": "{productie}/{kaart}",
    "auto_upload": True,
    "require_ingest_confirmation": True,
    "upload_only_when_online": True,
    "max_attempts": 3,
    "check_interval_seconds": 60,
    "skip_system_files": True,
    "file_delay_seconds": 0,
    "max_megabytes_per_second": 0,
    "streams": 1,
    "buffer_bytes": 0,
    "file_order": "klein-eerst",
    "check_drive_health": True,
    "temperature_limit": 60,
    "write_delivery_report": True,
    "delivery_folder": "",
    "delivery_screenshot": True,
    "delivery_to": "",
    "notify_method": "uit",
    "notify_webhook_url": "",
    "notify_sms_apikey": "",
    "notify_sms_sender": "",
    "notify_sms_to": "",
    "notify_on_failure": True,
    "notify_on_signin": False,
    "notify_on_denied": True,
    "notify_smtp_server": "",
    "notify_smtp_port": 587,
    "notify_smtp_user": "",
    "notify_smtp_password": "",
    "notify_smtp_from": "",
    "notify_smtp_to": "",
    "notify_slack_webhook_url": "",
    "notify_teams_webhook_url": "",
    "notify_telegram_token": "",
    "notify_telegram_chat": "",
    "notify_rss_pad": "",
    "notify_lampje_poort": "",
    "notify_kanalen": "",
    "notify_on_ready": False,
    "low_space_percent": 10,
    "inactivity_minutes": 10,
    "resume_incomplete": True,
    # --- De flightcase: waar de status staat, waar hij naartoe gaat en welke koffers het dashboard
    # volgt. Zonder doel blijft de status lokaal; met een doel (een netwerkshare of de map die naar
    # de cloud synchroniseert) is de koffer ook buiten het eigen netwerk te volgen.
    "koffer_status_pad": "",
    "koffer_publiceer_doel": "",
    "koffer_poort": 8080,
    "koffer_dienst": False,
    "koffers": "",
    # --- Het meldpunt: een koffer op een vreemd netwerk kan het dashboard in de studio niet
    # bereiken, dus stuurt hij zijn status naar het meldpunt toe (koffer_meld_adres). In de studio
    # bewaart het meldpunt elke stand in koffer_meldpunt_pad, en daar leest het dashboard ze.
    "koffer_meld_adres": "",
    "koffer_meld_sleutel": "",
    "koffer_meldpunt_pad": "",
    "koffer_meldpunt_poort": 8090,
    "koffer_meldpunt_dienst": False,
    # --- Waar deze koffer staat. Elke koffer meldt zijn eigen plaats mee in zijn status, zodat de
    # studio kan zien waar hij staat en hoe ver hij van de studio is. Zonder locatie blijft het veld
    # leeg en zegt het scherm dat er niets gemeld is; er wordt geen plaats geraden.
    "locatie_naam": "",
    "locatie_adres": "",
    "locatie_lat": "",
    "locatie_lon": "",
}

LIMITS = {
    "max_attempts": (1, 10),
    "check_interval_seconds": (15, 3600),
    "remote_folder": (1, 64),
    "remote_template": (3, 120),
    "onedrive_root": (0, 260),
    "file_delay_seconds": (0, 60),
    "max_megabytes_per_second": (0, 20000),
    "streams": (1, 8),
    "buffer_bytes": (0, 64 * 1024 * 1024),
    "file_order": (3, 16),
    "temperature_limit": (30, 80),
    "delivery_folder": (0, 260),
    "delivery_to": (0, 80),
    "notify_method": (0, 16),
    "notify_webhook_url": (0, 300),
    "notify_sms_apikey": (0, 200),
    "notify_sms_sender": (0, 20),
    "notify_sms_to": (0, 20),
    "notify_smtp_server": (0, 120),
    "notify_smtp_port": (1, 65535),
    "notify_smtp_user": (0, 120),
    "notify_smtp_password": (0, 200),
    "notify_smtp_from": (0, 120),
    "notify_smtp_to": (0, 120),
    "notify_slack_webhook_url": (0, 300),
    "notify_teams_webhook_url": (0, 400),
    "notify_telegram_token": (0, 200),
    "notify_telegram_chat": (0, 60),
    "notify_rss_pad": (0, 260),
    "notify_lampje_poort": (0, 60),
    "notify_kanalen": (0, 400),
    "low_space_percent": (1, 50),
    "inactivity_minutes": (0, 240),
    "koffer_status_pad": (0, 260),
    "koffer_publiceer_doel": (0, 260),
    "koffer_poort": (1, 65535),
    "koffers": (0, 2000),
    "koffer_meld_adres": (0, 260),
    "koffer_meld_sleutel": (0, 200),
    "koffer_meldpunt_pad": (0, 260),
    "koffer_meldpunt_poort": (1, 65535),
    "locatie_naam": (0, 80),
    "locatie_adres": (0, 120),
    "locatie_lat": (0, 12),
    "locatie_lon": (0, 12),
}

#: Instellingen die alleen een beheerder mag zetten. ``koffer_meld_adres`` is de website van het
#: studio-dashboard waar deze koffer zijn stand naartoe stuurt en ``koffer_meld_sleutel`` is de
#: gedeelde sleutel daarbij; samen bepalen ze waar en hoe deze koffer naar buiten praat.
BEHEERDER_SLEUTELS = frozenset({"koffer_meld_adres", "koffer_meld_sleutel"})

#: De regel die een niet-beheerder op het scherm en bij een weigering te zien krijgt.
KOFFER_DOEL_REGEL = "Alleen een beheerder mag het doel van deze koffer wijzigen."


class SettingsStore:
    def __init__(self, path: str | Path):
        self.path = Path(path)
        self.data: dict = dict(DEFAULTS)

    @classmethod
    def load(cls, path: str | Path | None = None) -> "SettingsStore":
        store = cls(path or (app_data_dir() / SETTINGS_NAME))
        if store.path.is_file():
            opgeslagen = json.loads(store.path.read_text(encoding="utf-8"))
            if isinstance(opgeslagen, dict):
                for sleutel in DEFAULTS:
                    if sleutel in opgeslagen:
                        try:
                            store.data[sleutel] = store.validate(sleutel, opgeslagen[sleutel])
                        except ValueError:
                            store.data[sleutel] = DEFAULTS[sleutel]
        return store

    def save(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        temporary = self.path.with_suffix(".tmp")
        temporary.write_text(json.dumps(self.data, ensure_ascii=False, indent=2), encoding="utf-8")
        temporary.replace(self.path)

    def get(self, key: str):
        return self.data[key]

    def validate(self, key: str, value):
        if key not in DEFAULTS:
            raise KeyError(f"Onbekende instelling: {key}")
        standaard = DEFAULTS[key]
        if isinstance(standaard, bool):
            if not isinstance(value, bool):
                raise ValueError(f"{key} moet waar of onwaar zijn.")
            return value
        if isinstance(standaard, int):
            if isinstance(value, bool) or not isinstance(value, int):
                raise ValueError(f"{key} moet een getal zijn.")
            laag, hoog = LIMITS[key]
            if not laag <= value <= hoog:
                raise ValueError(f"{key} moet tussen {laag} en {hoog} liggen.")
            return value
        if not isinstance(value, str):
            raise ValueError(f"{key} moet tekst zijn.")
        tekst = value.strip()
        laag, hoog = LIMITS[key]
        if not laag <= len(tekst) <= hoog:
            raise ValueError(f"{key} moet tussen {laag} en {hoog} tekens zijn.")
        if tekst and key == "remote_folder":
            delen = tekst.split("/")
            if any(deel in ("", ".", "..") for deel in delen):
                raise ValueError("De mapnaam in de cloud mag geen lege of terugspringende delen bevatten.")
            if any(teken in tekst for teken in "\\:*?\"<>|"):
                raise ValueError("De mapnaam in de cloud mag geen tekens als \\ : * ? bevatten.")
        if tekst and key == "onedrive_root" and not Path(tekst).expanduser().is_dir():
            raise ValueError(f"De map bestaat niet: {tekst}")
        if key == "file_order":
            from werdens_media_ingest import FILE_ORDER

            if tekst not in FILE_ORDER:
                raise ValueError(
                    f"Onbekende bestandsvolgorde: {tekst}; kies uit {', '.join(FILE_ORDER)}.")
        if key == "notify_method":
            from applicatie.notifications import KANAAL_SLEUTELS

            if tekst.lower() not in ("uit", "aan") and tekst.lower() not in KANAAL_SLEUTELS:
                raise ValueError(
                    "Onbekend meldingskanaal: "
                    f"{tekst}. Kies uit: uit, {', '.join(sorted(KANAAL_SLEUTELS))}.")
        if key == "notify_kanalen" and tekst:
            try:
                keuze = json.loads(tekst)
            except json.JSONDecodeError as fout:
                raise ValueError(f"De kanaalkeuze per gebeurtenis is geen geldige JSON: {fout}") \
                    from fout
            if not isinstance(keuze, dict):
                raise ValueError("De kanaalkeuze per gebeurtenis moet een JSON-object zijn, "
                                 'bijvoorbeeld {"gereed": "push", "fout": "sms"}.')
        if key == "koffer_meld_adres" and tekst:
            from applicatie.koffermeldpunt import meld_url

            try:
                meld_url(tekst)
            except ValueError as fout:
                raise ValueError(
                    f"Het meldadres klopt niet: {fout} Vul het adres van het meldpunt in, "
                    "bijvoorbeeld \"192.168.1.100\" of \"studio.example:8090\"."
                ) from fout
        if key == "koffers" and tekst:
            from applicatie.kofferstatus import koffers_uit_instelling

            fouten = [k["fout"] for k in koffers_uit_instelling(tekst) if "fout" in k]
            if fouten:
                raise ValueError(
                    "In de kofferlijst klopt iets niet: " + "; ".join(fouten)
                    + '. Vul in als "naam=adres", bijvoorbeeld '
                      '"set=192.168.1.40, montage=192.168.1.41:8080".')
        if key in ("locatie_lat", "locatie_lon") and tekst:
            grens = "breedtegraad" if key == "locatie_lat" else "lengtegraad"
            try:
                getal = float(tekst.replace(",", "."))
            except ValueError as fout:
                raise ValueError(f"De {grens} moet een getal zijn, bijvoorbeeld 52.0907.") from fout
            if key == "locatie_lat" and not -90 <= getal <= 90:
                raise ValueError("De breedtegraad moet tussen -90 en 90 liggen.")
            if key == "locatie_lon" and not -180 <= getal <= 180:
                raise ValueError("De lengtegraad moet tussen -180 en 180 liggen.")
            # De komma wordt hier omgezet naar een punt: dat is de vorm die de rest van het programma
            # leest, en zo staat er in het instellingenbestand één vorm in plaats van twee.
            return tekst.replace(",", ".")
        return tekst

    def set(self, key: str, value) -> None:
        self.data[key] = self.validate(key, value)

    def update(self, *, rol: str | None = None, **waarden) -> None:
        # Het doel en de sleutel van deze koffer mogen alleen door een beheerder gezet worden: dat
        # bepaalt waarnaar de koffer praat, dus een niet-beheerder hoort hier niet aan te komen. De
        # weigering staat hier in de opslaglaag (en niet alleen op het scherm), zodat de regel ook
        # geldt voor elke andere weg die deze instellingen bewaart.
        self._controleer_kofferrechten(rol, waarden)
        # De plaats van de koffer wordt als paar gecontroleerd, vóór er iets bewaard wordt: een
        # breedtegraad zonder lengtegraad is geen plaats, en als dat stil blijft staan denkt de
        # gebruiker dat hij een locatie heeft terwijl het scherm geen afstand kan uitrekenen.
        self._controleer_locatie({**self.data, **waarden})
        for sleutel, waarde in waarden.items():
            self.set(sleutel, waarde)
        self.save()

    def _controleer_kofferrechten(self, rol: str | None, waarden: dict) -> None:
        """Weiger het doel of de sleutel van deze koffer aan een niet-beheerder."""
        geraakt = BEHEERDER_SLEUTELS.intersection(waarden)
        if not geraakt:
            return
        from applicatie.accounts import KOFFER_DOEL, can

        if rol is None or not can(rol, KOFFER_DOEL):
            raise PermissionError(KOFFER_DOEL_REGEL)

    def _controleer_locatie(self, bron: dict) -> None:
        """Toets de plaats van deze koffer als geheel: beide coördinaten, of geen van beide."""
        from applicatie.locatie import maak_locatie

        lat = str(bron.get("locatie_lat") or "").strip().replace(",", ".")
        lon = str(bron.get("locatie_lon") or "").strip().replace(",", ".")
        if bool(lat) != bool(lon):
            raise ValueError("Vul de breedtegraad én de lengtegraad in, of laat ze allebei leeg: "
                             "met één van de twee is er geen plaats en dus ook geen afstand.")
        if lat and lon:
            try:
                maak_locatie(lat=lat, lon=lon)
            except ValueError as fout:
                raise ValueError(f"De coördinaten van deze koffer kloppen niet: {fout}") from fout

    def as_dict(self) -> dict:
        return dict(self.data)

    def resolved_onedrive_root(self, detector=None) -> Path | None:
        """De ingestelde map, anders de automatisch gevonden OneDrive-map."""
        if detector is None:
            from doorgifte.onedrive import detect_onedrive_root

            detector = detect_onedrive_root
        ingesteld = self.data.get("onedrive_root") or ""
        if ingesteld:
            pad = Path(ingesteld).expanduser()
            return pad if pad.is_dir() else None
        return detector()
