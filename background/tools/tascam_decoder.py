#!/usr/bin/env python3
"""
TASCAM US-20x20: decode captures (.pcapng).

Works with Linux usbmon captures (host) and Windows USBPcap captures (VM).
Needs tshark (Linux: in PATH; Windows: C:\\Program Files\\Wireshark\\tshark.exe).

Messages to the device (vendor request 0x40/0x1D) consist of elements
tag, type, value. Type 01 = no value (read), 02 = u8, 03 = u16 LE, 04 = u32 LE,
05 = text (length byte + ASCII). 61 = block, 62 = channel/bus.

Usage:
  python tascam_decoder.py FILE.pcapng               all OUT messages except idle, decoded
  python tascam_decoder.py FILE.pcapng --all         also idle (71 01, status query)
  python tascam_decoder.py FILE.pcapng --in          additionally IN responses (0x1E) except meters
  python tascam_decoder.py FILE.pcapng --diff BASE.pcapng
                                                     only (block, channel, tag) = value that do not
                                                     occur in BASE (e.g. against 00_leerlauf)
  python tascam_decoder.py FILE.pcapng --short       one line per changed parameter (block/channel/tag: values)

Tested on 2026-12-21 on usbmon captures (fw102/20, 21, 22).
For USBPcap captures, check before first use, see "Self-test" in background/vm/analysis-agent-instructions.md.
"""
import argparse, os, shutil, subprocess, sys
from collections import OrderedDict, defaultdict

IDLE = {"7101", "310118011a011b017101c101"}
STATUS_TAGS = {0x71, 0x31, 0x18, 0x1a, 0x1b, 0xc1}


def tshark_path():
    p = shutil.which("tshark")
    if p:
        return p
    for k in (r"C:\Program Files\Wireshark\tshark.exe", r"C:\Program Files (x86)\Wireshark\tshark.exe"):
        if os.path.exists(k):
            return k
    sys.exit("tshark not found")


def parse(b):
    """Elements (tag, type, value) from bytes; None if this is not a valid TASCAM format."""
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


def packets(file, direction):
    """(time, hex) of all payloads in direction 0 = OUT or 1 = IN that are readable as TASCAM format."""
    fields = ["frame.time_relative", "usb.data_fragment", "usb.control.Response"]
    cmd = [tshark_path(), "-r", file, "-Y",
           f"usb.endpoint_address.direction=={direction} && (usb.data_fragment || usb.control.Response)",
           "-T", "fields", "-E", "separator=\t"] + sum([["-e", f] for f in fields], [])
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        sys.exit(r.stderr)
    for line in r.stdout.splitlines():
        parts = line.split("\t")
        t = float(parts[0])
        h = next((x for x in parts[1:] if x), "").replace(":", "")
        if not h:
            continue
        b = bytes.fromhex(h)
        if direction == 1:
            if b[:4] != b"\xa1\x03\x01\x00":
                continue
            b = b[4:]
            b = b.rstrip(b"\x00")
        e = parse(b)
        if e:
            yield t, h, e


def fmt(e):
    parts = []
    for tag, typ, v in e:
        if v is None:
            parts.append(f"{tag:02x}?")
        elif isinstance(v, str):
            parts.append(f"{tag:02x}={v!r}")
        else:
            s = f"{tag:02x}={v:#04x}"
            if typ == 2 and v > 127:
                s += f"({v - 256})"
            elif typ == 2:
                s += f"({v})"
            parts.append(s)
    return " ".join(parts)


def states(file):
    """(block, channel, tag) -> list of the written values, in order."""
    d = defaultdict(list)
    for _, _, e in packets(file, 0):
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
    ap.add_argument("file")
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--in", dest="incoming", action="store_true")
    ap.add_argument("--diff")
    ap.add_argument("--short", action="store_true")
    a = ap.parse_args()

    if a.diff or a.short:
        new = states(a.file)
        old = states(a.diff) if a.diff else {}
        for k, values in new.items():
            if a.diff and set(values) <= set(old.get(k, [])):
                continue
            blk, ch, tag = k
            w = [x if isinstance(x, str) else (x - 256 if x > 127 else x) for x in values]
            print(f"Block {blk}  Channel {ch}  Tag 0x{tag:02x}: {len(w)} values, last {w[-1]}  | {w[:40]}")
        return

    for t, h, e in packets(a.file, 0):
        if not a.all and h in IDLE:
            continue
        visible = e if a.all else [x for x in e if x[0] not in STATUS_TAGS]
        if visible:
            print(f"OUT {t:8.3f}  {fmt(visible)}")
    if a.incoming:
        for t, h, e in packets(a.file, 1):
            without_meters = [x for x in e if x[0] not in (0x61, 0x62, 0x72)]
            if without_meters:
                print(f"IN  {t:8.3f}  {fmt(e)}")


if __name__ == "__main__":
    main()
