"""Nachrichtenformat des TASCAM US-20x20 (Vendor-Requests auf Endpoint 0).

Reine Bibliothek: kein USB, kein Netz. Grundlage ist docs/USB-SCHNITTSTELLE.md.

Eine Nachricht ist eine Folge von Elementen <Tag> <Typ> <Wert>:
  Typ 01 ohne Wert, 02 ein Byte, 03 zwei Bytes LE, 04 vier Bytes LE, 05 Länge + ASCII.

Zwei Ebenen:
  - decode()/encode(): Bytes <-> Elemente
  - parse_commands()/Command.encode(): Elemente <-> benannte Kommandos (Fader, EqBand …)
Die Bau-Funktionen am Ende (fader(), eq_band() …) sind die Schnittstelle für den Dienst.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import NamedTuple, Optional

# --- USB ---------------------------------------------------------------------------------
VENDOR_ID = 0x0644
PRODUCT_ID = 0x8053
REQTYPE_OUT = 0x40
REQTYPE_IN = 0xC0
REQ_SET = 0x1D
REQ_GET = 0x1E
REPLY_LEN = 64
REPLY_HEADER = bytes.fromhex("a1030100")

# --- Typen -------------------------------------------------------------------------------
T_NONE, T_U8, T_U16, T_U32, T_STR = 1, 2, 3, 4, 5
_FIXED_LEN = {T_NONE: 0, T_U8: 1, T_U16: 2, T_U32: 4}

# --- Blöcke (Tag 61) ---------------------------------------------------------------------
B_OUT, B_MASTER, B_PC, B_CH, B_AUX = 1, 2, 3, 4, 5
BLOCK_NAMES = {B_OUT: "Ausgang", B_MASTER: "Master", B_PC: "Computer", B_CH: "Kanal", B_AUX: "AUX"}

# --- Tags --------------------------------------------------------------------------------
TAG_NAMES = {
    0x12: "Debug-Text", 0x17: "Internal Sample Rate", 0x18: "Samplerate", 0x19: "Clock-Quelle",
    0x1A: "aktive Clock-Quelle", 0x1B: "Clock eingerastet", 0x31: "Geräteinfo", 0x32: "Firmware-Version",
    0x33: "Build", 0x34: "Gerätename", 0x35: "Build-Datum", 0x36: "Build-Zeit",
    0x41: "Quelle", 0x42: "Ziel", 0x43: "Routing-Abschluss", 0x44: "AUX-Abgriff", 0x45: "AUX-Pegel",
    0x46: "AUX-Abschluss", 0x47: "Reverb RETURN", 0x48: "Reverb an/aus", 0x49: "Computer Out to Stereo BUS",
    0x4A: "Mixer True Bypass", 0x51: "EQ-Band", 0x52: "EQ-Gain", 0x53: "EQ-Frequenz", 0x54: "EQ-Q",
    0x55: "EQ an/aus", 0x61: "Block", 0x62: "Nummer", 0x71: "Meter", 0x72: "Meterwert",
    0x81: "Fader", 0x82: "Pan", 0x83: "Mute", 0x84: "Solo", 0x85: "Phase", 0x86: "COAX-Format",
    0x87: "Bereich bei OPTICAL", 0x8A: "Anmeldung", 0x91: "Threshold", 0x92: "Ratio", 0x93: "Attack",
    0x94: "Release", 0x95: "Kompressor-Gain", 0x96: "Link", 0x97: "Kompressor an/aus",
    0xA1: "Antwortkopf", 0xA2: "Save into the unit", 0xB1: "Kompressor-Reduktion abfragen",
    0xB2: "Kompressor-Reduktion", 0xC1: "Betriebsart", 0xD1: "Reverb-Typ", 0xD2: "Pre Delay",
    0xD3: "Reverb Time", 0xD4: "Diffusion", 0xD5: "Reverb-Abschluss",
}
QUERY_TAGS = {0x18, 0x1A, 0x1B, 0x31, 0x71, 0xC1}

# --- Wertetabellen -----------------------------------------------------------------------
DB_MINUS_INF = 0x81                     # −∞ bei Fader, AUX, RETURN
FADER_MIN, FADER_MAX = -96, 6
EQ_GAIN_MIN, EQ_GAIN_MAX = -12, 12
EQ_LOW_CUT = 0xFF                       # im Band LOW statt Gain: Low Cut an
EQ_NO_Q = 0xFF                          # Q bei LOW und HIGH
EQ_BANDS = {1: "LOW", 2: "LOW MID", 3: "HIGH MID", 4: "HIGH"}
EQ_FREQ_HZ = [
    32, 40, 50, 60, 70, 80, 90, 100, 125, 150, 175, 200, 225, 250, 300, 350,
    400, 450, 500, 600, 700, 800, 850, 900, 950, 1000, 1100, 1200, 1300, 1400, 1500, 1600,
    1700, 1800, 1900, 2000, 2200, 2400, 2600, 2800, 3000, 3200, 3400, 3600, 3800, 4000, 4500, 5000,
    5500, 6000, 6500, 7000, 7500, 8000, 9000, 10000, 11000, 12000, 13000, 14000, 15000, 16000, 17000, 18000,
]
EQ_Q = [0.25, 0.5, 1, 2, 4, 8, 16]
COMP_RATIO_BYTES = [10, 11, 13, 15, 17, 20, 25, 30, 35, 40, 50, 60, 80, 160, 255]  # Verhältnis × 10, 255 = ∞
COMP_THR_MIN = -32
LINK_NONE, LINK_LEFT, LINK_RIGHT = 1, 2, 3
TAP_OFF, TAP_PRE, TAP_POST = 1, 2, 3
PAN_STEPS = 20                          # Panel: L20 … C … R20
REVERB_TYPES = {1: "HALL", 2: "ROOM", 3: "LIVE", 4: "STUDIO", 5: "PLATE"}
REVERB_PRESETS = {1: (90, 27, 20), 2: (25, 14, 60), 3: (6, 26, 50), 4: (60, 4, 70), 5: (42, 27, 50)}
CLOCK_SOURCES = {1: "INTERNAL", 2: "WORD", 3: "COAXIAL", 4: "OPTICAL"}
MODES = {1: "AUDIO I/F", 2: "MIC PRE", 3: "MIXER"}
COAX_FORMATS = {1: "S/PDIF", 2: "AES/EBU"}
METER_FULL = 32767


# =========================================================================================
# Ebene 1: Elemente
# =========================================================================================
class Element(NamedTuple):
    tag: int
    typ: int
    val: object = None      # None, int (ohne Vorzeichen) oder str

    def __repr__(self):
        v = "" if self.val is None else f"={self.val!r}"
        return f"<{self.tag:02x}:{self.typ}{v}>"


class Truncated(Exception):
    pass


def encode(elements) -> bytes:
    out = bytearray()
    for e in elements:
        tag, typ, val = e
        out += bytes((tag, typ))
        if typ == T_NONE:
            continue
        if typ == T_STR:
            b = val.encode("ascii")
            out += bytes((len(b),)) + b
        else:
            n = _FIXED_LEN[typ]
            out += (val & ((1 << 8 * n) - 1)).to_bytes(n, "little")
    return bytes(out)


def decode(data: bytes, strict: bool = True) -> list[Element]:
    """Zerlegt eine Nachricht. Ein Tag 0 beendet die Nachricht (Auffüllung mit Nullen).

    strict=False: ein abgeschnittenes letztes Element wird verworfen statt Truncated zu werfen.
    """
    out, i, n = [], 0, len(data)
    while i < n:
        tag = data[i]
        if tag == 0:
            break
        if i + 1 >= n:
            if strict:
                raise Truncated(i)
            break
        typ = data[i + 1]
        if typ == T_STR:
            if i + 2 >= n or i + 3 + data[i + 2] > n:
                if strict:
                    raise Truncated(i)
                break
            ln = data[i + 2]
            out.append(Element(tag, typ, data[i + 3:i + 3 + ln].decode("ascii", "replace")))
            i += 3 + ln
        elif typ in _FIXED_LEN:
            ln = _FIXED_LEN[typ]
            if i + 2 + ln > n:
                if strict:
                    raise Truncated(i)
                break
            val = int.from_bytes(data[i + 2:i + 2 + ln], "little") if ln else None
            out.append(Element(tag, typ, val))
            i += 2 + ln
        else:
            raise ValueError(f"unbekannter Typ {typ:#x} bei Byte {i}")
    return out


def decode_reply(data: bytes) -> list[Element]:
    """Antwort auf REQ_GET: Kopf a1 03 01 00 prüfen, Rest tolerant zerlegen."""
    if not data.startswith(REPLY_HEADER):
        raise ValueError("Antwort ohne Kopf a1 03 01 00: " + data[:8].hex())
    return decode(data[len(REPLY_HEADER):], strict=False)


# =========================================================================================
# Wertumrechnungen
# =========================================================================================
def s8(v: int) -> int:
    return v - 256 if v >= 128 else v


def db_to_byte(db: Optional[int]) -> int:
    """dB-Wert (ganzzahlig) oder None für −∞ → Byte."""
    if db is None:
        return DB_MINUS_INF
    if not -126 <= db <= 127:
        raise ValueError(db)
    return db & 0xFF


def byte_to_db(b: int) -> Optional[int]:
    return None if b == DB_MINUS_INF else s8(b)


def pan_from_step(step: int) -> int:
    """Panel-Stufe −20 … +20 → Wert −127 … +127 (kaufmännisch gerundet, symmetrisch)."""
    if not -PAN_STEPS <= step <= PAN_STEPS:
        raise ValueError(step)
    x = abs(step) * 127 / PAN_STEPS
    return int(math.copysign(math.floor(x + 0.5), step))


def pan_to_step(val: int) -> int:
    return round(val * PAN_STEPS / 127)


def meter_to_db(v: int) -> float:
    return -math.inf if v <= 0 else 20 * math.log10(v / METER_FULL)


def ratio_label(b: int) -> str:
    return "∞:1" if b == 255 else f"{b / 10:g}:1"


def freq_index(hz: float) -> int:
    """Nächstgelegener Eintrag der Frequenztabelle."""
    return min(range(len(EQ_FREQ_HZ)), key=lambda i: abs(EQ_FREQ_HZ[i] - hz))


# =========================================================================================
# Ebene 2: Kommandos
# =========================================================================================
def _addr(block: int, n: int) -> list[Element]:
    return [Element(0x61, T_U8, block), Element(0x62, T_U8, n)]


def _u8(tag, v):
    return Element(tag, T_U8, v & 0xFF)


def _none(tag):
    return Element(tag, T_NONE)


class Command:
    def elements(self) -> list[Element]:
        raise NotImplementedError

    def encode(self) -> bytes:
        return encode(self.elements())


@dataclass
class Query(Command):
    """Abfrage-Tag ohne Wert: 31 Info, 18 Rate, 1a Clock, 1b eingerastet, 71 Meter, c1 Betriebsart."""
    tag: int

    def elements(self):
        return [_none(self.tag)]


@dataclass
class GrQuery(Command):
    """Kompressor-Reduktion eines Kanals abfragen (61 02 04 62 02 <ch> b1 01)."""
    ch: int

    def elements(self):
        return _addr(B_CH, self.ch) + [_none(0xB1)]


@dataclass
class Fader(Command):
    """Fader eines Kanals (Block 04) oder einer Master-Seite (Block 02). db None = −∞."""
    block: int
    n: int
    db: Optional[int]

    def elements(self):
        return _addr(self.block, self.n) + [_u8(0x81, db_to_byte(self.db))]


@dataclass
class Mute(Command):
    block: int
    n: int
    on: bool

    def elements(self):
        return _addr(self.block, self.n) + [_u8(0x83, int(self.on))]


@dataclass
class Pan(Command):
    """Pan −127 … +127 (Rohwert). Panel-Stufen: pan_from_step()."""
    ch: int
    val: int

    def elements(self):
        return _addr(B_CH, self.ch) + [_u8(0x82, self.val)]


@dataclass
class Solo(Command):
    """Nur in der Betriebsart MIXER."""
    ch: int
    on: bool

    def elements(self):
        return _addr(B_CH, self.ch) + [_u8(0x84, int(self.on))]


@dataclass
class Phase(Command):
    ch: int
    inverted: bool

    def elements(self):
        return _addr(B_CH, self.ch) + [_u8(0x85, int(self.inverted))]


@dataclass
class EqBand(Command):
    """Ein EQ-Band komplett. gain None = Low Cut (nur Band 1), q None = kein Q (Band 1 und 4)."""
    ch: int
    band: int
    gain: Optional[int]
    freq: int               # Index in EQ_FREQ_HZ
    q: Optional[int]        # Index in EQ_Q
    on: bool

    def elements(self):
        g = EQ_LOW_CUT if self.gain is None else self.gain + 12
        q = EQ_NO_Q if self.q is None else self.q
        return _addr(B_CH, self.ch) + [_u8(0x51, self.band), _u8(0x52, g), _u8(0x53, self.freq),
                                       _u8(0x54, q), _u8(0x55, int(self.on))]


@dataclass
class Compressor(Command):
    """Kompressor komplett. ratio = Byte aus COMP_RATIO_BYTES, release in 10 ms."""
    ch: int
    threshold: int
    ratio: int
    attack: int
    release: int
    gain: int
    link: int
    on: bool

    def elements(self):
        return _addr(B_CH, self.ch) + [
            _u8(0x91, self.threshold), _u8(0x92, self.ratio), _u8(0x93, self.attack),
            _u8(0x94, self.release), _u8(0x95, self.gain), _u8(0x96, self.link), _u8(0x97, int(self.on))]


@dataclass
class Route(Command):
    """Ausgang <- Quelle (Block 02 Master, 03 Computer, 05 AUX)."""
    src_block: int
    src_n: int
    out: int

    def elements(self):
        return (_addr(self.src_block, self.src_n) + [_none(0x41)] + _addr(B_OUT, self.out)
                + [_none(0x42), _none(0x43)])


@dataclass
class AuxSend(Command):
    """Quelle → AUX-Bus. Kanal: src_block 04; AUX MASTER: src_block 02, src_n 1, tap 1."""
    src_block: int
    src_n: int
    aux: int
    tap: int
    level: Optional[int]

    def elements(self):
        return (_addr(self.src_block, self.src_n) + [_none(0x41)] + _addr(B_AUX, self.aux)
                + [_none(0x42), _u8(0x44, self.tap), _u8(0x45, db_to_byte(self.level)), _none(0x46)])


@dataclass
class ReverbSound(Command):
    """Typ, Pre Delay (ms), Zeit (0,1 s), Diffusion; endet mit d5 01."""
    type: int
    predelay: int
    time: int
    diffusion: int

    def elements(self):
        return [_u8(0xD1, self.type), _u8(0xD2, self.predelay), _u8(0xD3, self.time),
                _u8(0xD4, self.diffusion), _none(0xD5)]


@dataclass
class ReverbReturn(Command):
    level: Optional[int]
    on: bool

    def elements(self):
        return [_u8(0x47, db_to_byte(self.level)), _u8(0x48, int(self.on))]


@dataclass
class Global(Command):
    """Globale Ein-Byte-Einstellung: 19 Clock, 87 OPTICAL-Bereich, 86 COAX, 49 PC→Stereo,
    4a True Bypass, 8a Anmeldung."""
    tag: int
    val: int

    def elements(self):
        return [_u8(self.tag, self.val)]


@dataclass
class InternalRate(Command):
    hz: int

    def elements(self):
        return [Element(0x17, T_U32, self.hz)]


@dataclass
class Save(Command):
    """Save into the unit. Überschreibt den gespeicherten Stand – nur auf ausdrücklichen Wunsch."""

    def elements(self):
        return [_none(0xA2)]


GLOBAL_U8 = {0x19, 0x87, 0x86, 0x49, 0x4A, 0x8A}


class ParseError(ValueError):
    pass


def parse_commands(data: bytes | list[Element]) -> list[Command]:
    """Gesendete Nachricht → Kommandos. Wirft ParseError bei unbekanntem Aufbau."""
    els = decode(data) if isinstance(data, (bytes, bytearray)) else list(data)
    out, i, n = [], 0, len(els)

    def take(tag, typ=None):
        nonlocal i
        if i >= n or els[i].tag != tag or (typ is not None and els[i].typ != typ):
            got = els[i] if i < n else "Ende"
            raise ParseError(f"erwartet {tag:02x} bei Element {i}, gefunden {got}")
        i += 1
        return els[i - 1].val

    while i < n:
        e = els[i]
        if e.typ == T_NONE and e.tag in QUERY_TAGS:
            out.append(Query(e.tag)); i += 1
        elif e.tag == 0x61:
            block = take(0x61, T_U8); num = take(0x62, T_U8)
            t = els[i].tag if i < n else None
            if t == 0x41:
                take(0x41, T_NONE); dblock = take(0x61, T_U8); dn = take(0x62, T_U8); take(0x42, T_NONE)
                if dblock == B_OUT:
                    take(0x43, T_NONE); out.append(Route(block, num, dn))
                elif dblock == B_AUX:
                    tap = take(0x44, T_U8); lvl = take(0x45, T_U8); take(0x46, T_NONE)
                    out.append(AuxSend(block, num, dn, tap, byte_to_db(lvl)))
                else:
                    raise ParseError(f"unbekanntes Ziel {dblock}")
            elif t == 0xB1:
                take(0xB1, T_NONE); out.append(GrQuery(num))
            elif t == 0x81:
                out.append(Fader(block, num, byte_to_db(take(0x81, T_U8))))
            elif t == 0x83:
                out.append(Mute(block, num, bool(take(0x83, T_U8))))
            elif t == 0x82 and block == B_CH:
                out.append(Pan(num, s8(take(0x82, T_U8))))
            elif t == 0x84 and block == B_CH:
                out.append(Solo(num, bool(take(0x84, T_U8))))
            elif t == 0x85 and block == B_CH:
                out.append(Phase(num, bool(take(0x85, T_U8))))
            elif t == 0x51 and block == B_CH:
                band = take(0x51); g = take(0x52); f = take(0x53); q = take(0x54); on = take(0x55)
                out.append(EqBand(num, band, None if g == EQ_LOW_CUT else g - 12, f,
                                  None if q == EQ_NO_Q else q, bool(on)))
            elif t == 0x91 and block == B_CH:
                v = [take(tag) for tag in (0x91, 0x92, 0x93, 0x94, 0x95, 0x96, 0x97)]
                out.append(Compressor(num, s8(v[0]), v[1], v[2], v[3], v[4], v[5], bool(v[6])))
            else:
                raise ParseError(f"unbekanntes Kommando nach Adresse {block}/{num}: {els[i] if i < n else 'Ende'}")
        elif e.tag in GLOBAL_U8 and e.typ == T_U8:
            out.append(Global(e.tag, e.val)); i += 1
        elif e.tag == 0x17 and e.typ == T_U32:
            out.append(InternalRate(e.val)); i += 1
        elif e.tag == 0xD1:
            v = [take(tag, T_U8) for tag in (0xD1, 0xD2, 0xD3, 0xD4)]; take(0xD5, T_NONE)
            out.append(ReverbSound(*v))
        elif e.tag == 0x47:
            lvl = take(0x47, T_U8); on = take(0x48, T_U8)
            out.append(ReverbReturn(byte_to_db(lvl), bool(on)))
        elif e.tag == 0xA2 and e.typ == T_NONE:
            out.append(Save()); i += 1
        else:
            raise ParseError(f"unbekanntes Element {e} an Stelle {i}")
    return out


def encode_commands(cmds) -> bytes:
    return b"".join(c.encode() for c in cmds)


# =========================================================================================
# Antworten auswerten
# =========================================================================================
@dataclass
class Reply:
    status: dict = field(default_factory=dict)      # Tag -> Wert (18, 1a, 1b, c1, 32 … 36)
    meters: dict = field(default_factory=dict)      # (Block, Nummer) -> Rohwert
    gr: dict = field(default_factory=dict)          # Kanal -> Rohwert
    debug: list = field(default_factory=list)


def parse_reply(data: bytes) -> Reply:
    r, block, num = Reply(), None, None
    for e in decode_reply(data):
        if e.tag == 0x61:
            block = e.val
        elif e.tag == 0x62:
            num = e.val
        elif e.tag == 0x72 and block is not None:
            r.meters[(block, num)] = e.val
        elif e.tag == 0xB2:
            r.gr[num] = e.val
        elif e.tag == 0x12:
            r.debug.append(e.val)
        else:
            r.status[e.tag] = e.val
    return r


# =========================================================================================
# Bau-Funktionen (öffentliche Schnittstelle)
# =========================================================================================
STATUS_QUERY = bytes.fromhex("310118011a011b017101c101")
METER_QUERY = bytes.fromhex("7101")
HELLO = Global(0x8A, 1).encode()


def fader(ch: int, db: Optional[int]) -> bytes:
    if db is not None and not FADER_MIN <= db <= FADER_MAX:
        raise ValueError(db)
    return Fader(B_CH, ch, db).encode()


def master_fader(db: Optional[int]) -> bytes:
    if db is not None and not FADER_MIN <= db <= FADER_MAX:
        raise ValueError(db)
    return encode_commands([Fader(B_MASTER, 1, db), Fader(B_MASTER, 2, db)])


def master_mute(on: bool) -> bytes:
    return encode_commands([Mute(B_MASTER, 1, on), Mute(B_MASTER, 2, on)])


def mute(ch: int, on: bool) -> bytes:
    return Mute(B_CH, ch, on).encode()


def pan(ch: int, step: int) -> bytes:
    return Pan(ch, pan_from_step(step)).encode()


def solo(ch: int, on: bool) -> bytes:
    return Solo(ch, on).encode()


def phase(ch: int, inverted: bool) -> bytes:
    return Phase(ch, inverted).encode()


def eq_band(ch: int, band: int, gain: Optional[int], freq: int, q: Optional[int], on: bool) -> bytes:
    if band not in EQ_BANDS or not 0 <= freq < len(EQ_FREQ_HZ):
        raise ValueError((band, freq))
    if gain is None and band != 1:
        raise ValueError("Low Cut gibt es nur im Band LOW")
    if gain is not None and not EQ_GAIN_MIN <= gain <= EQ_GAIN_MAX:
        raise ValueError(gain)
    if (q is None) != (band in (1, 4)):
        raise ValueError("Q nur bei LOW MID und HIGH MID")
    return EqBand(ch, band, gain, freq, q, on).encode()


def compressor(ch: int, threshold: int, ratio: int, attack: int, release: int, gain: int,
               on: bool, link: int = LINK_NONE) -> bytes:
    if not COMP_THR_MIN <= threshold <= 0 or ratio not in COMP_RATIO_BYTES:
        raise ValueError((threshold, ratio))
    if not 2 <= attack <= 200 or not 1 <= release <= 100 or not 0 <= gain <= 20:
        raise ValueError((attack, release, gain))
    return Compressor(ch, threshold, ratio, attack, release, gain, link, on).encode()


def compressor_linked(ch_odd: int, params: dict, on: bool) -> bytes:
    """Kanalpaar ungerade+gerade verbunden: beide Blöcke in einer Nachricht (02 links, 03 rechts)."""
    if ch_odd % 2 != 1:
        raise ValueError("Link beginnt bei einem ungeraden Kanal")
    p = dict(params)
    return (compressor(ch_odd, **p, on=on, link=LINK_LEFT)
            + compressor(ch_odd + 1, **p, on=on, link=LINK_RIGHT))


def aux_send(ch: int, aux: int, tap: int, level: Optional[int]) -> bytes:
    if tap not in (TAP_OFF, TAP_PRE, TAP_POST) or not 1 <= aux <= 4:
        raise ValueError((aux, tap))
    return AuxSend(B_CH, ch, aux, tap, level).encode()


def aux_master(aux: int, level: Optional[int]) -> bytes:
    return AuxSend(B_MASTER, 1, aux, TAP_OFF, level).encode()


def reverb_sound(type_: int, predelay: int, time: int, diffusion: int) -> bytes:
    if type_ not in REVERB_TYPES or not 0 <= predelay <= 250 or not 0 <= time <= 100 or not 0 <= diffusion <= 100:
        raise ValueError((type_, predelay, time, diffusion))
    return ReverbSound(type_, predelay, time, diffusion).encode()


def reverb_return(level: Optional[int], on: bool) -> bytes:
    return ReverbReturn(level, on).encode()


def route(out: int, src_block: int, src_n: int) -> bytes:
    if not 1 <= out <= 20 or src_block not in (B_MASTER, B_PC, B_AUX):
        raise ValueError((out, src_block))
    return Route(src_block, src_n, out).encode()


def computer_to_stereo(on: bool) -> bytes:
    return Global(0x49, int(on)).encode()


def clock_source(src: int, optical_high: Optional[bool] = None) -> bytes:
    """Achtung: extern (2–4) nur mit Zustimmung des Nutzers."""
    if src not in CLOCK_SOURCES:
        raise ValueError(src)
    cmds = [Global(0x19, src)]
    if optical_high is not None:
        cmds.append(Global(0x87, int(optical_high)))
    return encode_commands(cmds)


def internal_rate(hz: int) -> bytes:
    if hz not in (44100, 48000, 88200, 96000, 176400, 192000):
        raise ValueError(hz)
    return InternalRate(hz).encode()


def coax_format(fmt: int) -> bytes:
    if fmt not in COAX_FORMATS:
        raise ValueError(fmt)
    return Global(0x86, fmt).encode()


def true_bypass(on: bool) -> bytes:
    return Global(0x4A, int(on)).encode()


def gr_query(ch: int) -> bytes:
    return GrQuery(ch).encode()


def save_into_unit() -> bytes:
    """Nur auf ausdrücklichen Wunsch senden."""
    return Save().encode()
