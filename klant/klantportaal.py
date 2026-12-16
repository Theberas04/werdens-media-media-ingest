"""Klantportaal: één zelfstandige pagina die de klant zonder software kan openen.

De pagina komt uit een gecontroleerde kopie: het manifest is de bron, dus de
klant ziet precies wat er geleverd is en met welke controlewaarde. Er staat geen
enkele verwijzing naar internet in, geen javascript en geen extern beeldbestand,
zodat de pagina op elke computer en vanaf elke schijf werkt — ook zonder
verbinding. De klant kan de lijst afdrukken en ondertekenen.
"""
from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

MANIFEST = "WERDENS_MEDIA_SHA256.json"


def _veilig(tekst: object) -> str:
    """Zet tekst om naar HTML zonder dat een bestandsnaam iets kan uitvoeren."""
    return (str(tekst if tekst is not None else "")
            .replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
            .replace('"', "&quot;").replace("'", "&#39;"))


def _omvang(aantal: object) -> str:
    waarde = float(aantal or 0)
    for eenheid in ("B", "kB", "MB", "GB", "TB"):
        if waarde < 1024 or eenheid == "TB":
            return f"{int(waarde)} B" if eenheid == "B" else f"{waarde:.1f} {eenheid}"
        waarde /= 1024
    return f"{waarde:.1f} TB"


def _datum(iso: object) -> str:
    try:
        moment = datetime.fromisoformat(str(iso))
    except (TypeError, ValueError):
        return ""
    if moment.tzinfo is None:
        moment = moment.replace(tzinfo=timezone.utc)
    return moment.astimezone().strftime("%d-%m-%Y %H:%M")


def lees_manifest(kopie: str | Path) -> dict:
    """Lees het manifest van een gecontroleerde kopie."""
    map_ = Path(kopie).expanduser()
    if not map_.is_dir():
        raise ValueError(f"Geen bestaande map: {map_}")
    bestand = map_ / MANIFEST
    if not bestand.is_file():
        raise ValueError(f"Geen {MANIFEST} in {map_}; alleen een gecontroleerde kopie kan naar de klant.")
    inhoud = json.loads(bestand.read_text(encoding="utf-8"))
    if not isinstance(inhoud, dict) or not isinstance(inhoud.get("files"), list):
        raise ValueError("Het manifest heeft geen bestandslijst.")
    return inhoud


def portaal_html(kopie: str | Path, *, klant: str = "", productie: str = "",
                 controle: dict | None = None, organisatie: str = "Werdens Media") -> str:
    """Bouw de klantpagina als één stuk HTML.

    ``controle`` is het resultaat van ``verify_manifest`` als dat al gedraaid is;
    zonder dat wordt de status van het manifest zelf getoond.
    """
    manifest = lees_manifest(kopie)
    bestanden = manifest["files"]
    kaart = str(manifest.get("card_id") or "")
    titel = productie or str(manifest.get("shoot_label") or manifest.get("shoot") or "")
    if not klant:
        klant = str(manifest.get("client") or "")
    gemaakt = _datum(manifest.get("created_utc"))
    totaal = sum(int(item.get("size") or 0) for item in bestanden if isinstance(item, dict))
    if controle is None:
        status = "gecontroleerd bij het innemen"
        detail = "Deze kopie is na het schrijven teruggelezen en met het manifest vergeleken."
    else:
        goed = str(controle.get("status")) == "verified"
        status = "gecontroleerd opnieuw nagekeken" if goed else "let op: afwijking gevonden"
        detail = ("Alle bestanden komen overeen met het manifest." if goed
                  else str(controle.get("reason") or "Er is een verschil met het manifest."))

    regels = []
    for item in bestanden:
        if not isinstance(item, dict):
            continue
        regels.append(
            "      <tr><td>{pad}</td><td class=\"afstand\">{omvang}</td>"
            "<td class=\"code\">{hash}</td></tr>".format(
                pad=_veilig(item.get("path")),
                omvang=_veilig(_omvang(item.get("size"))),
                hash=_veilig(item.get("sha256"))))

    onderdelen = {
        "organisatie": _veilig(organisatie),
        "klant": _veilig(klant or "opdrachtgever"),
        "productie": _veilig(titel or "productie"),
        "kaart": _veilig(kaart or "onbekend"),
        "datum": _veilig(gemaakt or "onbekend"),
        "status": _veilig(status),
        "detail": _veilig(detail),
        "aantal": len([item for item in bestanden if isinstance(item, dict)]),
        "omvang": _veilig(_omvang(totaal)),
        "regels": "\n".join(regels),
    }
    return """<!DOCTYPE html>
<html lang="nl">
<head>
<meta charset="utf-8">
<title>Oplevering {productie} — {organisatie}</title>
<style>
  body {{ font-family: "Segoe UI", Calibri, sans-serif; color: #1d2634; margin: 0; padding: 32px; background: #f4f7fb; }}
  .kaart {{ background: #ffffff; border: 1px solid #d9e2ec; border-radius: 10px; padding: 28px; max-width: 940px; margin: 0 auto 18px; }}
  h1 {{ font-size: 22px; margin: 0 0 4px; }} h2 {{ font-size: 15px; margin: 26px 0 10px; color: #14304f; }}
  .kop {{ color: #55657f; font-size: 13px; letter-spacing: .08em; text-transform: uppercase; }}
  table {{ border-collapse: collapse; width: 100%; font-size: 12px; }}
  th, td {{ text-align: left; padding: 6px 8px; border-bottom: 1px solid #e6ecf3; }}
  th {{ background: #f0f5fa; font-size: 11px; text-transform: uppercase; letter-spacing: .05em; }}
  .code {{ font-family: Consolas, "DejaVu Sans Mono", monospace; font-size: 11px; word-break: break-all; }}
  .afstand {{ white-space: nowrap; }}
  .status {{ display: inline-block; padding: 3px 10px; border-radius: 12px; background: #e7f5ee; color: #1d7a4d; font-size: 12px; }}
  .vak {{ border: 1px dashed #b9c6d6; border-radius: 8px; padding: 14px; margin-top: 10px; font-size: 13px; }}
  .lijn {{ border-bottom: 1px solid #b9c6d6; height: 26px; margin: 10px 0; }}
  .voet {{ color: #55657f; font-size: 11px; text-align: center; }}
  @media print {{ body {{ background: #ffffff; padding: 0; }} .kaart {{ border: none; }} }}
</style>
</head>
<body>
  <div class="kaart">
    <div class="kop">{organisatie} · oplevering</div>
    <h1>{productie}</h1>
    <div class="kop">Klant: {klant} · Kaart: {kaart} · Ingenomen: {datum}</div>
    <p><span class="status">{status}</span> {detail}</p>
    <h2>Wat er is geleverd</h2>
    <p>{aantal} bestand(en), samen {omvang}. Hieronder staat elk bestand met de controlewaarde (SHA-256)
    waarmee je zelf kunt nagaan of je precies hetzelfde bestand hebt.</p>
  </div>
  <div class="kaart">
    <h2>Bestanden</h2>
    <table>
      <tr><th>Bestand</th><th>Grootte</th><th>Controlewaarde (SHA-256)</th></tr>
{regels}
    </table>
  </div>
  <div class="kaart">
    <h2>Zelf controleren</h2>
    <p>Met de controlewaarde kun je nagaan of een bestand precies is zoals het is aangeleverd. Op Windows
    kan dat met het programma <em>CertUtil</em>: open een opdrachtvenster in de map van het bestand en
    typ <span class="code">certutil -hashfile "bestandsnaam" SHA256</span>. De uitkomst hoort gelijk te
    zijn aan de waarde in de tabel. Klopt er iets niet, meld het dan voordat je het materiaal gebruikt.</p>
    <h2>Akkoord</h2>
    <div class="vak">
      <p>Hierbij verklaart de opdrachtgever het bovenstaande materiaal te hebben ontvangen en
      gecontroleerd.</p>
      <div class="lijn"></div>
      <p>Naam en handtekening · plaats en datum</p>
    </div>
  </div>
  <div class="voet">Deze pagina werkt zonder internet. Bewaar hem bij het materiaal; de controlewaarde
  hoort bij deze oplevering.</div>
</body>
</html>
""".format(**onderdelen)


def schrijf_portaal(kopie: str | Path, pad: str | Path, *, klant: str = "", productie: str = "",
                    organisatie: str = "Werdens Media", controle: dict | None = None) -> Path:
    """Schrijf de klantpagina naar een bestand."""
    bestemming = Path(pad)
    bestemming.parent.mkdir(parents=True, exist_ok=True)
    inhoud = portaal_html(kopie, klant=klant, productie=productie, organisatie=organisatie,
                          controle=controle)
    bestemming.write_text(inhoud, encoding="utf-8")
    return bestemming
