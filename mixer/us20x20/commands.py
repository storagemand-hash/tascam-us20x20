"""Text commands → messages for the device (for the command line and test procedures).

Examples:
  fader 9 -10            fader 9 -inf          pan 9 L20 | C | R5
  mute 9 on              phase 9 off           solo 9 on           (solo only in MIXER)
  eq 9 himid +6 1000 1 on        eq 9 low lcf 80 on        eq 9 high -3 5000 on
  comp 9 -20 4 10 100 2 on       (threshold, ratio, attack ms, release ms, gain, on/off)
  master -10             master-mute on
  aux 9 1 post -10       aux-master 1 0
  reverb room            reverb hall 90 2.7 20      return -20 on
  route 3 pc 3           route 1 master L           route 5 aux 2
  pc-stereo on           clock int                  coax spdif        bypass off
  save --confirm         (Save into the unit, overwrites the stored state)

Everything that changes the device goes through transport.check(); unknown forms do not exist here.
"""
from __future__ import annotations

from . import protocol as P
from .transport import ALLOW_SAVE


class CommandError(ValueError):
    pass


def _int(s, name, lo=None, hi=None):
    try:
        v = int(s)
    except ValueError:
        raise CommandError(f"{name}: number expected, not {s!r}") from None
    if (lo is not None and v < lo) or (hi is not None and v > hi):
        raise CommandError(f"{name}: {v} outside {lo} … {hi}")
    return v


def _num(s, name):
    try:
        return float(s.replace(",", "."))
    except ValueError:
        raise CommandError(f"{name}: number expected, not {s!r}") from None


def _db(s, name="dB", lo=-96, hi=6):
    if s.lower() in ("-inf", "inf", "-∞", "off"):
        return None
    return _int(s.replace("+", ""), name, lo, hi)


def _onoff(s, name="on/off"):
    s = s.lower()
    if s in ("on", "1"):
        return True
    if s in ("off", "0"):
        return False
    raise CommandError(f"{name}: on or off, not {s!r}")


def _ch(s):
    return _int(s, "Channel", 1, 20)


def _pan(s):
    s = s.upper()
    if s in ("C", "M", "0"):
        return 0
    if s[0] in "LR" and s[1:].isdigit():
        st = int(s[1:])
        if not 0 <= st <= P.PAN_STEPS:
            raise CommandError("Pan: L20 … C … R20")
        return -st if s[0] == "L" else st
    raise CommandError(f"Pan: L20 … C … R20, not {s!r}")


BANDS = {"low": 1, "lomid": 2, "lowmid": 2, "himid": 3, "highmid": 3, "high": 4, "hi": 4,
         "1": 1, "2": 2, "3": 3, "4": 4}
TAPS = {"off": P.TAP_OFF, "pre": P.TAP_PRE, "post": P.TAP_POST}
REVERB = {v.lower(): k for k, v in P.REVERB_TYPES.items()}
CLOCK = {"int": 1, "internal": 1, "word": 2, "coax": 3, "coaxial": 3, "opt": 4, "optical": 4}
SOURCES = {"master": P.B_MASTER, "pc": P.B_PC, "computer": P.B_PC, "aux": P.B_AUX}


def _freq(s, band):
    hz = _num(s.lower().replace("khz", "e3").replace("k", "e3").replace("hz", ""), "Frequency")
    idx = P.freq_index(hz)
    if abs(P.EQ_FREQ_HZ[idx] - hz) > 0.5:
        raise CommandError(f"Frequency {hz:g} Hz not in the table, nearest: {P.EQ_FREQ_HZ[idx]} Hz")
    if band == 1 and idx > 31:
        raise CommandError("LOW goes up to 1600 Hz")
    if band == 4 and idx < 32:
        raise CommandError("HIGH starts at 1700 Hz")
    return idx


def _q(s):
    v = _num(s, "Q")
    if v not in P.EQ_Q:
        raise CommandError(f"Q: one of {P.EQ_Q}")
    return P.EQ_Q.index(v)


def _ratio(s):
    if s.lower() in ("inf", "∞"):
        return 255
    b = round(_num(s.split(":")[0], "Ratio") * 10)
    if b not in P.COMP_RATIO_BYTES:
        raise CommandError("Ratio: 1 1.1 1.3 1.5 1.7 2 2.5 3 3.5 4 5 6 8 16 inf")
    return b


def _need(args, n, usage):
    if len(args) != n:
        raise CommandError("Usage: " + usage)


def build(words: list[str]) -> tuple[bytes, set]:
    """Words → (message, required permissions)."""
    if not words:
        raise CommandError("no command")
    cmd, a = words[0].lower(), words[1:]
    allow = set()
    if cmd == "fader":
        _need(a, 2, "fader <channel> <dB|-inf>")
        return P.fader(_ch(a[0]), _db(a[1])), allow
    if cmd == "pan":
        _need(a, 2, "pan <channel> <L20…C…R20>")
        return P.pan(_ch(a[0]), _pan(a[1])), allow
    if cmd in ("mute", "solo", "phase"):
        _need(a, 2, f"{cmd} <channel> <on|off>")
        f = {"mute": P.mute, "solo": P.solo, "phase": P.phase}[cmd]
        return f(_ch(a[0]), _onoff(a[1])), allow
    if cmd == "eq":
        usage = "eq <channel> <low|lomid|himid|high> <gain|lcf> <Hz> [Q] <on|off>"
        if len(a) < 5:
            raise CommandError("Usage: " + usage)
        ch, band = _ch(a[0]), BANDS.get(a[1].lower())
        if band is None:
            raise CommandError("Band: low, lomid, himid, high")
        gain = None if a[2].lower() == "lcf" else _int(a[2].replace("+", ""), "Gain", -12, 12)
        freq = _freq(a[3], band)
        if band in (2, 3):
            _need(a, 6, usage)
            q = _q(a[4])
        else:
            _need(a, 5, usage)
            q = None
        try:
            return P.eq_band(ch, band, gain, freq, q, _onoff(a[-1])), allow
        except ValueError as e:
            raise CommandError(str(e)) from None
    if cmd == "comp":
        _need(a, 7, "comp <channel> <threshold> <ratio> <attack ms> <release ms> <gain> <on|off>")
        rel = _int(a[4], "Release", 10, 1000)
        if rel % 10:
            raise CommandError("Release in steps of 10 ms")
        try:
            return P.compressor(_ch(a[0]), _int(a[1], "Threshold", -32, 0), _ratio(a[2]),
                                _int(a[3], "Attack", 2, 200), rel // 10, _int(a[5], "Gain", 0, 20),
                                _onoff(a[6])), allow
        except ValueError as e:
            raise CommandError(str(e)) from None
    if cmd == "master":
        _need(a, 1, "master <dB|-inf>")
        return P.master_fader(_db(a[0])), allow
    if cmd == "master-mute":
        _need(a, 1, "master-mute <on|off>")
        return P.master_mute(_onoff(a[0])), allow
    if cmd == "aux":
        _need(a, 4, "aux <channel> <AUX 1–4> <off|pre|post> <dB|-inf>")
        tap = TAPS.get(a[2].lower())
        if tap is None:
            raise CommandError("Tap: off, pre, post")
        return P.aux_send(_ch(a[0]), _int(a[1], "AUX", 1, 4), tap, _db(a[3])), allow
    if cmd == "aux-master":
        _need(a, 2, "aux-master <AUX 1–4> <dB|-inf>")
        return P.aux_master(_int(a[0], "AUX", 1, 4), _db(a[1])), allow
    if cmd == "reverb":
        if len(a) not in (1, 4):
            raise CommandError("Usage: reverb <hall|room|live|studio|plate> [pre-delay ms, time s, diffusion]")
        typ = REVERB.get(a[0].lower())
        if typ is None:
            raise CommandError("Type: hall, room, live, studio, plate")
        pd, tm, df = P.REVERB_PRESETS[typ] if len(a) == 1 else (
            _int(a[1], "Pre Delay", 0, 250), round(_num(a[2], "Time") * 10), _int(a[3], "Diffusion", 0, 100))
        try:
            return P.reverb_sound(typ, pd, tm, df), allow
        except ValueError as e:
            raise CommandError(str(e)) from None
    if cmd == "return":
        _need(a, 2, "return <dB|-inf> <on|off>")
        return P.reverb_return(_db(a[0]), _onoff(a[1])), allow
    if cmd == "route":
        _need(a, 3, "route <output 1–20> <pc|master|aux> <number|L|R>")
        out = _int(a[0], "Output", 1, 20)
        blk = SOURCES.get(a[1].lower())
        if blk is None:
            raise CommandError("Source: pc, master, aux")
        n = {"l": 1, "r": 2}.get(a[2].lower()) if blk == P.B_MASTER else None
        if n is None:
            n = _int(a[2], "Number", 1, {P.B_MASTER: 2, P.B_PC: 20, P.B_AUX: 4}[blk])
        return P.route(out, blk, n), allow
    if cmd == "pc-stereo":
        _need(a, 1, "pc-stereo <on|off>")
        return P.computer_to_stereo(_onoff(a[0])), allow
    if cmd == "bypass":
        _need(a, 1, "bypass <on|off>")
        return P.true_bypass(_onoff(a[0])), allow
    if cmd == "coax":
        _need(a, 1, "coax <spdif|aes>")
        fmt = {"spdif": 1, "s/pdif": 1, "aes": 2, "aes/ebu": 2}.get(a[0].lower())
        if fmt is None:
            raise CommandError("coax: spdif or aes")
        return P.coax_format(fmt), allow
    if cmd == "clock":
        if not a or len(a) > 3:
            raise CommandError("Usage: clock <int|word|coax|optical> [high|auto] [--confirm-external]")
        src = CLOCK.get(a[0].lower())
        if src is None:
            raise CommandError("clock: int, word, coax, optical")
        rest = [x.lower() for x in a[1:]]
        if src != 1:
            if "--confirm-external" not in rest:
                raise CommandError("External clock only with --confirm-external (without a signal the device loses its clock)")
            allow.add("external_clock")
        hi = None
        if src == 4:
            hi = "high" in rest
        return P.clock_source(src, hi), allow
    if cmd == "rate":
        _need(a, 1, "rate <Hz>   (only in MIXER mode)")
        try:
            return P.internal_rate(_int(a[0], "Rate")), allow
        except ValueError:
            raise CommandError("Rate: 44100 48000 88200 96000 176400 192000") from None
    if cmd == "save":
        if a != ["--confirm"]:
            raise CommandError("save overwrites the stored state of the device. Only with: save --confirm")
        return P.save_into_unit(), {ALLOW_SAVE}
    raise CommandError(f"unknown command {cmd!r}")
