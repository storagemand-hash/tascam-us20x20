#!/usr/bin/env python3
"""
Auswertung von USBPcap-Mitschnitten (.pcapng) des TASCAM US-20x20.

Zeigt alle Nicht-Audio-Transfers (Control, Bulk, Interrupt) eines Geräts als Tabelle:
Zeit, Endpoint, Richtung, Setup-Paket (bmRequestType, bRequest, wValue, wIndex, wLength) und Daten.

Benötigt Wireshark (tshark) und Python 3. Nur die Standardbibliothek wird verwendet.

Beispiele (PowerShell, im Ordner phase2):
  python usb_auswertung.py ..\\mitschnitte\\00_leerlauf.pcapng --geraete
      -> listet USB-Adressen im Mitschnitt; die des US-20x20 merken (oder automatisch)
  python usb_auswertung.py ..\\mitschnitte\\20_ch1_fader_0dB_-10dB.pcapng
      -> alle Steuer-Transfers des US-20x20
  python usb_auswertung.py ..\\mitschnitte\\20_ch1_fader_0dB_-10dB.pcapng --basis ..\\mitschnitte\\00_leerlauf.pcapng
      -> nur Transfers, die im Leerlauf-Mitschnitt nicht vorkommen (die interessanten)
  python usb_auswertung.py ... --csv ergebnis.csv
"""
import argparse
import collections
import csv
import os
import shutil
import subprocess
import sys

WUNSCH_FELDER = [
    "frame.number",
    "frame.time_relative",
    "usb.device_address",
    "usb.endpoint_address",
    "usb.transfer_type",
    "usb.irp_info.direction",
    "usb.control_stage",
    "usb.bmRequestType",
    "usb.setup.bRequest",
    "usb.setup.wValue",
    "usb.setup.wIndex",
    "usb.setup.wLength",
    "usb.data_fragment",
    "usb.capdata",
]
TYP = {"0x00": "ISO", "0x01": "INT", "0x02": "CTRL", "0x03": "BULK"}


def finde_tshark():
    t = shutil.which("tshark")
    if t:
        return t
    for p in (r"C:\Program Files\Wireshark\tshark.exe", r"C:\Program Files (x86)\Wireshark\tshark.exe"):
        if os.path.exists(p):
            return p
    sys.exit("tshark nicht gefunden. Wireshark installieren oder tshark in den PATH aufnehmen.")


def gueltige_felder(tshark):
    """Nur Felder verwenden, die diese Wireshark-Version kennt."""
    out = subprocess.run([tshark, "-G", "fields"], capture_output=True, text=True, errors="replace").stdout
    bekannt = {z.split("\t")[2] for z in out.splitlines() if z.startswith("F\t") and z.count("\t") >= 2}
    felder = [f for f in WUNSCH_FELDER if f in bekannt]
    fehlend = [f for f in WUNSCH_FELDER if f not in bekannt]
    if fehlend:
        print("Hinweis: diese Felder kennt tshark nicht und werden ausgelassen:", ", ".join(fehlend), file=sys.stderr)
    return felder


def lese(tshark, datei, felder, filter_):
    cmd = [tshark, "-r", datei, "-Y", filter_, "-T", "fields", "-E", "separator=\t", "-E", "occurrence=f"]
    for f in felder:
        cmd += ["-e", f]
    r = subprocess.run(cmd, capture_output=True, text=True, errors="replace")
    if r.returncode != 0:
        sys.exit("tshark-Fehler:\n" + r.stderr)
    zeilen = []
    for z in r.stdout.splitlines():
        werte = z.split("\t")
        werte += [""] * (len(felder) - len(werte))
        zeilen.append(dict(zip(felder, werte)))
    return zeilen


def hexnorm(s):
    return s.replace(":", "").replace(" ", "").lower()


def geraete_uebersicht(tshark, datei, felder):
    zeilen = lese(tshark, datei, felder, "usb")
    zaehl = collections.Counter()
    for z in zeilen:
        zaehl[(z.get("usb.device_address", ""), TYP.get(z.get("usb.transfer_type", ""), z.get("usb.transfer_type", "")),
               z.get("usb.endpoint_address", ""))] += 1
    print("Adresse  Typ   Endpoint  Pakete")
    for (a, t, e), n in sorted(zaehl.items(), key=lambda x: (x[0][0], x[0][1], x[0][2])):
        print(f"{a:>7}  {t:<5} {e:<9} {n}")
    print("\nDas US-20x20 hat isochrone Endpoints 0x83 (IN), 0x07 (OUT) und 0x85 (Feedback),")
    print("Bulk 0x02/0x81 (MIDI). Diese Adresse mit --adresse angeben (oder Automatik vertrauen).")


def rate_adresse(tshark, datei, felder):
    zeilen = lese(tshark, datei, felder, "usb.transfer_type == 0x00")
    zaehl = collections.Counter(z.get("usb.device_address", "") for z in zeilen
                                if z.get("usb.endpoint_address", "").lower() in ("0x83", "0x07", "0x85"))
    if not zaehl:
        return None
    return zaehl.most_common(1)[0][0]


def signatur(z, mit_in_daten):
    richtung_in = z.get("usb.irp_info.direction", "") in ("1", "0x01") or z.get("usb.endpoint_address", "").lower().startswith("0x8")
    daten = hexnorm(z.get("usb.data_fragment", "") or z.get("usb.capdata", ""))
    if richtung_in and not mit_in_daten:
        daten = "<in>"
    return (z.get("usb.endpoint_address", ""), z.get("usb.transfer_type", ""), z.get("usb.bmRequestType", ""),
            z.get("usb.setup.bRequest", ""), z.get("usb.setup.wValue", ""), z.get("usb.setup.wIndex", ""), daten)


def zeile_text(z):
    typ = TYP.get(z.get("usb.transfer_type", ""), z.get("usb.transfer_type", ""))
    d = z.get("usb.irp_info.direction", "")
    richtung = "←Gerät" if d in ("1", "0x01") else ("→Gerät" if d in ("0", "0x00") else "")
    setup = ""
    if z.get("usb.bmRequestType"):
        setup = (f"bmRT={z.get('usb.bmRequestType')} bReq={z.get('usb.setup.bRequest')} "
                 f"wVal={z.get('usb.setup.wValue')} wIdx={z.get('usb.setup.wIndex')} wLen={z.get('usb.setup.wLength')}")
    daten = hexnorm(z.get("usb.data_fragment", "") or z.get("usb.capdata", ""))
    daten = " ".join(daten[i:i + 2] for i in range(0, len(daten), 2))
    return (f"{z.get('frame.number', ''):>6} {float(z.get('frame.time_relative') or 0):8.3f}s "
            f"EP {z.get('usb.endpoint_address', ''):<5} {typ:<4} {richtung:<6} {setup}  {daten}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("datei", help="Mitschnitt (.pcapng)")
    ap.add_argument("--geraete", action="store_true", help="nur USB-Adressen im Mitschnitt auflisten")
    ap.add_argument("--adresse", help="USB-Adresse des US-20x20 (sonst automatisch über die Audio-Endpoints)")
    ap.add_argument("--basis", help="Vergleichs-Mitschnitt (z. B. Leerlauf); dort vorkommende Transfers ausblenden")
    ap.add_argument("--mit-in-daten", action="store_true",
                    help="beim Vergleich auch Antwortdaten vom Gerät berücksichtigen (sonst ändern Meter-Werte alles)")
    ap.add_argument("--csv", help="Ergebnis zusätzlich als CSV speichern")
    a = ap.parse_args()

    tshark = finde_tshark()
    felder = gueltige_felder(tshark)
    if a.geraete:
        geraete_uebersicht(tshark, a.datei, felder)
        return

    adr = a.adresse or rate_adresse(tshark, a.datei, felder)
    if not adr:
        sys.exit("US-20x20 nicht automatisch erkannt (keine Audio-Endpoints im Mitschnitt). Mit --geraete nachsehen "
                 "und --adresse angeben.")
    print(f"US-20x20 = USB-Adresse {adr}", file=sys.stderr)
    filt = f"usb.device_address == {adr} && usb.transfer_type != 0x00"
    zeilen = lese(tshark, a.datei, felder, filt)

    if a.basis:
        badr = a.adresse or rate_adresse(tshark, a.basis, felder) or adr
        basis = collections.Counter(signatur(z, a.mit_in_daten)
                                    for z in lese(tshark, a.basis, felder,
                                                  f"usb.device_address == {badr} && usb.transfer_type != 0x00"))
        neu = []
        for z in zeilen:
            s = signatur(z, a.mit_in_daten)
            if basis[s] > 0:
                basis[s] -= 1
            else:
                neu.append(z)
        print(f"{len(zeilen)} Steuer-Transfers, davon {len(neu)} nicht im Basis-Mitschnitt:\n", file=sys.stderr)
        zeilen = neu

    for z in zeilen:
        print(zeile_text(z))

    if a.csv:
        with open(a.csv, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=felder)
            w.writeheader()
            w.writerows(zeilen)
        print(f"\nCSV: {a.csv}", file=sys.stderr)


if __name__ == "__main__":
    main()
