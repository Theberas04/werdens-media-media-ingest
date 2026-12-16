"""Een kleine PDF-schrijver zonder externe bibliotheken.

De innamesoftware moet een afleverbewijs kunnen maken op een machine waar niets
extra's is geïnstalleerd. Daarom schrijft deze module zelf een geldige PDF: A4,
twee lettertypen (gewoon en vet), tekst, horizontale lijnen, een tabel met
kolommen en eventueel één afbeelding per document.

Beperkingen met opzet: geen lettertype-insluiting (de standaardlettertypen van de
lezer worden gebruikt) en tekst in WinAnsi, zodat Nederlandse tekens als é en °
goed doorkomen.
"""
from __future__ import annotations

from pathlib import Path

A4_BREEDTE = 595.0
A4_HOOGTE = 842.0
MARGE = 56.0


def _pdf_tekst(tekst: str) -> bytes:
    """Zet tekst om naar PDF-tekst met WinAnsi-codering."""
    ruw = tekst.encode("cp1252", errors="replace")
    return ruw.replace(b"\\", b"\\\\").replace(b"(", b"\\(").replace(b")", b"\\)")


def _jpeg_van_pad(pad: str | Path) -> bytes | None:
    """Geef JPEG-bytes terug; converteer met Pillow als het een ander formaat is."""
    pad = Path(pad)
    if not pad.is_file():
        return None
    data = pad.read_bytes()
    if data[:3] == b"\xff\xd8\xff":
        return data
    try:  # Alleen als Pillow aanwezig is (in de pijplijn wel, in de app niet nodig).
        from io import BytesIO

        from PIL import Image

        with Image.open(pad) as beeld:
            omgezet = beeld.convert("RGB")
            buffer = BytesIO()
            omgezet.save(buffer, format="JPEG", quality=88)
            return buffer.getvalue()
    except Exception:
        return None


class PdfDocument:
    """Bouwt stap voor stap een PDF-document op."""

    def __init__(self, titel: str = "Document"):
        self.titel = titel
        self.paginas: list[list[bytes]] = []
        self.afbeeldingen: list[dict] = []
        self._nieuwe_pagina()

    # ---------- opbouw ----------

    def _nieuwe_pagina(self) -> None:
        self.paginas.append([])
        self.y = A4_HOOGTE - MARGE
        self.links = MARGE
        self.breedte = A4_BREEDTE - 2 * MARGE

    def _ruimte(self, hoogte: float) -> None:
        if self.y - hoogte < MARGE:
            self._nieuwe_pagina()

    def _tekst_op(self, x: float, y: float, tekst: str, *, grootte: float = 10.0,
                  vet: bool = False) -> None:
        lettertype = "/F2" if vet else "/F1"
        self.paginas[-1].append(
            f"BT {lettertype} {grootte:.1f} Tf {x:.2f} {y:.2f} Td ({tekst}) Tj ET".encode("latin-1"))

    def kop(self, tekst: str, *, grootte: float = 18.0) -> None:
        self._ruimte(grootte + 14)
        self.y -= grootte + 8
        self._tekst_op(self.links, self.y, _pdf_tekst(tekst).decode("latin-1"), grootte=grootte, vet=True)

    def regel(self, tekst: str, *, grootte: float = 10.0, vet: bool = False, inspring: float = 0.0,
              ruimte_na: float = 4.0) -> None:
        self._ruimte(grootte + ruimte_na)
        self.y -= grootte + 2
        self._tekst_op(self.links + inspring, self.y, _pdf_tekst(tekst).decode("latin-1"),
                       grootte=grootte, vet=vet)
        self.y -= ruimte_na

    def alinea(self, tekst: str, *, grootte: float = 10.0, ruimte_na: float = 6.0) -> None:
        for regel in self._breek(tekst, grootte):
            self.regel(regel, grootte=grootte, ruimte_na=1.0)
        self.y -= ruimte_na

    def lijn(self, ruimte_na: float = 6.0) -> None:
        self._ruimte(ruimte_na + 4)
        y = self.y - 2
        self.paginas[-1].append(
            f"0.7 0.7 0.7 RG 0.8 w {self.links:.2f} {y:.2f} m "
            f"{self.links + self.breedte:.2f} {y:.2f} l S".encode("latin-1"))
        self.y = y - ruimte_na

    def ruimte(self, hoogte: float = 8.0) -> None:
        self.y -= hoogte

    def pagina_einde(self) -> None:
        self._nieuwe_pagina()

    # ---------- tabel ----------

    def tabel(self, koppen: list[str], rijen: list[list[str]], *, breedtes: list[float] | None = None,
              grootte: float = 8.5, maximaal: int | None = None, rest_tekst: str = "") -> None:
        if breedtes is None:
            deel = self.breedte / max(1, len(koppen))
            breedtes = [deel] * len(koppen)
        self._ruimte(grootte + 8)
        x = self.links
        for kop, breedte in zip(koppen, breedtes):
            self._tekst_op(x, self.y - grootte, _pdf_tekst(kop).decode("latin-1"),
                           grootte=grootte, vet=True)
            x += breedte
        self.y -= grootte + 4
        self.lijn(ruimte_na=2.0)
        getoond = 0
        for rij in rijen:
            if maximaal is not None and getoond >= maximaal:
                break
            self._ruimte(grootte + 6)
            x = self.links
            for waarde, breedte in zip(rij, breedtes):
                tekst = self._kort(waarde, breedte, grootte)
                self._tekst_op(x, self.y - grootte, _pdf_tekst(tekst).decode("latin-1"), grootte=grootte)
                x += breedte
            self.y -= grootte + 4
            getoond += 1
        if maximaal is not None and len(rijen) > maximaal and rest_tekst:
            self.regel(rest_tekst, grootte=grootte)
        self.y -= 4

    # ---------- afbeelding ----------

    def afbeelding(self, pad: str | Path, *, breedte: float | None = None) -> bool:
        """Zet een JPEG- of PNG-afbeelding in het document; False als dat niet lukt."""
        jpeg = _jpeg_van_pad(pad)
        if not jpeg:
            return False
        pixels = self._jpeg_maten(jpeg)
        if pixels is None:
            return False
        breedte_px, hoogte_px = pixels
        doel_breedte = min(breedte or self.breedte, self.breedte)
        doel_hoogte = doel_breedte * hoogte_px / breedte_px
        naam = f"Beeld{len(self.afbeeldingen) + 1}"
        self.afbeeldingen.append({"naam": naam, "data": jpeg, "breedte": breedte_px,
                                  "hoogte": hoogte_px})
        self._ruimte(doel_hoogte + 8)
        y = self.y - doel_hoogte
        self.paginas[-1].append(
            f"q {doel_breedte:.2f} 0 0 {doel_hoogte:.2f} {self.links:.2f} {y:.2f} cm /{naam} Do Q".encode("latin-1"))
        self.y = y - 10
        return True

    # ---------- hulpjes ----------

    def _kort(self, tekst: str, breedte: float, grootte: float) -> str:
        tekens = max(1, int(breedte / (grootte * 0.5)))
        tekst = tekst or ""
        return tekst if len(tekst) <= tekens else tekst[: tekens - 1] + "…"

    def _breek(self, tekst: str, grootte: float) -> list[str]:
        tekens = max(20, int(self.breedte / (grootte * 0.5)))
        regels: list[str] = []
        for alinea in tekst.split("\n"):
            woorden = alinea.split()
            huidig = ""
            for woord in woorden:
                kandidaat = f"{huidig} {woord}".strip()
                if len(kandidaat) > tekens and huidig:
                    regels.append(huidig)
                    huidig = woord
                else:
                    huidig = kandidaat
            regels.append(huidig)
        return regels

    @staticmethod
    def _jpeg_maten(data: bytes) -> tuple[int, int] | None:
        """Lees breedte en hoogte uit de JPEG-kop."""
        index = 2
        lengte = len(data)
        while index + 9 < lengte:
            if data[index] != 0xFF:
                index += 1
                continue
            marker = data[index + 1]
            if marker in (0xD8, 0xD9) or 0xD0 <= marker <= 0xD7:
                index += 2
                continue
            blok = int.from_bytes(data[index + 2:index + 4], "big")
            if 0xC0 <= marker <= 0xCF and marker not in (0xC4, 0xC8, 0xCC):
                hoogte = int.from_bytes(data[index + 5:index + 7], "big")
                breedte = int.from_bytes(data[index + 7:index + 9], "big")
                return breedte, hoogte
            index += 2 + blok
        return None

    # ---------- opslaan ----------

    def opslaan(self, pad: str | Path) -> Path:
        pad = Path(pad)
        pad.parent.mkdir(parents=True, exist_ok=True)
        objecten: list[bytes] = []

        def voeg(inhoud: bytes) -> int:
            objecten.append(inhoud)
            return len(objecten)

        lettertypen = voeg(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica "
                           b"/Encoding /WinAnsiEncoding >>")
        vet = voeg(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold "
                   b"/Encoding /WinAnsiEncoding >>")

        beeld_namen: dict[str, str] = {}
        for beeld in self.afbeeldingen:
            nummer = voeg(
                f"<< /Type /XObject /Subtype /Image /Width {beeld['breedte']} "
                f"/Height {beeld['hoogte']} /ColorSpace /DeviceRGB /BitsPerComponent 8 "
                f"/Filter /DCTDecode /Length {len(beeld['data'])} >>\nstream\n".encode("latin-1")
                + beeld["data"] + b"\nendstream")
            beeld_namen[beeld["naam"]] = f"{nummer} 0 R"

        xobject = ""
        if beeld_namen:
            binnen = " ".join(f"/{naam} {verwijzing}" for naam, verwijzing in beeld_namen.items())
            xobject = f"/XObject << {binnen} >> "

        paginas_nummers: list[int] = []
        for inhoud in self.paginas:
            stroom = b"\n".join(inhoud) + b"\n"
            inhoud_nummer = voeg(
                f"<< /Length {len(stroom)} >>\nstream\n".encode("latin-1") + stroom + b"endstream")
            paginas_nummers.append(voeg(
                f"<< /Type /Page /Parent 0 0 R /MediaBox [0 0 {A4_BREEDTE:.0f} {A4_HOOGTE:.0f}] "
                f"/Resources << /Font << /F1 {lettertypen} 0 R /F2 {vet} 0 R >> {xobject}>> "
                f"/Contents {inhoud_nummer} 0 R >>".encode("latin-1")))

        paginas_obj = voeg(
            f"<< /Type /Pages /Count {len(paginas_nummers)} /Kids ["
            f"{' '.join(f'{nummer} 0 R' for nummer in paginas_nummers)}] >>".encode("latin-1"))
        catalogus = voeg(f"<< /Type /Catalog /Pages {paginas_obj} 0 R >>".encode("latin-1"))

        # De verwijzing /Parent 0 0 R in de pagina's rechtzetten naar het echte paginanummer.
        for nummer in paginas_nummers:
            objecten[nummer - 1] = objecten[nummer - 1].replace(b"/Parent 0 0 R",
                                                                f"/Parent {paginas_obj} 0 R".encode("latin-1"))

        uit = bytearray(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n")
        offsets = [0]
        for index, inhoud in enumerate(objecten, start=1):
            offsets.append(len(uit))
            uit += f"{index} 0 obj\n".encode("latin-1") + inhoud + b"\nendobj\n"
        kruisverwijzing = len(uit)
        uit += f"xref\n0 {len(objecten) + 1}\n".encode("latin-1")
        uit += b"0000000000 65535 f \n"
        for offset in offsets[1:]:
            uit += f"{offset:010d} 00000 n \n".encode("latin-1")
        uit += (f"trailer\n<< /Size {len(objecten) + 1} /Root {catalogus} 0 R >>\n"
                f"startxref\n{kruisverwijzing}\n%%EOF\n").encode("latin-1")
        pad.write_bytes(bytes(uit))
        return pad
