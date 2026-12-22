#!/usr/bin/env python3
"""
TASCAM US-20x20: Mitschnitte (.pcapng) dekodieren.

Funktioniert mit Linux-usbmon-Mitschnitten (Host) und Windows-USBPcap-Mitschnitten (VM).
Braucht tshark (Linux: im PATH; Windows: C:\\Program Files\\Wireshark\\tshark.exe).

Nachrichten an das Gerät (Vendor-Request 0x40/0x1D) bestehen aus Elementen
Tag, Typ, Wert. Typ 01 = kein Wert (Lesen), 02 = u8, 03 = u16 LE, 04 = u32 LE,
05 = Text (Längenbyte + ASCII). 61 = Block, 62 = Kanal/Bus.

Aufrufe:
  python tascam_decoder.py DATEI.pcapng              alle OUT-Nachrichten außer Leerlauf, dekodiert
  python tascam_decoder.py DATEI.pcapng --alle       auch Leerlauf (71 01, Statusabfrage)
  python tascam_decoder.py DATEI.pcapng --in         zusätzlich IN-Antworten (0x1E) außer Metern
  python tascam_decoder.py DATEI.pcapng --diff BASIS.pcapng
                                                     nur (Block, Kanal, Tag) = Wert, die in BASIS
                                                     nicht vorkommen (z. B. gegen 00_leerlauf)
  python tascam_decoder.py DATEI.pcapng --kurz       eine Zeile je geänderter Parameter (Block/Kanal/Tag: Werte)

Getestet am 21.12.2026 auf usbmon-Mitschnitten (fw102/20, 21, 22).
Bei USBPcap-Mitschnitten vor dem ersten Gebrauch prüfen, siehe CLAUDE.md "Selbsttest".
"""
import argparse, os, shutil, subprocess, sys
from collections import OrderedDict, defaultdict

LEERLAUF = {"7101", "310118011a011b017101c101"}
STATUS_TAGS = {0x71, 0x31, 0x18, 0x1a, 0x1b, 0xc1}


def tshark_pfad():
    p = shutil.which("tshark")
    if p:
        return p
    for k in (r"C:\Program Files\Wireshark\tshark.exe", r"C:\Program Files (x86)\Wireshark\tshark.exe"):
        if os.path.exists(k):
            return k
    sys.exit("tshark nicht gefunden")


def parse(b):
    """Elemente (tag, typ, wert) aus Bytes; None, wenn das kein gültiges TASCAM-Format ist."""
    i, out = 0, []
    while i < len(b):
        if i + 1 >= len(b):
            return None
        tag, typ = b[i], b[i + 1]
        i += 2
        if typ == 1:
            v = None
        elif typ == 2:
            v = b[i]; i += 1
        elif typ == 3:
            v = int.from_bytes(b[i:i + 2], "little"); i += 2
        elif typ == 4:
            v = int.from_bytes(b[i:i + 4], "little"); i += 4
        elif typ == 5:
            n = b[i]; v = b[i + 1:i + 1 + n].decode("latin1"); i += 1 + n
        else:
            return None
        if i > len(b):
            return None
        out.append((tag, typ, v))
    return out


def pakete(datei, richtung):
    """(zeit, hex) aller Nutzdaten in Richtung 0 = OUT oder 1 = IN, die als TASCAM-Format lesbar sind."""
    felder = ["frame.time_relative", "usb.data_fragment", "usb.control.Response"]
    cmd = [tshark_pfad(), "-r", datei, "-Y",
           f"usb.endpoint_address.direction=={richtung} && (usb.data_fragment || usb.control.Response)",
           "-T", "fields", "-E", "separator=\t"] + sum([["-e", f] for f in felder], [])
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        sys.exit(r.stderr)
    for zeile in r.stdout.splitlines():
        teile = zeile.split("\t")
        t = float(teile[0])
        h = next((x for x in teile[1:] if x), "").replace(":", "")
        if not h:
            continue
        b = bytes.fromhex(h)
        if richtung == 1:
            if b[:4] != b"\xa1\x03\x01\x00":
                continue
            b = b[4:]
            b = b.rstrip(b"\x00")
        e = parse(b)
        if e:
            yield t, h, e


def fmt(e):
    teile = []
    for tag, typ, v in e:
        if v is None:
            teile.append(f"{tag:02x}?")
        elif isinstance(v, str):
            teile.append(f"{tag:02x}={v!r}")
        else:
            s = f"{tag:02x}={v:#04x}"
            if typ == 2 and v > 127:
                s += f"({v - 256})"
            elif typ == 2:
                s += f"({v})"
            teile.append(s)
    return " ".join(teile)


def zustaende(datei):
    """(Block, Kanal, Tag) -> Liste der geschriebenen Werte, in Reihenfolge."""
    d = defaultdict(list)
    for _, _, e in pakete(datei, 0):
        blk = ch = None
        for tag, typ, v in e:
            if tag == 0x61:
                blk = v
            elif tag == 0x62:
                ch = v
            elif tag in STATUS_TAGS or typ == 1:
                continue
            else:
                d[(blk, ch, tag)].append(v)
    return d


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("datei")
    ap.add_argument("--alle", action="store_true")
    ap.add_argument("--in", dest="ein", action="store_true")
    ap.add_argument("--diff")
    ap.add_argument("--kurz", action="store_true")
    a = ap.parse_args()

    if a.diff or a.kurz:
        neu = zustaende(a.datei)
        alt = zustaende(a.diff) if a.diff else {}
        for k, werte in neu.items():
            if a.diff and set(werte) <= set(alt.get(k, [])):
                continue
            blk, ch, tag = k
            w = [x if isinstance(x, str) else (x - 256 if x > 127 else x) for x in werte]
            print(f"Block {blk}  Kanal {ch}  Tag 0x{tag:02x}: {len(w)} Werte, zuletzt {w[-1]}  | {w[:40]}")
        return

    for t, h, e in pakete(a.datei, 0):
        if not a.alle and h in LEERLAUF:
            continue
        sichtbar = e if a.alle else [x for x in e if x[0] not in STATUS_TAGS]
        if sichtbar:
            print(f"OUT {t:8.3f}  {fmt(sichtbar)}")
    if a.ein:
        for t, h, e in pakete(a.datei, 1):
            ohne_meter = [x for x in e if x[0] not in (0x61, 0x62, 0x72)]
            if ohne_meter:
                print(f"IN  {t:8.3f}  {fmt(e)}")


if __name__ == "__main__":
    main()
