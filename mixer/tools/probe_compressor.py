"""Step 4: compressor on channel 9 on (−32, ∞:1) and off again, logging the meter.
Requires: cable LINE OUT 3 → LINE IN 9, test tone −12 dBFS on Computer 3 (aplay), monitor knobs down."""
import sys, time
sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parent.parent))
from us20x20 import protocol as P
from us20x20.transport import UsbTransport
from us20x20.poller import Poller
ON  = P.compressor(9, threshold=-32, ratio=255, attack=2, release=1, gain=0, on=True)
OFF = P.compressor(9, threshold=0, ratio=10, attack=2, release=1, gain=0, on=False)   # panel's initial values
print("ON :", ON.hex(" ")); print("OFF:", OFF.hex(" "))
with UsbTransport() as t:
    p = Poller(t, gr_channels=[9]); p.drain()
    t0 = time.monotonic(); last = -1; sent_on = sent_off = False; mx = {}
    while (el := time.monotonic() - t0) < 13:
        if el > 4 and not sent_on:
            t.send(ON); sent_on = True; print(f"{el:5.2f}s compressor ON sent")
        if el > 8.5 and not sent_off:
            t.send(OFF); sent_off = True; print(f"{el:5.2f}s compressor OFF sent")
        p.poll_once()
        sec = int(el * 2)
        db = P.meter_to_db(p.levels.channels[8]); gr = p.levels.gr.get(9)
        mx[sec] = max(mx.get(sec, -999), db)
        if sec != last:
            last = sec
            print(f"{el:5.2f}s  channel 9 {db:6.1f} dB   GR {('%.1f dB' % -P.meter_to_db(gr)) if gr else '–'}")
        time.sleep(0.025)
