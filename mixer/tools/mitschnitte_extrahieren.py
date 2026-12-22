#!/usr/bin/env python3
"""Zieht die Vendor-Nachrichten aus allen Mitschnitten und schreibt sie als Testdaten.

Ergebnis:
  tests/daten/mitschnitt_out.txt  jede verschiedene gesendete Nachricht (0x40/0x1D) als Hex,
                                  dazu wie oft und in welchem Mitschnitt sie zuerst vorkam
  tests/daten/mitschnitt_in.txt   jede verschiedene Antwort (0xC0/0x1E) als Hex

Aufruf: python3 tools/mitschnitte_extrahieren.py [MITSCHNITT-ORDNER]
tshark liest die Datei über die Standardeingabe, so stören Rechte am Ordner nicht.
"""
import collections
import pathlib
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

PROJEKT = pathlib.Path(__file__).resolve().parent.parent
ORDNER = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else PROJEKT.parent.parent / "tascam-us20x20-archiv" / "mitschnitte"
ZIEL = PROJEKT / "tests" / "daten"


def lies(datei):
    filt = "usb.transfer_type == 2 && ((usb.setup.bRequest == 0x1d && usb.data_fragment) || usb.control.Response)"
    with open(datei, "rb") as f:
        r = subprocess.run(["tshark", "-r", "-", "-Y", filt, "-T", "fields",
                            "-e", "usb.setup.bRequest", "-e", "usb.data_fragment", "-e", "usb.control.Response"],
                           stdin=f, capture_output=True, text=True)
    aus, ein = [], []
    for z in r.stdout.splitlines():
        teile = (z.split("\t") + ["", "", ""])[:3]
        req, daten, antwort = teile
        if daten and req.strip() in ("29", "0x1d", "0x001d"):
            aus.append(daten.replace(":", "").strip())
        elif antwort:
            h = antwort.replace(":", "").strip()
            if h.startswith("a1030100"):
                ein.append(h)
    return datei, aus, ein


def main():
    dateien = sorted(ORDNER.rglob("*.pcapng"))
    if not dateien:
        sys.exit(f"keine Mitschnitte in {ORDNER}")
    aus_n, aus_erst, ein = collections.Counter(), {}, set()
    with ThreadPoolExecutor(4) as ex:
        for datei, aus, e in ex.map(lies, dateien):
            name = str(datei.relative_to(ORDNER))
            for h in aus:
                aus_n[h] += 1
                aus_erst.setdefault(h, name)
            ein.update(e)
            print(f"{name}: {len(aus)} gesendet, {len(e)} Antworten", file=sys.stderr)
    ZIEL.mkdir(parents=True, exist_ok=True)
    with open(ZIEL / "mitschnitt_out.txt", "w") as f:
        f.write("# hex\tanzahl\terster_mitschnitt\n")
        for h in sorted(aus_n):
            f.write(f"{h}\t{aus_n[h]}\t{aus_erst[h]}\n")
    with open(ZIEL / "mitschnitt_in.txt", "w") as f:
        for h in sorted(ein):
            f.write(h + "\n")
    print(f"{len(dateien)} Mitschnitte: {len(aus_n)} verschiedene gesendete Nachrichten, {len(ein)} verschiedene Antworten")


if __name__ == "__main__":
    main()
