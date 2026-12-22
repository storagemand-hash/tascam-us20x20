#!/usr/bin/env python3
"""
Mitschnitt auf dem Host anfordern (aus der Windows-VM).

Auf dem Host muss der Mitschnitt-Dienst laufen (~/Documents/mitschnitt-dienst.sh).
Er schneidet mit usbmon4 mit und legt die Datei nach Z:\\windows-uebergabe\\mitschnitte\\NAME.pcapng.

  python mitschnitt.py start NAME DAUER    fordert an und wartet, bis der Mitschnitt läuft (dann Aktion ausführen)
  python mitschnitt.py warte NAME          wartet, bis der Mitschnitt fertig ist, gibt Pfad und Paketzahl aus

Im eigenen Python-Skript:
  from mitschnitt import start, warte
  start("25_ch1_pan_C_L", 20); time.sleep(3); <Aktion>; warte("25_ch1_pan_C_L")

Hinweis: Windows sieht neue Dateien auf Z: manchmal erst nach einigen Sekunden.
Die Dauer deshalb großzügig wählen (Aktion + 15 s).
"""
import os, re, sys, time

Z = os.environ.get("TASCAM_Z", "Z:\\")
AUF = os.path.join(Z, "auftraege")
MITSCHNITTE = os.path.join(Z, "windows-uebergabe", "mitschnitte")


def _warte_auf(name, endungen, timeout):
    t0 = time.time()
    while time.time() - t0 < timeout:
        for e in endungen:
            p = os.path.join(AUF, name + e)
            if os.path.exists(p):
                return e, p
        time.sleep(0.3)
    return None, None


def start(name, dauer, timeout=30):
    if not re.fullmatch(r"[A-Za-z0-9_.+-]{1,80}", name) or not 1 <= int(dauer) <= 900:
        raise SystemExit("Name nur aus A-Z a-z 0-9 _ . + - (max. 80 Zeichen), Dauer 1–900 s")
    os.makedirs(AUF, exist_ok=True)
    if os.path.exists(os.path.join(MITSCHNITTE, name + ".pcapng")):
        raise SystemExit(f"Mitschnitt {name} existiert schon")
    with open(os.path.join(AUF, name + ".auftrag"), "w") as f:
        f.write(str(int(dauer)))
    e, p = _warte_auf(name, (".laeuft", ".fertig", ".fehler"), timeout)
    if e == ".laeuft":
        print(f"läuft: {name} ({dauer} s)")
        return
    if e == ".fehler":
        raise SystemExit("Fehler: " + open(p).read())
    if e == ".fertig":
        raise SystemExit("Mitschnitt war schon fertig, bevor die VM ihn laufen sah – Dauer größer wählen")
    raise SystemExit("Keine Antwort vom Host. Läuft mitschnitt-dienst.sh auf dem Host? Nutzer fragen.")


def warte(name, timeout=960):
    e, p = _warte_auf(name, (".fertig", ".fehler"), timeout)
    if e == ".fertig":
        info = open(p).read().strip().splitlines()
        os.remove(p)
        print(f"fertig: {os.path.join(MITSCHNITTE, name + '.pcapng')}  " + " ".join(l for l in info if "Packets captured" in l))
        return os.path.join(MITSCHNITTE, name + ".pcapng")
    if e == ".fehler":
        raise SystemExit("Fehler: " + open(p).read())
    raise SystemExit("Zeitüberschreitung beim Warten auf " + name)


if __name__ == "__main__":
    if len(sys.argv) == 4 and sys.argv[1] == "start":
        start(sys.argv[2], int(sys.argv[3]))
    elif len(sys.argv) == 3 and sys.argv[1] == "warte":
        warte(sys.argv[2])
    else:
        print(__doc__)
        sys.exit(1)
