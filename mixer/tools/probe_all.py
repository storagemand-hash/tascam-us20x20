"""Step 5: every parameter once there and back, measured with a test tone and the meters.

Setup: cable LINE OUT 3 → LINE IN 9, mode AUDIO I/F, LINE OUT 1–2/PHONES knobs down.
The test tone (1 kHz, −12 dBFS) plays via ALSA on Computer 3. Measured are channel 9 (after
the compressor, before the fader) and master L/R.

Safety: first, LINE OUT 3 ← Computer 3 is set. This way no channel or master signal can
get back onto the cable (no feedback). During the run, output 3 is only switched to
Computer 4 (silent). If channel 9 still rises above −6 dB, the run is aborted.
At the end all touched values are back at the state the panel writes on startup.
Nothing is saved.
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
    "fader 9 0", "pan 9 C", "mute 9 off", "phase 9 off",
    "comp 9 0 1 2 10 0 off",
    "eq 9 low 0 80 off", "eq 9 lomid 0 300 1 off", "eq 9 himid 0 1200 1 off", "eq 9 high 0 5000 off",
    "aux 9 1 off -inf", "aux 9 2 off -inf", "aux 9 3 off -inf", "aux 9 4 off -inf",
]
# panel state on startup (captures 02b, 95b) for the global values
GLOBAL_START = [
    "master -inf", "master-mute off", "pc-stereo on", "bypass off", "coax spdif", "clock int",
    "reverb hall", "return -18 on",
    "aux-master 1 -22", "aux-master 2 0", "aux-master 3 0", "aux-master 4 0",
]


def start_tone():
    """1 kHz, −12 dBFS, Computer 3 only, streamed to aplay (runs until terminate)."""
    import threading
    a = 8388607 * 10 ** (-12 / 20)
    per = [round(a * math.sin(2 * math.pi * i / 48)).to_bytes(3, "little", signed=True) for i in range(48)]
    block = b"".join(b"\0\0\0" * 2 + x + b"\0\0\0" * 17 for x in per) * 100      # 0.1 s
    proc = subprocess.Popen(["aplay", "-q", "-D", ALSA, "-t", "raw", "-f", "S24_3LE", "-c", "20",
                             "-r", "48000"], stdin=subprocess.PIPE)

    def feed():
        try:
            while proc.poll() is None:
                proc.stdin.write(block)
        except (BrokenPipeError, ValueError, OSError):
            pass
        try:
            proc.stdin.close()
        except (BrokenPipeError, OSError):
            pass
    threading.Thread(target=feed, daemon=True).start()
    return proc


class Probe:
    def __init__(self, t):
        self.t = t
        self.p = Poller(t)
        self.p.drain()
        self.results = []

    def set(self, *cmds):
        for b in cmds:
            data, allow = build(b.split())
            self.t.send(data, allow)
            time.sleep(0.01)

    def measure(self, sec=0.6, settle=0.4, limit=-6.0):
        """After a short wait, measure peak values over sec: (channel 9, master L, master R) in dB."""
        t0 = time.monotonic()
        while time.monotonic() - t0 < settle:
            self.p.poll_once()
            time.sleep(0.02)
        mx = [0, 0, 0]
        t0 = time.monotonic()
        while time.monotonic() - t0 < sec:
            self.p.poll_once()
            lv = self.p.levels
            mx = [max(a, b) for a, b in zip(mx, [lv.channels[8]] + lv.master)]
            time.sleep(0.02)
        db = [P.meter_to_db(v) for v in mx]
        if db[0] > limit:
            self.set("mute 9 on", "master-mute on")
            raise SystemExit(f"ABORT: channel 9 at {db[0]:.1f} dB – feedback? Channel 9 and master muted.")
        return db

    def step(self, name, cmds, expect=None, limit=-6.0):
        """limit: channel 9 above it = abort. Higher for EQ boosts, the meter sits after the EQ."""
        self.set(*cmds)
        db = self.measure(limit=limit)
        txt = "  ".join("   −∞" if math.isinf(v) else f"{v:6.1f}" for v in db)
        ok = "" if expect is None else ("  ok" if expect(*db) else "  DEVIATION")
        line = f"{name:<46} K9/ML/MR {txt}{ok}"
        print(line, flush=True)
        self.results.append((name, db, ok.strip()))
        return db


def near(x, target, tol=1.0):
    return abs(x - target) <= tol


def silent(x):
    return x < -50          # noise floor of the other channels on the master is −55 … −75 dB


def main():
    with UsbTransport() as t:
        pr = Probe(t)
        pr.set("route 3 pc 3")                                   # protection against feedback first
        aplay = start_tone()
        try:
            time.sleep(1.0)
            print("== Base setting")
            pr.set(*CH9_START, "master 0", "master-mute off", "pc-stereo off", "return -inf on",
                   "aux-master 1 0", "bypass off")
            b = pr.step("Base setting: K9 0 dB, master 0 dB, PC→Stereo off", [],
                           lambda k, l, r: near(k, -12.2) and l > -40 and near(l, r))
            ml = b[1]

            print("== Channel strip")
            pr.step("fader 9 -10", ["fader 9 -10"], lambda k, l, r: near(k, -12.2) and near(l, ml - 10))
            pr.step("fader 9 -inf", ["fader 9 -inf"], lambda k, l, r: silent(l) and silent(r))
            pr.step("fader 9 0", ["fader 9 0"], lambda k, l, r: near(l, ml))
            pr.step("pan 9 L20", ["pan 9 L20"], lambda k, l, r: l > ml and r < ml - 30)
            pr.step("pan 9 R20", ["pan 9 R20"], lambda k, l, r: l < ml - 30 and r > ml)
            pr.step("pan 9 C", ["pan 9 C"], lambda k, l, r: near(l, ml) and near(r, ml))
            pr.step("mute 9 on", ["mute 9 on"], lambda k, l, r: silent(l) and silent(r))
            pr.step("mute 9 off", ["mute 9 off"], lambda k, l, r: near(l, ml))
            pr.step("phase 9 on (peak level unchanged)", ["phase 9 on"], lambda k, l, r: near(l, ml))
            pr.step("phase 9 off", ["phase 9 off"], lambda k, l, r: near(l, ml))

            print("== EQ channel 9 (also: does the channel meter measure after the EQ?)")
            pr.step("EQ on, all bands 0 dB", ["eq 9 low 0 80 on", "eq 9 lomid 0 300 1 on",
                                                   "eq 9 himid 0 1200 1 on", "eq 9 high 0 5000 on"],
                       lambda k, l, r: near(l, ml))
            pr.step("eq 9 himid +12 1000 Q1", ["eq 9 himid 12 1000 1 on"], lambda k, l, r: l > ml + 8, limit=1)
            pr.step("eq 9 himid -12 1000 Q1", ["eq 9 himid -12 1000 1 on"], lambda k, l, r: l < ml - 8)
            pr.step("eq 9 himid 0", ["eq 9 himid 0 1200 1 on"], lambda k, l, r: near(l, ml))
            pr.step("eq 9 lomid +12 1000 Q1", ["eq 9 lomid 12 1000 1 on"], lambda k, l, r: l > ml + 8, limit=1)
            pr.step("eq 9 lomid 0", ["eq 9 lomid 0 300 1 on"], lambda k, l, r: near(l, ml))
            pr.step("eq 9 low Low Cut 1600 Hz", ["eq 9 low lcf 1600 on"], lambda k, l, r: l < ml - 3)
            pr.step("eq 9 low 0 80", ["eq 9 low 0 80 on"], lambda k, l, r: near(l, ml))
            pr.step("eq 9 high +12 1700", ["eq 9 high 12 1700 on"], lambda k, l, r: l > ml + 2, limit=1)
            pr.step("eq 9 high 0 5000", ["eq 9 high 0 5000 on"], lambda k, l, r: near(l, ml))
            pr.step("eq 9 himid +12, EQ off", ["eq 9 himid 12 1000 1 on", "eq 9 low 0 80 off",
                                                  "eq 9 lomid 0 300 1 off", "eq 9 himid 12 1000 1 off",
                                                  "eq 9 high 0 5000 off"], lambda k, l, r: near(l, ml))
            pr.set("eq 9 himid 0 1200 1 off")

            print("== Compressor channel 9")
            pr.step("comp 9 Gain +6, Ratio 1", ["comp 9 0 1 2 10 6 on"], lambda k, l, r: near(k, -6.2))
            pr.step("comp 9 -20 4:1", ["comp 9 -20 4 2 10 0 on"], lambda k, l, r: near(k, -18, 1.5))
            pr.step("comp 9 initial values off", ["comp 9 0 1 2 10 0 off"], lambda k, l, r: near(k, -12.2))

            print("== Master")
            pr.step("master -10", ["master -10"], lambda k, l, r: near(l, ml - 10) and near(r, ml - 10))
            pr.step("master 0", ["master 0"], lambda k, l, r: near(l, ml))
            pr.step("master-mute on", ["master-mute on"], lambda k, l, r: silent(l) and silent(r))
            pr.step("master-mute off", ["master-mute off"], lambda k, l, r: near(l, ml))

            print("== Computer Out to Stereo BUS (channel 9 muted)")
            pr.step("mute 9 on", ["mute 9 on"], lambda k, l, r: silent(l) and silent(r))
            pr.step("pc-stereo on: Computer 3 → Master L", ["pc-stereo on"], lambda k, l, r: l > -30 and silent(r))
            pr.step("pc-stereo off", ["pc-stereo off"], lambda k, l, r: silent(l))

            print("== AUX 1 and reverb (channel 9 fader −∞, AUX PRE, STUDIO with 0.4 s reverb time)")
            pr.set("reverb studio")
            pr.step("fader 9 -inf, return 0 on (no AUX yet)", ["mute 9 off", "fader 9 -inf", "return 0 on"],
                       lambda k, l, r: silent(l))
            wet = pr.step("aux 9 1 pre 0, aux-master 1 0", ["aux 9 1 pre 0", "aux-master 1 0"],
                              lambda k, l, r: l > -40 and r > -40)
            pr.step("aux-master 1 -inf", ["aux-master 1 -inf"], lambda k, l, r: silent(l) and silent(r))
            pr.step("aux-master 1 0", ["aux-master 1 0"], lambda k, l, r: near(l, wet[1], 3))
            pr.step("aux 9 1 pre -10", ["aux 9 1 pre -10"], lambda k, l, r: near(l, wet[1] - 10, 3))
            pr.step("aux 9 1 pre 0", ["aux 9 1 pre 0"], lambda k, l, r: near(l, wet[1], 3))
            pr.step("return -10 on", ["return -10 on"], lambda k, l, r: near(l, wet[1] - 10, 3))
            pr.step("return 0 off (reverb off)", ["return 0 off"], lambda k, l, r: silent(l))
            pr.step("return 0 on", ["return 0 on"], lambda k, l, r: near(l, wet[1], 3))
            pr.step("reverb plate", ["reverb plate"], lambda k, l, r: l > -40)
            pr.set("reverb studio")
            time.sleep(3)                                        # let PLATE (2.7 s) decay
            pr.step("aux 9 1 post 0 (fader −∞ → nothing)", ["aux 9 1 post 0"], lambda k, l, r: silent(l))
            pr.step("aux 9 1 post 0, fader 9 0 → direct + reverb", ["fader 9 0"],
                       lambda k, l, r: l > -25 and r > -25)       # the sum can partly cancel at 1 kHz
            pr.step("mute 9 on (also affects AUX)", ["aux 9 1 pre 0", "mute 9 on"], lambda k, l, r: silent(l))
            pr.set("aux 9 1 off -inf", "mute 9 off", "fader 9 -inf")
            time.sleep(4)                                        # let the reverb decay
            for aux in (2, 3, 4):
                pr.step(f"aux 9 {aux} pre 0 (does not feed the reverb)", ["aux 9 1 off -inf", f"aux 9 {aux} pre 0"],
                           lambda k, l, r: silent(l))
                pr.set(f"aux 9 {aux} off -inf")
            pr.set("return -inf on", "fader 9 0")
            time.sleep(3)                                        # let the reverb decay

            print("== Routing")
            pr.step("route 3 pc 4 (silent channel)", ["route 3 pc 4"], lambda k, l, r: silent(k))
            pr.step("route 3 pc 3", ["route 3 pc 3"], lambda k, l, r: near(k, -12.2))

            print("== Device")
            pr.step("bypass on", ["comp 9 -32 inf 2 10 0 on", "bypass on"], None)
            pr.step("bypass off", ["bypass off"], lambda k, l, r: near(k, -31.9, 1.5))
            pr.set("comp 9 0 1 2 10 0 off")
            pr.step("coax aes / spdif (not measured)", ["coax aes", "coax spdif"], None)
            pr.step("clock int (unchanged)", ["clock int"], None)
        finally:
            print("== Back to initial values")
            pr.set(*CH9_START, *GLOBAL_START, "route 3 pc 3")
            aplay.terminate()
            aplay.wait()
    dev = [n for n, _, ok in pr.results if ok == "DEVIATION"]
    print(f"\n{len(pr.results)} steps, {len(dev)} deviations" + (": " + "; ".join(dev) if dev else ""))


if __name__ == "__main__":
    main()
