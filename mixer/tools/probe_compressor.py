"""Schritt 4: Kompressor Kanal 9 an (−32, ∞:1) und wieder aus, Pegel mitschreiben.
Voraussetzung: Kabel LINE OUT 3 → LINE IN 9, Testton −12 dBFS auf Computer 3 (aplay), Regler unten."""
import sys, time
sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parent.parent))
from us20x20 import protocol as P
from us20x20.transport import UsbTransport
from us20x20.poller import Poller
AN  = P.compressor(9, threshold=-32, ratio=255, attack=2, release=1, gain=0, on=True)
AUS = P.compressor(9, threshold=0, ratio=10, attack=2, release=1, gain=0, on=False)   # Startwerte des Panels
print("AN :", AN.hex(" ")); print("AUS:", AUS.hex(" "))
with UsbTransport() as t:
    p = Poller(t, gr_channels=[9]); p.drain()
    t0 = time.monotonic(); last = -1; sent_on = sent_off = False; mx = {}
    while (el := time.monotonic() - t0) < 13:
        if el > 4 and not sent_on:
            t.send(AN); sent_on = True; print(f"{el:5.2f}s Kompressor AN gesendet")
        if el > 8.5 and not sent_off:
            t.send(AUS); sent_off = True; print(f"{el:5.2f}s Kompressor AUS gesendet")
        p.poll_once()
        sek = int(el * 2)
        db = P.meter_to_db(p.levels.channels[8]); gr = p.levels.gr.get(9)
        mx[sek] = max(mx.get(sek, -999), db)
        if sek != last:
            last = sek
            print(f"{el:5.2f}s  Kanal 9 {db:6.1f} dB   GR {('%.1f dB' % -P.meter_to_db(gr)) if gr else '–'}")
        time.sleep(0.025)
