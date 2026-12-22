"""Schritt 5: jeden Parameter einmal hin und zurück, mit Messung über Testton und Meter.

Aufbau: Kabel LINE OUT 3 → LINE IN 9, Betriebsart AUDIO I/F, Regler LINE OUT 1–2/PHONES unten.
Der Testton (1 kHz, −12 dBFS) läuft über ALSA auf Computer 3. Gemessen werden Kanal 9 (hinter
dem Kompressor, vor dem Fader) und Master L/R.

Sicherheit: Als Erstes wird LINE OUT 3 ← Computer 3 gesetzt. Damit kann kein Kanal- oder
Mastersignal auf das Kabel zurück (keine Rückkopplung). Ausgang 3 wird im Ablauf nur auf
Computer 4 (still) umgelegt. Steigt Kanal 9 trotzdem über −6 dB, wird abgebrochen.
Am Ende stehen alle berührten Werte auf dem Stand, den das Panel beim Start schreibt.
Gespeichert wird nichts.
"""
import math
import pathlib
import subprocess
import sys
import time

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from us20x20 import protocol as P          # noqa: E402
from us20x20.commands import build          # noqa: E402
from us20x20.poller import Poller          # noqa: E402
from us20x20.transport import UsbTransport  # noqa: E402

ALSA = "hw:US20x20,0"

CH9_START = [
    "fader 9 0", "pan 9 C", "mute 9 aus", "phase 9 aus",
    "comp 9 0 1 2 10 0 aus",
    "eq 9 low 0 80 aus", "eq 9 lomid 0 300 1 aus", "eq 9 himid 0 1200 1 aus", "eq 9 high 0 5000 aus",
    "aux 9 1 aus -inf", "aux 9 2 aus -inf", "aux 9 3 aus -inf", "aux 9 4 aus -inf",
]
# Stand des Panels beim Start (Mitschnitte 02b, 95b) für die globalen Werte
GLOBAL_START = [
    "master -inf", "master-mute aus", "pc-stereo an", "bypass aus", "coax spdif", "clock int",
    "reverb hall", "return -18 an",
    "aux-master 1 -22", "aux-master 2 0", "aux-master 3 0", "aux-master 4 0",
]


def ton_starten():
    """1 kHz, −12 dBFS, nur Computer 3, als Strom an aplay (läuft bis terminate)."""
    import threading
    a = 8388607 * 10 ** (-12 / 20)
    per = [round(a * math.sin(2 * math.pi * i / 48)).to_bytes(3, "little", signed=True) for i in range(48)]
    block = b"".join(b"\0\0\0" * 2 + x + b"\0\0\0" * 17 for x in per) * 100      # 0,1 s
    proc = subprocess.Popen(["aplay", "-q", "-D", ALSA, "-t", "raw", "-f", "S24_3LE", "-c", "20",
                             "-r", "48000"], stdin=subprocess.PIPE)

    def speisen():
        try:
            while proc.poll() is None:
                proc.stdin.write(block)
        except (BrokenPipeError, ValueError, OSError):
            pass
        try:
            proc.stdin.close()
        except (BrokenPipeError, OSError):
            pass
    threading.Thread(target=speisen, daemon=True).start()
    return proc


class Probe:
    def __init__(self, t):
        self.t = t
        self.p = Poller(t)
        self.p.drain()
        self.ergebnisse = []

    def set(self, *befehle):
        for b in befehle:
            data, allow = build(b.split())
            self.t.send(data, allow)
            time.sleep(0.01)

    def miss(self, sek=0.6, ruhe=0.4, grenze=-6.0):
        """Nach kurzer Wartezeit Spitzenwerte über sek messen: (Kanal 9, Master L, Master R) in dB."""
        t0 = time.monotonic()
        while time.monotonic() - t0 < ruhe:
            self.p.poll_once()
            time.sleep(0.02)
        mx = [0, 0, 0]
        t0 = time.monotonic()
        while time.monotonic() - t0 < sek:
            self.p.poll_once()
            lv = self.p.levels
            mx = [max(a, b) for a, b in zip(mx, [lv.channels[8]] + lv.master)]
            time.sleep(0.02)
        db = [P.meter_to_db(v) for v in mx]
        if db[0] > grenze:
            self.set("mute 9 an", "master-mute an")
            raise SystemExit(f"ABBRUCH: Kanal 9 bei {db[0]:.1f} dB – Rückkopplung? Kanal 9 und Master stumm.")
        return db

    def schritt(self, name, befehle, erwartung=None, grenze=-6.0):
        """grenze: Kanal 9 darüber = Abbruch. Bei EQ-Anhebung höher, der Meter liegt hinter dem EQ."""
        self.set(*befehle)
        db = self.miss(grenze=grenze)
        txt = "  ".join("   −∞" if math.isinf(v) else f"{v:6.1f}" for v in db)
        ok = "" if erwartung is None else ("  ok" if erwartung(*db) else "  ABWEICHUNG")
        zeile = f"{name:<46} K9/ML/MR {txt}{ok}"
        print(zeile, flush=True)
        self.ergebnisse.append((name, db, ok.strip()))
        return db


def nahe(x, soll, tol=1.0):
    return abs(x - soll) <= tol


def still(x):
    return x < -50          # Grundrauschen der übrigen Kanäle auf dem Master liegt bei −55 … −75 dB


def main():
    with UsbTransport() as t:
        pr = Probe(t)
        pr.set("route 3 pc 3")                                   # Schutz gegen Rückkopplung zuerst
        aplay = ton_starten()
        try:
            time.sleep(1.0)
            print("== Grundstellung")
            pr.set(*CH9_START, "master 0", "master-mute aus", "pc-stereo aus", "return -inf an",
                   "aux-master 1 0", "bypass aus")
            b = pr.schritt("Grundstellung: K9 0 dB, Master 0 dB, PC→Stereo aus", [],
                           lambda k, l, r: nahe(k, -12.2) and l > -40 and nahe(l, r))
            ml = b[1]

            print("== Kanalzug")
            pr.schritt("fader 9 -10", ["fader 9 -10"], lambda k, l, r: nahe(k, -12.2) and nahe(l, ml - 10))
            pr.schritt("fader 9 -inf", ["fader 9 -inf"], lambda k, l, r: still(l) and still(r))
            pr.schritt("fader 9 0", ["fader 9 0"], lambda k, l, r: nahe(l, ml))
            pr.schritt("pan 9 L20", ["pan 9 L20"], lambda k, l, r: l > ml and r < ml - 30)
            pr.schritt("pan 9 R20", ["pan 9 R20"], lambda k, l, r: l < ml - 30 and r > ml)
            pr.schritt("pan 9 C", ["pan 9 C"], lambda k, l, r: nahe(l, ml) and nahe(r, ml))
            pr.schritt("mute 9 an", ["mute 9 an"], lambda k, l, r: still(l) and still(r))
            pr.schritt("mute 9 aus", ["mute 9 aus"], lambda k, l, r: nahe(l, ml))
            pr.schritt("phase 9 an (Spitzenpegel bleibt)", ["phase 9 an"], lambda k, l, r: nahe(l, ml))
            pr.schritt("phase 9 aus", ["phase 9 aus"], lambda k, l, r: nahe(l, ml))

            print("== EQ Kanal 9 (zugleich: misst der Kanal-Meter hinter dem EQ?)")
            pr.schritt("EQ an, alle Bänder 0 dB", ["eq 9 low 0 80 an", "eq 9 lomid 0 300 1 an",
                                                   "eq 9 himid 0 1200 1 an", "eq 9 high 0 5000 an"],
                       lambda k, l, r: nahe(l, ml))
            pr.schritt("eq 9 himid +12 1000 Q1", ["eq 9 himid 12 1000 1 an"], lambda k, l, r: l > ml + 8, grenze=1)
            pr.schritt("eq 9 himid -12 1000 Q1", ["eq 9 himid -12 1000 1 an"], lambda k, l, r: l < ml - 8)
            pr.schritt("eq 9 himid 0", ["eq 9 himid 0 1200 1 an"], lambda k, l, r: nahe(l, ml))
            pr.schritt("eq 9 lomid +12 1000 Q1", ["eq 9 lomid 12 1000 1 an"], lambda k, l, r: l > ml + 8, grenze=1)
            pr.schritt("eq 9 lomid 0", ["eq 9 lomid 0 300 1 an"], lambda k, l, r: nahe(l, ml))
            pr.schritt("eq 9 low Low Cut 1600 Hz", ["eq 9 low lcf 1600 an"], lambda k, l, r: l < ml - 3)
            pr.schritt("eq 9 low 0 80", ["eq 9 low 0 80 an"], lambda k, l, r: nahe(l, ml))
            pr.schritt("eq 9 high +12 1700", ["eq 9 high 12 1700 an"], lambda k, l, r: l > ml + 2, grenze=1)
            pr.schritt("eq 9 high 0 5000", ["eq 9 high 0 5000 an"], lambda k, l, r: nahe(l, ml))
            pr.schritt("eq 9 himid +12, EQ aus", ["eq 9 himid 12 1000 1 an", "eq 9 low 0 80 aus",
                                                  "eq 9 lomid 0 300 1 aus", "eq 9 himid 12 1000 1 aus",
                                                  "eq 9 high 0 5000 aus"], lambda k, l, r: nahe(l, ml))
            pr.set("eq 9 himid 0 1200 1 aus")

            print("== Kompressor Kanal 9")
            pr.schritt("comp 9 Gain +6, Ratio 1", ["comp 9 0 1 2 10 6 an"], lambda k, l, r: nahe(k, -6.2))
            pr.schritt("comp 9 -20 4:1", ["comp 9 -20 4 2 10 0 an"], lambda k, l, r: nahe(k, -18, 1.5))
            pr.schritt("comp 9 Startwerte aus", ["comp 9 0 1 2 10 0 aus"], lambda k, l, r: nahe(k, -12.2))

            print("== Master")
            pr.schritt("master -10", ["master -10"], lambda k, l, r: nahe(l, ml - 10) and nahe(r, ml - 10))
            pr.schritt("master 0", ["master 0"], lambda k, l, r: nahe(l, ml))
            pr.schritt("master-mute an", ["master-mute an"], lambda k, l, r: still(l) and still(r))
            pr.schritt("master-mute aus", ["master-mute aus"], lambda k, l, r: nahe(l, ml))

            print("== Computer Out to Stereo BUS (Kanal 9 stumm)")
            pr.schritt("mute 9 an", ["mute 9 an"], lambda k, l, r: still(l) and still(r))
            pr.schritt("pc-stereo an: Computer 3 → Master L", ["pc-stereo an"], lambda k, l, r: l > -30 and still(r))
            pr.schritt("pc-stereo aus", ["pc-stereo aus"], lambda k, l, r: still(l))

            print("== AUX 1 und Reverb (Kanal 9 Fader −∞, AUX PRE, STUDIO mit 0,4 s Nachhall)")
            pr.set("reverb studio")
            pr.schritt("fader 9 -inf, return 0 an (noch ohne AUX)", ["mute 9 aus", "fader 9 -inf", "return 0 an"],
                       lambda k, l, r: still(l))
            hall = pr.schritt("aux 9 1 pre 0, aux-master 1 0", ["aux 9 1 pre 0", "aux-master 1 0"],
                              lambda k, l, r: l > -40 and r > -40)
            pr.schritt("aux-master 1 -inf", ["aux-master 1 -inf"], lambda k, l, r: still(l) and still(r))
            pr.schritt("aux-master 1 0", ["aux-master 1 0"], lambda k, l, r: nahe(l, hall[1], 3))
            pr.schritt("aux 9 1 pre -10", ["aux 9 1 pre -10"], lambda k, l, r: nahe(l, hall[1] - 10, 3))
            pr.schritt("aux 9 1 pre 0", ["aux 9 1 pre 0"], lambda k, l, r: nahe(l, hall[1], 3))
            pr.schritt("return -10 an", ["return -10 an"], lambda k, l, r: nahe(l, hall[1] - 10, 3))
            pr.schritt("return 0 aus (Reverb aus)", ["return 0 aus"], lambda k, l, r: still(l))
            pr.schritt("return 0 an", ["return 0 an"], lambda k, l, r: nahe(l, hall[1], 3))
            pr.schritt("reverb plate", ["reverb plate"], lambda k, l, r: l > -40)
            pr.set("reverb studio")
            time.sleep(3)                                        # PLATE (2,7 s) ausklingen lassen
            pr.schritt("aux 9 1 post 0 (Fader −∞ → nichts)", ["aux 9 1 post 0"], lambda k, l, r: still(l))
            pr.schritt("aux 9 1 post 0, fader 9 0 → Direkt + Hall", ["fader 9 0"],
                       lambda k, l, r: l > -25 and r > -25)       # Summe kann sich bei 1 kHz teils auslöschen
            pr.schritt("mute 9 an (wirkt auch auf AUX)", ["aux 9 1 pre 0", "mute 9 an"], lambda k, l, r: still(l))
            pr.set("aux 9 1 aus -inf", "mute 9 aus", "fader 9 -inf")
            time.sleep(4)                                        # Hall ausklingen lassen
            for aux in (2, 3, 4):
                pr.schritt(f"aux 9 {aux} pre 0 (speist keinen Reverb)", ["aux 9 1 aus -inf", f"aux 9 {aux} pre 0"],
                           lambda k, l, r: still(l))
                pr.set(f"aux 9 {aux} aus -inf")
            pr.set("return -inf an", "fader 9 0")
            time.sleep(3)                                        # Hall ausklingen lassen

            print("== Routing")
            pr.schritt("route 3 pc 4 (stiller Kanal)", ["route 3 pc 4"], lambda k, l, r: still(k))
            pr.schritt("route 3 pc 3", ["route 3 pc 3"], lambda k, l, r: nahe(k, -12.2))

            print("== Gerät")
            pr.schritt("bypass an", ["comp 9 -32 inf 2 10 0 an", "bypass an"], None)
            pr.schritt("bypass aus", ["bypass aus"], lambda k, l, r: nahe(k, -31.9, 1.5))
            pr.set("comp 9 0 1 2 10 0 aus")
            pr.schritt("coax aes / spdif (ohne Messung)", ["coax aes", "coax spdif"], None)
            pr.schritt("clock int (unverändert)", ["clock int"], None)
        finally:
            print("== Zurück auf Startwerte")
            pr.set(*CH9_START, *GLOBAL_START, "route 3 pc 3")
            aplay.terminate()
            aplay.wait()
    abw = [n for n, _, ok in pr.ergebnisse if ok == "ABWEICHUNG"]
    print(f"\n{len(pr.ergebnisse)} Schritte, {len(abw)} Abweichungen" + (": " + "; ".join(abw) if abw else ""))


if __name__ == "__main__":
    main()
