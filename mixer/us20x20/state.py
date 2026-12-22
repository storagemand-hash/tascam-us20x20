"""Mixer-Zustand der App.

Das Gerät lässt sich nicht auslesen. Die App führt deshalb den kompletten Stand selbst und
schreibt ihn bei Bedarf ins Gerät. Startwerte sind die Werte, die das Panel beim ersten Start schrieb.

Jeder Wert hat einen Pfad, den auch die Oberfläche benutzt:

  ch.<1–20>.name | fader | pan | mute | solo | phase              fader dB oder None (−∞), pan −20 … 20
  ch.<n>.eq.on                                                    EQ an/aus (gilt für alle Bänder)
  ch.<n>.eq.<1–4>.gain | freq | q                                gain dB oder None (Low Cut, nur Band 1),
                                                                  freq in Hz, q aus EQ_Q (nur Band 2, 3)
  ch.<n>.comp.threshold | ratio | attack | release | gain | on   ratio als Verhältnis (1 … 16, inf),
                                                                  release in ms
  ch.<ungerade>.comp.link                                         gleichbedeutend mit link.<ungerade>
  link.<1–19>                                                     Kanal n mit n+1 verbinden (nicht 10+11).
                                                                  Eine Gruppe sind benachbarte verbundene Kanäle:
                                                                  Kompressor, Mute und Solo gleich, Fader fahren
                                                                  gemeinsam in dB; Paare 1+2, 3+4 … auch im Gerät
                                                                  als Kompressor-Link
  ch.<n>.aux.<1–4>.tap | level                                    tap "off" | "pre" | "post"
  master.fader | mute
  aux.<1–4>.master
  reverb.type | predelay | time | diffusion | return | on        type "HALL" …, time in s
  route.<audio|mixer>.<1–20>                                     "pc:3" | "master:L" | "aux:2"
  device.pc_stereo | bypass | coax | clock | optical_high | rate

set() prüft den Wert, ändert den Zustand und liefert die Nachrichten für das Gerät.
"""
from __future__ import annotations

import copy
import math

from . import protocol as P

MODE_AUDIO, MODE_MICPRE, MODE_MIXER = 1, 2, 3
ROUTE_KEY = {MODE_AUDIO: "audio", MODE_MIXER: "mixer"}

EQ_START = {1: dict(gain=0, freq=80, q=None), 2: dict(gain=0, freq=300, q=1),
            3: dict(gain=0, freq=1200, q=1), 4: dict(gain=0, freq=5000, q=None)}
RATIOS = [b / 10 if b != 255 else math.inf for b in P.COMP_RATIO_BYTES]
TAPS = {"off": P.TAP_OFF, "pre": P.TAP_PRE, "post": P.TAP_POST}
CLOCKS = {"INTERNAL": 1, "WORD": 2, "COAXIAL": 3, "OPTICAL": 4}
COAX = {"S/PDIF": 1, "AES/EBU": 2}
RATES = [44100, 48000, 88200, 96000, 176400, 192000]
SOURCE_NAMES = (["MIC/INST", "MIC/INST"] + ["MIC/LINE"] * 6 + ["LINE", "LINE", "COAX L", "COAX R"]
                + [f"OPT {i}" for i in range(1, 9)])          # Eingangsart, als Platzhalter im Namensfeld


class StateError(ValueError):
    pass


def default_routing(mode_key: str) -> dict:
    if mode_key == "audio":
        return {o: f"pc:{o}" for o in range(1, 21)}
    r = {}
    for o in range(1, 21):
        if o in (1, 11):
            r[o] = "master:L"
        elif o in (2, 12):
            r[o] = "master:R"
        else:
            r[o] = f"aux:{(o - 3) % 4 + 1 if o <= 10 else (o - 13) % 4 + 1}"
    return r


def default_state() -> dict:
    ch = {}
    for n in range(1, 21):
        ch[n] = {
            "name": "", "fader": 0, "pan": 0, "mute": False, "solo": False, "phase": False,
            "eq": {"on": False, **{b: dict(v) for b, v in EQ_START.items()}},
            "comp": dict(threshold=0, ratio=1.0, attack=2, release=10, gain=0, on=False, link=False),
            "aux": {a: dict(tap="off", level=None) for a in range(1, 5)},
        }
    p = P.REVERB_PRESETS[1]
    return {
        "version": 1,
        "ch": ch,
        "master": {"fader": None, "mute": False},
        "aux": {a: {"master": 0} for a in range(1, 5)},
        "reverb": {"type": "HALL", "predelay": p[0], "time": p[1] / 10, "diffusion": p[2],
                   "return": None, "on": True},
        "route": {"audio": default_routing("audio"), "mixer": default_routing("mixer")},
        "device": {"pc_stereo": True, "bypass": False, "coax": "S/PDIF", "clock": "INTERNAL",
                   "optical_high": False, "rate": 48000},
        "link": {n: False for n in range(1, 20)},
    }


# --- Wertprüfung -----------------------------------------------------------------------------
def _bool(v):
    if isinstance(v, bool):
        return v
    raise StateError(f"an/aus erwartet, nicht {v!r}")


def _int(v, lo, hi, allow_none=False):
    if v is None and allow_none:
        return None
    if isinstance(v, bool) or not isinstance(v, (int, float)) or v != int(v) or not lo <= v <= hi:
        raise StateError(f"ganze Zahl {lo} … {hi}{' oder −∞' if allow_none else ''} erwartet, nicht {v!r}")
    return int(v)


def _choice(v, options):
    if v not in options:
        raise StateError(f"eins von {list(options)} erwartet, nicht {v!r}")
    return v


def _ratio(v):
    if v in ("inf", "∞") or v == math.inf:
        return math.inf
    try:
        f = float(v)
    except (TypeError, ValueError):
        raise StateError(f"Ratio erwartet, nicht {v!r}") from None
    if f not in RATIOS:
        raise StateError(f"Ratio: eine von {[r for r in RATIOS if r != math.inf]} oder inf")
    return f


def _source(v):
    if not isinstance(v, str) or ":" not in v:
        raise StateError(f"Quelle wie 'pc:3', 'master:L' oder 'aux:2' erwartet, nicht {v!r}")
    kind, n = v.split(":", 1)
    if kind == "pc" and n.isdigit() and 1 <= int(n) <= 20:
        return f"pc:{int(n)}"
    if kind == "master" and n in ("L", "R"):
        return v
    if kind == "aux" and n.isdigit() and 1 <= int(n) <= 4:
        return f"aux:{int(n)}"
    raise StateError(f"unbekannte Quelle {v!r}")


def source_addr(v: str):
    kind, n = v.split(":")
    if kind == "pc":
        return P.B_PC, int(n)
    if kind == "master":
        return P.B_MASTER, 1 if n == "L" else 2
    return P.B_AUX, int(n)


# --- Nachrichten aus dem Zustand -------------------------------------------------------------
class MixerState:
    def __init__(self, data: dict | None = None):
        self.data = data if data is not None else default_state()
        self.unsaved = False            # Änderungen seit dem letzten „Im Gerät speichern“
        self.sent_mute: dict[int, bool] = {}
        self.gvirt: dict[int, int] = {}  # Fader unter −∞ in einer Gruppe: gedachte Stellung, damit der Abstand bleibt

    # Gruppen --------------------------------------------------------------------------------
    def group_of(self, n: int) -> list[int]:
        lk = self.data["link"]
        a = n
        while a > 1 and lk[a - 1]:
            a -= 1
        b = n
        while b < 20 and lk[b]:
            b += 1
        return list(range(a, b + 1))

    def groups(self) -> list[list[int]]:
        out, n = [], 1
        while n <= 20:
            g = self.group_of(n)
            out.append(g)
            n = g[-1] + 1
        return out

    def _comp_msgs(self, chans):
        return [self.comp_msg(m) for m in sorted(set(chans))
                if m % 2 == 1 or not self.data["ch"][m - 1]["comp"]["link"]]

    def _set_link(self, n, value, mode):
        v = _bool(value)
        if n == 10 and v:
            raise StateError("Kanal 10 und 11 liegen auf verschiedenen Seiten")
        lk = self.data["link"]
        affected = set(self.group_of(n)) | set(self.group_of(n + 1))
        lk[n] = v
        msgs = []
        if v:
            g = self.group_of(n)
            lead = self.data["ch"][g[0]]
            for m in g[1:]:
                c = self.data["ch"][m]
                c["comp"].update({k: x for k, x in lead["comp"].items() if k != "link"})
                c["mute"], c["solo"] = lead["mute"], lead["solo"]
            msgs += self.mute_msgs(mode, solo_changed=True)
        for m in affected:
            self.gvirt.pop(m, None)
        for odd in range(1, 20, 2):                      # Kompressor-Link im Gerät folgt den Paaren
            self.data["ch"][odd]["comp"]["link"] = lk[odd]
        return self._dev(self._comp_msgs(affected) + msgs)

    def _set_fader(self, n, value, alone):
        new = _int(value, P.FADER_MIN, P.FADER_MAX, True)
        g = [n] if alone else self.group_of(n)
        chs = self.data["ch"]
        if len(g) == 1:
            chs[n]["fader"] = new
            self.gvirt.pop(n, None)
            return self._dev([P.fader(n, new)])
        floor = P.FADER_MIN - 1

        def virt(m):
            f = chs[m]["fader"]
            return f if f is not None else self.gvirt.get(m, floor)
        old = virt(n)
        target = new if new is not None else min(old, floor)
        delta = target - old
        top = max(virt(m) for m in g) + delta
        if top > P.FADER_MAX:                            # ganze Gruppe bleibt am oberen Ende stehen
            delta -= top - P.FADER_MAX
        msgs = []
        for m in g:
            v = virt(m) + delta
            if v < P.FADER_MIN:
                self.gvirt[m] = v
                f = None
            else:
                self.gvirt.pop(m, None)
                f = v
            if f != chs[m]["fader"] or m == n:
                chs[m]["fader"] = f
                msgs.append(P.fader(m, f))
        return self._dev(msgs)

    # Zugriff --------------------------------------------------------------------------------
    @staticmethod
    def from_json(obj: dict) -> "MixerState":
        """JSON-Stand laden (Schlüssel sind dort Strings). Fehlendes wird mit Startwerten ergänzt."""
        base = default_state()

        def merge(dst, src):
            for k, v in src.items():
                key = int(k) if isinstance(k, str) and k.isdigit() else k
                if key not in dst:
                    continue
                if isinstance(dst[key], dict) and isinstance(v, dict):
                    merge(dst[key], v)
                elif key == "tap" and v == "aus":           # stored by older versions
                    dst[key] = "off"
                else:
                    dst[key] = math.inf if v == "inf" else v
        merge(base, obj)
        st = MixerState(base)
        st.validate()
        return st

    def to_json(self) -> dict:
        def conv(o):
            if isinstance(o, dict):
                return {str(k): conv(v) for k, v in o.items()}
            if isinstance(o, float) and math.isinf(o):
                return "inf"
            return o
        return conv(self.data)

    def get(self, path: str):
        node = self.data
        for part in path.split("."):
            key = int(part) if part.isdigit() else part
            if not isinstance(node, dict) or key not in node:
                raise StateError(f"unbekannter Pfad {path!r}")
            node = node[key]
        return node

    def validate(self):
        """Jeden Wert einmal durch set() prüfen (ohne zu senden)."""
        for path, v in list(self.paths()):
            self.set(path, v, mode=MODE_AUDIO, alone=True)
        self.unsaved = False
        self.sent_mute = {}
        self.gvirt = {}

    def paths(self):
        def walk(prefix, node):
            for k, v in node.items():
                p = f"{prefix}.{k}" if prefix else str(k)
                if isinstance(v, dict):
                    yield from walk(p, v)
                else:
                    yield p, v
        for p, v in walk("", self.data):
            if p != "version":
                yield p, v

    def snapshot(self) -> dict:
        return copy.deepcopy(self.to_json())

    # Ändern ---------------------------------------------------------------------------------
    def set(self, path: str, value, mode: int = MODE_AUDIO, alone: bool = False) -> list[bytes]:
        """Wert prüfen und setzen. Gibt die Nachrichten zurück, die das Gerät braucht.

        alone: einen Fader in einer Gruppe allein bewegen (Abstand innerhalb der Gruppe ändern)."""
        parts = path.split(".")
        head = parts[0]
        try:
            if head == "ch":
                return self._set_ch(int(parts[1]), parts[2:], value, mode, alone)
            if head == "link" and len(parts) == 2:
                return self._set_link(_int(int(parts[1]), 1, 19), value, mode)
            if head == "master" and len(parts) == 2:
                if parts[1] == "fader":
                    self.data["master"]["fader"] = _int(value, P.FADER_MIN, P.FADER_MAX, True)
                    return self._dev([P.master_fader(self.data["master"]["fader"])])
                if parts[1] == "mute":
                    self.data["master"]["mute"] = _bool(value)
                    return self._dev([P.master_mute(value)])
            if head == "aux" and len(parts) == 3 and parts[2] == "master":
                a = _int(int(parts[1]), 1, 4)
                self.data["aux"][a]["master"] = _int(value, P.FADER_MIN, P.FADER_MAX, True)
                return self._dev([P.aux_master(a, self.data["aux"][a]["master"])])
            if head == "reverb" and len(parts) == 2:
                return self._set_reverb(parts[1], value)
            if head == "route" and len(parts) == 3:
                key = _choice(parts[1], ("audio", "mixer"))
                out = _int(int(parts[2]), 1, 20)
                self.data["route"][key][out] = _source(value)
                if ROUTE_KEY.get(mode) != key:
                    return []                    # gilt erst in der anderen Betriebsart
                return self._dev([self.route_msg(key, out)])
            if head == "device" and len(parts) == 2:
                return self._set_device(parts[1], value, mode)
        except (ValueError, IndexError) as e:
            if isinstance(e, StateError):
                raise
            raise StateError(f"{path}: {e}") from None
        raise StateError(f"unbekannter Pfad {path!r}")

    def _dev(self, msgs):
        self.unsaved = True
        return msgs

    def _set_ch(self, n, rest, value, mode, alone=False):
        n = _int(n, 1, 20)
        c = self.data["ch"][n]
        key = rest[0] if rest else None
        if key == "name" and len(rest) == 1:
            if not isinstance(value, str) or len(value) > 24:
                raise StateError("Name: Text bis 24 Zeichen")
            c["name"] = value
            return []
        if key == "fader" and len(rest) == 1:
            return self._set_fader(n, value, alone)
        if key == "pan" and len(rest) == 1:
            c["pan"] = _int(value, -P.PAN_STEPS, P.PAN_STEPS)
            return self._dev([P.pan(n, c["pan"])])
        if key == "phase" and len(rest) == 1:
            c["phase"] = _bool(value)
            return self._dev([P.phase(n, c["phase"])])
        if key in ("mute", "solo") and len(rest) == 1:
            v = _bool(value)
            for m in self.group_of(n):
                self.data["ch"][m][key] = v
            return self._dev(self.mute_msgs(mode, solo_changed=(key == "solo")))
        if key == "eq" and len(rest) == 2 and rest[1] == "on":
            c["eq"]["on"] = _bool(value)
            return self._dev([self.eq_msg(n, b) for b in range(1, 5)])
        if key == "eq" and len(rest) == 3:
            b = _int(int(rest[1]), 1, 4)
            band = c["eq"][b]
            new = dict(band)
            f = rest[2]
            if f == "gain":
                if value is None and b != 1:
                    raise StateError("Low Cut gibt es nur im Band LOW")
                new["gain"] = _int(value, P.EQ_GAIN_MIN, P.EQ_GAIN_MAX, allow_none=(b == 1))
            elif f == "freq":
                if value not in P.EQ_FREQ_HZ:
                    raise StateError("Frequenz aus der Tabelle erwartet")
                idx = P.EQ_FREQ_HZ.index(value)
                if (b == 1 and idx > 31) or (b == 4 and idx < 32):
                    raise StateError("LOW bis 1600 Hz, HIGH ab 1700 Hz")
                new["freq"] = value
            elif f == "q" and b in (2, 3):
                if value not in P.EQ_Q:
                    raise StateError(f"Q: eine von {P.EQ_Q}")
                new["q"] = value
            elif f == "q" and value is None:
                return []
            else:
                raise StateError(f"unbekannter EQ-Wert {f!r}")
            band.update(new)
            return self._dev([self.eq_msg(n, b)])
        if key == "comp" and len(rest) == 2:
            f = rest[1]
            if f == "link":
                if n % 2 != 1:
                    if value:
                        raise StateError("Link wird am ungeraden Kanal geschaltet")
                    return []
                return self._set_link(n, value, mode)
            checks = {"threshold": lambda v: _int(v, P.COMP_THR_MIN, 0), "ratio": _ratio,
                      "attack": lambda v: _int(v, 2, 200), "gain": lambda v: _int(v, 0, 20), "on": _bool,
                      "release": lambda v: _rel(v)}
            if f not in checks:
                raise StateError(f"unbekannter Kompressor-Wert {f!r}")
            v = checks[f](value)
            g = self.group_of(n)
            for m in g:
                self.data["ch"][m]["comp"][f] = v
            return self._dev(self._comp_msgs(g))
        if key == "aux" and len(rest) == 3:
            a = _int(int(rest[1]), 1, 4)
            s = c["aux"][a]
            if rest[2] == "tap":
                s["tap"] = _choice(value, TAPS)
            elif rest[2] == "level":
                s["level"] = _int(value, P.FADER_MIN, P.FADER_MAX, True)
            else:
                raise StateError(f"unbekannter AUX-Wert {rest[2]!r}")
            return self._dev([P.aux_send(n, a, TAPS[s["tap"]], s["level"])])
        raise StateError(f"unbekannter Kanal-Pfad ch.{n}.{'.'.join(rest)}")

    def _set_reverb(self, f, value):
        r = self.data["reverb"]
        if f == "type":
            _choice(value, list(P.REVERB_TYPES.values()))
            typ = [k for k, v in P.REVERB_TYPES.items() if v == value][0]
            pd, tm, df = P.REVERB_PRESETS[typ]
            r.update(type=value, predelay=pd, time=tm / 10, diffusion=df)   # wie das Panel: Vorgaben laden
            return self._dev([self.reverb_msg()])
        if f in ("predelay", "diffusion"):
            r[f] = _int(value, 0, 250 if f == "predelay" else 100)
            return self._dev([self.reverb_msg()])
        if f == "time":
            try:
                t = round(float(value) * 10)
            except (TypeError, ValueError):
                raise StateError("Zeit in Sekunden erwartet") from None
            r["time"] = _int(t, 1, 100) / 10
            return self._dev([self.reverb_msg()])
        if f == "return":
            r["return"] = _int(value, P.FADER_MIN, P.FADER_MAX, True)
            return self._dev([P.reverb_return(r["return"], r["on"])])
        if f == "on":
            r["on"] = _bool(value)
            return self._dev([P.reverb_return(r["return"], r["on"])])
        raise StateError(f"unbekannter Reverb-Wert {f!r}")

    def _set_device(self, f, value, mode):
        d = self.data["device"]
        if f == "pc_stereo":
            d[f] = _bool(value)
            return self._dev([P.computer_to_stereo(d[f])])
        if f == "bypass":
            d[f] = _bool(value)
            return self._dev([P.true_bypass(d[f])])
        if f == "coax":
            d[f] = _choice(value, COAX)
            return self._dev([P.coax_format(COAX[d[f]])])
        if f == "clock":
            d[f] = _choice(value, CLOCKS)
            return self._dev([self.clock_msg()])
        if f == "optical_high":
            d[f] = _bool(value)
            return self._dev([self.clock_msg()]) if d["clock"] == "OPTICAL" else []
        if f == "rate":
            d[f] = _choice(value, RATES)
            return self._dev([P.internal_rate(d[f])]) if mode == MODE_MIXER else []
        raise StateError(f"unbekannte Geräteeinstellung {f!r}")

    # Bausteine ------------------------------------------------------------------------------
    def eq_msg(self, n, b):
        c = self.data["ch"][n]["eq"]
        band = c[b]
        q = None if b in (1, 4) else P.EQ_Q.index(band["q"])
        return P.eq_band(n, b, band["gain"], P.EQ_FREQ_HZ.index(band["freq"]), q, c["on"])

    def comp_msg(self, n):
        odd = n if n % 2 else n - 1
        if self.data["ch"][odd]["comp"]["link"]:
            c = self.data["ch"][odd]["comp"]
            return P.compressor_linked(odd, self._comp_params(c), c["on"])
        c = self.data["ch"][n]["comp"]
        return P.compressor(n, **self._comp_params(c), on=c["on"])

    @staticmethod
    def _comp_params(c):
        return dict(threshold=c["threshold"], ratio=255 if c["ratio"] == math.inf else round(c["ratio"] * 10),
                    attack=c["attack"], release=c["release"] // 10, gain=c["gain"])

    def reverb_msg(self):
        r = self.data["reverb"]
        typ = [k for k, v in P.REVERB_TYPES.items() if v == r["type"]][0]
        return P.reverb_sound(typ, r["predelay"], round(r["time"] * 10), r["diffusion"])

    def clock_msg(self):
        d = self.data["device"]
        src = CLOCKS[d["clock"]]
        return P.clock_source(src, d["optical_high"] if src == 4 else None)

    def route_msg(self, key, out):
        blk, n = source_addr(self.data["route"][key][out])
        return P.route(out, blk, n)

    def effective_mute(self, n, mode) -> bool:
        """In AUDIO I/F gibt es kein Solo-Kommando: Solo wird über Mute nachgebildet."""
        c = self.data["ch"][n]
        if mode == MODE_MIXER:
            return c["mute"]
        any_solo = any(self.data["ch"][i]["solo"] for i in range(1, 21))
        return c["mute"] or (any_solo and not c["solo"])

    def mute_msgs(self, mode, solo_changed=False, force=False) -> list[bytes]:
        out = []
        for n in range(1, 21):
            m = self.effective_mute(n, mode)
            if force or self.sent_mute.get(n) != m:
                out.append(P.mute(n, m))
                self.sent_mute[n] = m
        if mode == MODE_MIXER and (solo_changed or force):
            out += [P.solo(n, self.data["ch"][n]["solo"]) for n in range(1, 21)]
        return out

    # Komplett schreiben ---------------------------------------------------------------------
    def full_dump(self, mode: int) -> list[bytes]:
        """Alle Nachrichten, um den App-Stand vollständig ins Gerät zu schreiben.

        Clock wird nur geschrieben, wenn sie INTERNAL ist; eine externe Clock setzt nur der Nutzer selbst.
        """
        d, msgs = self.data, []
        for n in range(1, 21):
            c = d["ch"][n]
            msgs += [P.fader(n, c["fader"]), P.pan(n, c["pan"]), P.phase(n, c["phase"])]
            msgs += [self.eq_msg(n, b) for b in range(1, 5)]
            msgs += self._comp_msgs([n])
            msgs += [P.aux_send(n, a, TAPS[s["tap"]], s["level"]) for a, s in c["aux"].items()]
        self.sent_mute = {}
        msgs += self.mute_msgs(mode, force=True)
        msgs += [P.master_fader(d["master"]["fader"]), P.master_mute(d["master"]["mute"])]
        msgs += [P.aux_master(a, d["aux"][a]["master"]) for a in range(1, 5)]
        msgs += [self.reverb_msg(), P.reverb_return(d["reverb"]["return"], d["reverb"]["on"])]
        key = ROUTE_KEY.get(mode)
        if key:
            msgs += [self.route_msg(key, o) for o in range(1, 21)]
        dv = d["device"]
        msgs += [P.computer_to_stereo(dv["pc_stereo"]), P.true_bypass(dv["bypass"]),
                 P.coax_format(COAX[dv["coax"]])]
        if dv["clock"] == "INTERNAL":
            msgs.append(self.clock_msg())
        if mode == MODE_MIXER:
            msgs.append(P.internal_rate(dv["rate"]))
        return msgs


def _rel(v):
    v = _int(v, 10, 1000)
    if v % 10:
        raise StateError("Release in Schritten von 10 ms")
    return v


def pack(msgs: list[bytes], limit: int = P.REPLY_LEN) -> list[bytes]:
    """Kommandos zu Nachrichten bis limit Bytes zusammenfassen, wie das Panel es tut."""
    out, cur = [], b""
    for m in msgs:
        if len(m) > limit:
            raise ValueError("Kommando länger als eine Nachricht")
        if len(cur) + len(m) > limit:
            out.append(cur)
            cur = b""
        cur += m
    if cur:
        out.append(cur)
    return out
