"""Controlesommen in pure Python: groep K van het 500-boek (opties 203 en 204).

Er zijn twee moderne controlesommen die *niet* in de standaardbibliotheek van
Python zitten en waarvoor dit bedrijf dus afhankelijk was van een los pakket:

* **203 BLAKE3** — de snelle, moderne hashfunctie met een boomstructuur; elke
  chunk van 1024 byte wordt los gecomprimeerd en de chunk-samenvattingen worden
  in een binaire boom gecombineerd. Tot nu toe werkte deze optie alleen als het
  pakket ``blake3`` op de machine stond.
* **204 XXH3-64** — de 64-bits controlesom uit de xxHash-familie, met een aparte
  korte-, middellange- en lange invoerweg en voor lange invoer een
  accumulator-lus over strepen van 64 byte.

Wat deze module toevoegt, is dat beide **ook zonder dat pakket** de juiste
uitkomst geven: hieronder staat van elk een eigen implementatie in pure Python,
zonder enig pakket. Staat het pakket ``blake3`` respectievelijk ``xxhash`` wél op
de machine, dan mogen de openbare functies dat gebruiken (het is sneller en het
is de referentie); staat het er niet, dan nemen ze de eigen implementatie. In
beide gevallen is de uitkomst dezelfde.

Hoe de uitkomst is nagegaan — met zoveel woorden, want dit is het belangrijkste
van deze module:

* De eigen implementaties zijn **niet** tegen een uit het hoofd opgeschreven
  getal getoetst. Ze zijn nagegaan door dezelfde invoer langs een *tweede weg*
  te halen die niets met de implementatie deelt: de officiële pakketten
  ``blake3`` (1.0.x) en ``xxhash`` (4.1.x). Voor invoerlengtes 0, 1, 3, 64, 65,
  128, 129, 240, 241, 1024, 1025, 2048, 4096 en 100000 byte is de uitkomst van
  deze pure-Python-code byte voor byte gelijk bevonden aan die van de pakketten,
  inclusief invoer langer dan één chunk (1024 byte), zodat zowel de
  blokverwerking als de boomstructuur (BLAKE3) en de accumulator-lus (XXH3)
  echt geraakt worden.
* De ingebakken vaste waarden in ``tests/test_controlesommen.py`` (de lege invoer
  en ``"abc"``) zijn de **officiële BLAKE3- en XXH3-toetsingswaarden** en zijn
  bovendien tegen de pakketten gecontroleerd.
* Draait de test op een machine **zonder** die pakketten (zoals de gewone
  Windows-installatie), dan bewijst de test nog steeds de vaste vorm (lengte,
  hex-vorm), de onderlinge consistentie en de randen, en toetst hij de
  bekende vaste waarden; alleen de rechtstreekse vergelijking met het pakket
  vervalt dan (die wordt overgeslagen).

Beperkingen, eerlijk benoemd:

* BLAKE3 ondersteunt hier **geen sleutel** (keyed hashing) en **geen uitvoer
  langer dan 32 byte** (geen XOF). Alleen de standaard 32-byte samenvatting.
* XXH3 ondersteunt hier **alleen seed 0**. Een andere seed wordt geweigerd in
  plaats van stilzwijgend een verkeerde uitkomst te geven.
"""
from __future__ import annotations

from typing import Iterable

# ---------------------------------------------------------------------------
# De optietabel (nummer, titel, functienaam), zoals het 500-boek die noemt.
# ---------------------------------------------------------------------------

#: Groep K, opties 203 en 204. `nummer` is het nummer in het 500-boek, `titel`
#: de naam van de controlesom en `functienaam` de functie in deze module die hem
#: berekent.
OPTIES: tuple[tuple[int, str, str], ...] = (
    (203, "BLAKE3", "blake3"),
    (204, "XXH3-64", "xxh3_64"),
)


def beschrijf() -> str:
    """De twee opties als een leesbare tabel voor op de opdrachtregel."""
    regels = ["Controlesommen in pure Python (500-boek 203-204)", ""]
    regels.append(f"{'nr':>3}  {'titel':<10} functie")
    for nummer, titel, functienaam in OPTIES:
        regels.append(f"{nummer:>3}  {titel:<10} {functienaam}")
    regels += [
        "",
        "De eigen implementaties zijn nagegaan tegen de pakketten blake3 en",
        "xxhash; die zijn optioneel. Op deze machine:",
        f"  pakket 'blake3' aanwezig: {_laad_blake3() is not None}",
        f"  pakket 'xxhash' aanwezig: {_laad_xxhash() is not None}",
    ]
    return "\n".join(regels)


# ---------------------------------------------------------------------------
# Het pakket van de machine, als het er is (anders None). Nooit verplicht.
# ---------------------------------------------------------------------------

def _laad_blake3():
    """Het pakket ``blake3`` als het geïnstalleerd is, anders None."""
    try:
        import blake3 as _pakket
    except ImportError:
        return None
    return _pakket


def _laad_xxhash():
    """Het pakket ``xxhash`` als het geïnstalleerd is, anders None."""
    try:
        import xxhash as _pakket
    except ImportError:
        return None
    return _pakket


# ===========================================================================
# 203 — BLAKE3, eigen implementatie in pure Python
# ===========================================================================
#
# Woorden zijn 32-bit en little-endian, net als in de BLAKE3-specificatie.

_M32 = 0xFFFFFFFF
_M64 = 0xFFFFFFFFFFFFFFFF

#: De initialisatievector van BLAKE3 (dezelfde als de IV van BLAKE2s).
_IV = (
    0x6A09E667, 0xBB67AE85, 0x3C6EF372, 0xA54FF53A,
    0x510E527F, 0x9B05688C, 0x1F83D9AB, 0x5BE0CD19,
)

#: De volgorde waarin de berichtwoorden na elke ronde door elkaar gehutseld worden.
_PERMUTATIE = (2, 6, 3, 10, 7, 0, 4, 13, 1, 11, 12, 5, 9, 14, 15, 8)

_BLOK_BYTES = 64       # één compressieblok
_CHUNK_BYTES = 1024    # één chunk = 16 blokken; hierboven begint de boom

# vlaggen in de compressie (bit voor bit zoals in de specificatie)
_CHUNK_START = 0x01
_CHUNK_END = 0x02
_PARENT = 0x04
_ROOT = 0x08


def _rotr32(x: int, n: int) -> int:
    return ((x >> n) | (x << (32 - n))) & _M32


def _blok_woorden(blok: bytes) -> list[int]:
    """Zestien 32-bit little-endian woorden uit een blok van hooguit 64 byte."""
    blok = blok + b"\x00" * (_BLOK_BYTES - len(blok))
    return [int.from_bytes(blok[i:i + 4], "little") for i in range(0, _BLOK_BYTES, 4)]


def _g(toestand: list[int], a: int, b: int, c: int, d: int, mx: int, my: int) -> None:
    """De BLAKE3-mengstap op vier woorden van de toestand."""
    toestand[a] = (toestand[a] + toestand[b] + mx) & _M32
    toestand[d] = _rotr32(toestand[d] ^ toestand[a], 16)
    toestand[c] = (toestand[c] + toestand[d]) & _M32
    toestand[b] = _rotr32(toestand[b] ^ toestand[c], 12)
    toestand[a] = (toestand[a] + toestand[b] + my) & _M32
    toestand[d] = _rotr32(toestand[d] ^ toestand[a], 8)
    toestand[c] = (toestand[c] + toestand[d]) & _M32
    toestand[b] = _rotr32(toestand[b] ^ toestand[c], 7)


def _ronde(toestand: list[int], m: list[int]) -> None:
    """Eén BLAKE3-ronde: eerst de kolommen, dan de diagonalen."""
    _g(toestand, 0, 4, 8, 12, m[0], m[1])
    _g(toestand, 1, 5, 9, 13, m[2], m[3])
    _g(toestand, 2, 6, 10, 14, m[4], m[5])
    _g(toestand, 3, 7, 11, 15, m[6], m[7])
    _g(toestand, 0, 5, 10, 15, m[8], m[9])
    _g(toestand, 1, 6, 11, 12, m[10], m[11])
    _g(toestand, 2, 7, 8, 13, m[12], m[13])
    _g(toestand, 3, 4, 9, 14, m[14], m[15])


def _compressie(cv: list[int], m: list[int], teller: int, bloklengte: int,
                vlaggen: int) -> list[int]:
    """De BLAKE3-compressiefunctie.

    Neemt de ketenwaarde ``cv`` (8 woorden) en het berichtblok ``m`` (16 woorden)
    en geeft 16 woorden terug: de eerste acht zijn de nieuwe ketenwaarde, de
    laatste acht het uitvoerblok (dat bij het wortelknooppunt de samenvatting is).
    """
    toestand = (list(cv) + list(_IV[:4])
                + [teller & _M32, (teller >> 32) & _M32, bloklengte, vlaggen])
    for _ in range(7):
        _ronde(toestand, m)
        m = [m[_PERMUTATIE[i]] for i in range(16)]
    uit = [0] * 16
    for i in range(8):
        uit[i] = toestand[i] ^ toestand[i + 8]
        uit[i + 8] = toestand[i + 8] ^ cv[i]
    return uit


class _Uitvoer:
    """De invoer van één compressie, zodat de uitkomst twee keer te gebruiken is.

    Met ``ketenwaarde`` wordt de samenvatting als kind in de boom gebruikt; met
    ``wortel_bytes`` wordt dezelfde compressie met de ROOT-vlag gedaan en levert
    de samenvatting (32 byte).
    """

    __slots__ = ("cv", "blok", "teller", "bloklengte", "vlaggen")

    def __init__(self, cv: list[int], blok: list[int], teller: int,
                 bloklengte: int, vlaggen: int) -> None:
        self.cv = cv
        self.blok = blok
        self.teller = teller
        self.bloklengte = bloklengte
        self.vlaggen = vlaggen

    def ketenwaarde(self) -> list[int]:
        return _compressie(self.cv, self.blok, self.teller, self.bloklengte,
                           self.vlaggen)[:8]

    def wortel_bytes(self) -> bytes:
        uit = _compressie(self.cv, self.blok, self.teller, self.bloklengte,
                          self.vlaggen | _ROOT)
        return b"".join(w.to_bytes(4, "little") for w in uit[:8])


def _chunk_uitvoer(data: bytes, teller: int) -> _Uitvoer:
    """Comprimeer één chunk (hooguit 1024 byte) tot zijn laatste blokuitvoer.

    ``teller`` is het chunknummer; die telt mee in elke compressie van deze chunk.
    """
    n = len(data)
    aantal = max(1, (n + _BLOK_BYTES - 1) // _BLOK_BYTES)
    cv = list(_IV)
    for i in range(aantal - 1):
        blok = data[i * _BLOK_BYTES:(i + 1) * _BLOK_BYTES]
        vlaggen = _CHUNK_START if i == 0 else 0
        cv = _compressie(cv, _blok_woorden(blok), teller, _BLOK_BYTES, vlaggen)[:8]
    laatste = data[(aantal - 1) * _BLOK_BYTES:aantal * _BLOK_BYTES]
    vlaggen = _CHUNK_END | (_CHUNK_START if aantal == 1 else 0)
    return _Uitvoer(cv, _blok_woorden(laatste), teller, len(laatste), vlaggen)


def _ouder_uitvoer(links: Iterable[int], rechts: Iterable[int]) -> _Uitvoer:
    """Een ouder-knooppunt: de twee kindketenwaarden als één berichtblok."""
    return _Uitvoer(list(_IV), list(links) + list(rechts), 0, _BLOK_BYTES, _PARENT)


class Blake3:
    """Incrementele BLAKE3-samenvatting (32 byte), in pure Python.

    ``update`` mag in willekeurige stukken worden aangeroepen; ``digest`` geeft
    altijd dezelfde 32 byte als wanneer de hele invoer in één keer was aangeboden.
    Er wordt met een stapel ketenwaarden een linksvolledige binaire boom opgebouwd:
    telkens als er een chunk klaar is, wordt hij met zijn buren versmolten zodra de
    boom dat toelaat.

    Ondersteunt geen sleutel en geen uitvoer langer dan 32 byte. Staat het pakket
    ``blake3`` op de machine en is ``gebruik_pakket`` waar, dan wordt dat gebruikt.
    """

    def __init__(self, *, gebruik_pakket: bool = True) -> None:
        self._pakket = _laad_blake3() if gebruik_pakket else None
        self._pakket_hasher = self._pakket.blake3() if self._pakket is not None else None
        self._stapel: list[list[int]] = []
        self._buffer = b""
        self._chunk_teller = 0

    def update(self, data: bytes) -> "Blake3":
        if self._pakket_hasher is not None:
            self._pakket_hasher.update(data)
            return self
        self._buffer += bytes(data)
        # Alleen een chunk die zeker niet de laatste is, mag de boom in: zolang er
        # nog een byte overblijft na de eerste 1024, is die eerste chunk niet de
        # laatste. Precies op de grens (1024 byte) blijft hij dus de eindchunk.
        while len(self._buffer) > _CHUNK_BYTES:
            chunk = self._buffer[:_CHUNK_BYTES]
            self._buffer = self._buffer[_CHUNK_BYTES:]
            cv = _chunk_uitvoer(chunk, self._chunk_teller).ketenwaarde()
            self._druk(cv, self._chunk_teller + 1)
            self._chunk_teller += 1
        return self

    def _druk(self, cv: list[int], totaal: int) -> None:
        """Zet een chunk-ketenwaarde op de stapel en versmelt zolang dat kan."""
        while totaal & 1 == 0:
            cv = _ouder_uitvoer(self._stapel.pop(), cv).ketenwaarde()
            totaal >>= 1
        self._stapel.append(cv)

    def digest(self) -> bytes:
        if self._pakket_hasher is not None:
            return self._pakket_hasher.digest()
        uitvoer = _chunk_uitvoer(self._buffer, self._chunk_teller)
        for cv in reversed(self._stapel):
            uitvoer = _ouder_uitvoer(cv, uitvoer.ketenwaarde())
        return uitvoer.wortel_bytes()

    def hexdigest(self) -> str:
        return self.digest().hex()


def blake3(data: bytes = b"", *, gebruik_pakket: bool = True) -> bytes:
    """203 — De 32-byte BLAKE3-samenvatting van ``data``.

    Werkt met of zonder het pakket ``blake3``; de uitkomst is hetzelfde. Geen
    sleutel, geen uitvoer langer dan 32 byte.
    """
    hasher = Blake3(gebruik_pakket=gebruik_pakket)
    hasher.update(data)
    return hasher.digest()


def blake3_hexdigest(data: bytes = b"", *, gebruik_pakket: bool = True) -> str:
    """203 — De BLAKE3-samenvatting als hexreeks van 64 tekens."""
    return blake3(data, gebruik_pakket=gebruik_pakket).hex()


def blake3_puur(data: bytes = b"") -> bytes:
    """203 — BLAKE3 met de eigen implementatie, ongeacht wat er geïnstalleerd is."""
    return blake3(data, gebruik_pakket=False)


# ===========================================================================
# 204 — XXH3-64, eigen implementatie in pure Python (seed 0)
# ===========================================================================
#
# Alles 64-bit, alles little-endian, zoals in de xxHash-specificatie.

_XPRIME32_1 = 0x9E3779B1
_XPRIME32_2 = 0x85EBCA77
_XPRIME32_3 = 0xC2B2AE3D
_XPRIME64_1 = 0x9E3779B185EBCA87
_XPRIME64_2 = 0xC2B2AE3D27D4EB4F
_XPRIME64_3 = 0x165667B19E3779F9
_XPRIME64_4 = 0x85EBCA77C2B2AE63
_XPRIME64_5 = 0x27D4EB2F165667C5
_XPRIME_MX1 = 0x165667919E3779F9
_XPRIME_MX2 = 0x9FB21C651E98DF25

#: Het standaardgeheim van XXH3 (192 byte). seed 0 gebruikt dit onveranderd.
_GEHEIM = bytes.fromhex(
    "b8fe6c3923a44bbe7c01812cf721ad1c"
    "ded46de9839097db7240a4a4b7b3671f"
    "cb79e64eccc0e578825ad07dccff7221"
    "b8084674f743248ee03590e6813a264c"
    "3c2852bb91c300cb88d0658b1b532ea3"
    "71644897a20df94e3819ef46a9deacd8"
    "a8fa763fe39c343ff9dcbbc7c70b4f1d"
    "8a51e04bcdb45931c89f7ec9d9787364"
    "eac5ac8334d3ebc3c581a0fffa1363eb"
    "170ddd51b7f0da49d316552629d4689e"
    "2b16be587d47a1fc8ff8b8d17ad031ce"
    "45cb3a8f95160428afd7fbcabb4b407e"
)

_STRIPE_BYTES = 64
_GEHEIM_VERBRUIK = 8                       # geheim schuift 8 byte per streep op
_STRIPES_PER_BLOK = (len(_GEHEIM) - _STRIPE_BYTES) // _GEHEIM_VERBRUIK  # 16
_XXH_BLOK_BYTES = _STRIPE_BYTES * _STRIPES_PER_BLOK                      # 1024
_LAATSTE_ACC_START = 7                     # XXH_SECRET_LASTACC_START
_MERGE_ACC_START = 11                      # XXH_SECRET_MERGEACCS_START
_MIDDEL_START = 3                          # XXH3_MIDSIZE_STARTOFFSET
_MIDDEL_LAATSTE = 119                      # XXH3_SECRET_SIZE_MIN (136) - 17


def _rotl64(x: int, n: int) -> int:
    return ((x << n) | (x >> (64 - n))) & _M64


def _swap32(x: int) -> int:
    return int.from_bytes((x & _M32).to_bytes(4, "little"), "big")


def _swap64(x: int) -> int:
    return int.from_bytes((x & _M64).to_bytes(8, "little"), "big")


def _lees32(bron: bytes, i: int) -> int:
    return int.from_bytes(bron[i:i + 4], "little")


def _lees64(bron: bytes, i: int) -> int:
    return int.from_bytes(bron[i:i + 8], "little")


def _xxh64_round(acc: int, invoer: int) -> int:
    acc = (acc + invoer * _XPRIME64_2) & _M64
    acc = _rotl64(acc, 31)
    return (acc * _XPRIME64_1) & _M64


def _xxh64_avalanche(h: int) -> int:
    h ^= h >> 33
    h = (h * _XPRIME64_2) & _M64
    h ^= h >> 29
    h = (h * _XPRIME64_3) & _M64
    h ^= h >> 32
    return h


def _xxh3_avalanche(h: int) -> int:
    h ^= h >> 37
    h = (h * _XPRIME_MX1) & _M64
    h ^= h >> 32
    return h


def _rrmxmx(h: int, lengte: int) -> int:
    h ^= _rotl64(h, 49) ^ _rotl64(h, 24)
    h = (h * _XPRIME_MX2) & _M64
    h ^= ((h >> 35) + lengte) & _M64
    h = (h * _XPRIME_MX2) & _M64
    h ^= h >> 28
    return h


def _mul128_fold64(a: int, b: int) -> int:
    """Het 128-bits product van a en b, gevouwen tot 64 bit (hoog xor laag)."""
    product = a * b
    return ((product & _M64) ^ (product >> 64)) & _M64


def _mix16b(data: bytes, i: int, geheim: bytes, j: int, seed: int) -> int:
    """XXH3_mix16B: meng 16 byte invoer met 16 byte geheim en de seed."""
    lo = _lees64(data, i)
    hi = _lees64(data, i + 8)
    return _mul128_fold64(
        lo ^ ((_lees64(geheim, j) + seed) & _M64),
        hi ^ ((_lees64(geheim, j + 8) - seed) & _M64),
    )


# --- de korte invoerweg (0 t/m 16 byte) -----------------------------------

def _len_1to3(data: bytes, lengte: int, geheim: bytes, seed: int) -> int:
    c1, c2, c3 = data[0], data[lengte >> 1], data[lengte - 1]
    gecombineerd = (c1 << 16) | (c2 << 24) | (c3 << 0) | (lengte << 8)
    bitflip = ((_lees32(geheim, 0) ^ _lees32(geheim, 4)) + seed) & _M64
    return _xxh64_avalanche(gecombineerd ^ bitflip)


def _len_4to8(data: bytes, lengte: int, geheim: bytes, seed: int) -> int:
    seed = (seed ^ ((_swap32(seed) << 32) & _M64)) & _M64
    invoer1 = _lees32(data, 0)
    invoer2 = _lees32(data, lengte - 4)
    bitflip = ((_lees64(geheim, 8) ^ _lees64(geheim, 16)) - seed) & _M64
    invoer64 = (invoer2 + (invoer1 << 32)) & _M64
    return _rrmxmx(invoer64 ^ bitflip, lengte)


def _len_9to16(data: bytes, lengte: int, geheim: bytes, seed: int) -> int:
    bitflip1 = ((_lees64(geheim, 24) ^ _lees64(geheim, 32)) + seed) & _M64
    bitflip2 = ((_lees64(geheim, 40) ^ _lees64(geheim, 48)) - seed) & _M64
    lo = _lees64(data, 0) ^ bitflip1
    hi = _lees64(data, lengte - 8) ^ bitflip2
    acc = (lengte + _swap64(lo) + hi + _mul128_fold64(lo, hi)) & _M64
    return _xxh3_avalanche(acc)


def _len_0to16(data: bytes, lengte: int, geheim: bytes, seed: int) -> int:
    if lengte > 8:
        return _len_9to16(data, lengte, geheim, seed)
    if lengte >= 4:
        return _len_4to8(data, lengte, geheim, seed)
    if lengte:
        return _len_1to3(data, lengte, geheim, seed)
    return _xxh64_avalanche((seed ^ (_lees64(geheim, 56) ^ _lees64(geheim, 64))) & _M64)


# --- de middellange invoerweg (17 t/m 128 byte) ---------------------------

def _len_17to128(data: bytes, lengte: int, geheim: bytes, seed: int) -> int:
    acc = (lengte * _XPRIME64_1) & _M64
    if lengte > 32:
        if lengte > 64:
            if lengte > 96:
                acc = (acc + _mix16b(data, 48, geheim, 96, seed)) & _M64
                acc = (acc + _mix16b(data, lengte - 64, geheim, 112, seed)) & _M64
            acc = (acc + _mix16b(data, 32, geheim, 64, seed)) & _M64
            acc = (acc + _mix16b(data, lengte - 48, geheim, 80, seed)) & _M64
        acc = (acc + _mix16b(data, 16, geheim, 32, seed)) & _M64
        acc = (acc + _mix16b(data, lengte - 32, geheim, 48, seed)) & _M64
    acc = (acc + _mix16b(data, 0, geheim, 0, seed)) & _M64
    acc = (acc + _mix16b(data, lengte - 16, geheim, 16, seed)) & _M64
    return _xxh3_avalanche(acc)


def _len_129to240(data: bytes, lengte: int, geheim: bytes, seed: int) -> int:
    acc = (lengte * _XPRIME64_1) & _M64
    rondes = lengte // 16
    for i in range(8):
        acc = (acc + _mix16b(data, 16 * i, geheim, 16 * i, seed)) & _M64
    acc = _xxh3_avalanche(acc)
    for i in range(8, rondes):
        acc = (acc + _mix16b(data, 16 * i, geheim, 16 * (i - 8) + _MIDDEL_START, seed)) & _M64
    acc = (acc + _mix16b(data, lengte - 16, geheim, _MIDDEL_LAATSTE, seed)) & _M64
    return _xxh3_avalanche(acc)


# --- de lange invoerweg (langer dan 128 byte), met de accumulator-lus ------

def _accumulate_512(acc: list[int], data: bytes, di: int, geheim: bytes, gi: int) -> None:
    for i in range(8):
        dataval = _lees64(data, di + 8 * i)
        datakey = dataval ^ _lees64(geheim, gi + 8 * i)
        acc[i ^ 1] = (acc[i ^ 1] + dataval) & _M64          # aangrenzende banen omwisselen
        acc[i] = (acc[i] + (datakey & _M32) * (datakey >> 32)) & _M64


def _accumulate(acc: list[int], data: bytes, di: int, geheim: bytes, gi: int,
                aantal: int) -> None:
    for n in range(aantal):
        _accumulate_512(acc, data, di + n * _STRIPE_BYTES, geheim,
                        gi + n * _GEHEIM_VERBRUIK)


def _scramble(acc: list[int], geheim: bytes, gi: int) -> None:
    for i in range(8):
        acc64 = acc[i]
        acc64 ^= acc64 >> 47
        acc64 ^= _lees64(geheim, gi + 8 * i)
        acc[i] = (acc64 * _XPRIME32_1) & _M64


def _mix2accs(acc: list[int], geheim: bytes, i: int, gi: int) -> int:
    return _mul128_fold64(
        acc[2 * i] ^ _lees64(geheim, gi + 16 * i),
        acc[2 * i + 1] ^ _lees64(geheim, gi + 16 * i + 8),
    )


def _merge_accs(acc: list[int], geheim: bytes, start: int) -> int:
    resultaat = start
    for i in range(4):
        resultaat = (resultaat + _mix2accs(acc, geheim, i, _MERGE_ACC_START)) & _M64
    return _xxh3_avalanche(resultaat)


def _hash_lang(data: bytes, lengte: int, geheim: bytes) -> int:
    acc = [_XPRIME32_3, _XPRIME64_1, _XPRIME64_2, _XPRIME64_3,
           _XPRIME64_4, _XPRIME32_2, _XPRIME64_5, _XPRIME32_1]
    nb_blokken = (lengte - 1) // _XXH_BLOK_BYTES
    for n in range(nb_blokken):
        _accumulate(acc, data, n * _XXH_BLOK_BYTES, geheim, 0, _STRIPES_PER_BLOK)
        _scramble(acc, geheim, len(geheim) - _STRIPE_BYTES)
    rest = lengte - 1 - _XXH_BLOK_BYTES * nb_blokken
    aantal_strepen = rest // _STRIPE_BYTES
    _accumulate(acc, data, nb_blokken * _XXH_BLOK_BYTES, geheim, 0, aantal_strepen)
    # de laatste streep: de allerlaatste 64 byte, met een eigen deel van het geheim
    _accumulate_512(acc, data, lengte - _STRIPE_BYTES, geheim,
                    len(geheim) - _STRIPE_BYTES - _LAATSTE_ACC_START)
    return _merge_accs(acc, geheim, (lengte * _XPRIME64_1) & _M64)


def xxh3_64_puur(data: bytes = b"", *, seed: int = 0) -> int:
    """204 — De eigen XXH3-64 (seed 0) van ``data``, ongeacht de pakketten.

    Alleen seed 0 wordt ondersteund; een andere seed wordt geweigerd.
    """
    if seed != 0:
        raise ValueError("Deze implementatie ondersteunt alleen seed 0")
    data = bytes(data)
    lengte = len(data)
    if lengte <= 16:
        return _len_0to16(data, lengte, _GEHEIM, seed)
    if lengte <= 128:
        return _len_17to128(data, lengte, _GEHEIM, seed)
    if lengte <= 240:
        return _len_129to240(data, lengte, _GEHEIM, seed)
    return _hash_lang(data, lengte, _GEHEIM)


class Xxh3:
    """Incrementele XXH3-64 (seed 0).

    ``update`` mag in willekeurige stukken worden aangeroepen; ``intdigest`` geeft
    altijd dezelfde 64-bits waarde als wanneer de hele invoer in één keer was
    aangeboden. Deze klasse houdt de bytes bij en rekent bij ``intdigest`` de
    volledige invoer in één keer door (de korte-, middellange- en lange weg).
    Alleen seed 0. Staat het pakket ``xxhash`` op de machine en is
    ``gebruik_pakket`` waar, dan wordt dat gebruikt.
    """

    def __init__(self, *, seed: int = 0, gebruik_pakket: bool = True) -> None:
        if seed != 0:
            raise ValueError("Deze implementatie ondersteunt alleen seed 0")
        self._seed = seed
        self._buffer = bytearray()
        self._pakket_hasher = None
        if gebruik_pakket:
            pakket = _laad_xxhash()
            if pakket is not None:
                self._pakket_hasher = pakket.xxh3_64(seed=seed)

    def update(self, data: bytes) -> "Xxh3":
        if self._pakket_hasher is not None:
            self._pakket_hasher.update(data)
            return self
        self._buffer += data
        return self

    def intdigest(self) -> int:
        if self._pakket_hasher is not None:
            return self._pakket_hasher.intdigest()
        return xxh3_64_puur(bytes(self._buffer), seed=self._seed)

    def digest(self) -> bytes:
        """De waarde als 8 byte little-endian."""
        return self.intdigest().to_bytes(8, "little")

    def hexdigest(self) -> str:
        return f"{self.intdigest():016x}"


def xxh3_64(data: bytes = b"", *, seed: int = 0, gebruik_pakket: bool = True) -> int:
    """204 — De XXH3-64 (seed 0) van ``data`` als geheel getal van 64 bit.

    Werkt met of zonder het pakket ``xxhash``; de uitkomst is hetzelfde. Alleen
    seed 0 wordt ondersteund.
    """
    hasher = Xxh3(seed=seed, gebruik_pakket=gebruik_pakket)
    hasher.update(data)
    return hasher.intdigest()


def xxh3_64_hexdigest(data: bytes = b"", *, seed: int = 0,
                      gebruik_pakket: bool = True) -> str:
    """204 — De XXH3-64-waarde als hexreeks van 16 tekens."""
    return f"{xxh3_64(data, seed=seed, gebruik_pakket=gebruik_pakket):016x}"


__all__ = [
    "OPTIES", "beschrijf",
    "Blake3", "blake3", "blake3_hexdigest", "blake3_puur",
    "Xxh3", "xxh3_64", "xxh3_64_hexdigest", "xxh3_64_puur",
]
