import math, os, struct, sys, time, wave, winsound, subprocess
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
R = 48000
def ton(pfad, stufen, f=1000):
    """stufen = [(dBFS oder None, Sekunden)], Spitzenpegel, nur links"""
    b = bytearray(); n = 0
    for db, s in stufen:
        a = 0 if db is None else 32767 * 10 ** (db / 20)
        N = int(R * s)
        for i in range(N):
            h = min(1, i / 480, (N - i) / 480)          # 10 ms Ein-/Ausblendung
            b += struct.pack("<hh", round(a * h * math.sin(2 * math.pi * f * n / R)), 0); n += 1
    with wave.open(pfad, "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(R); w.writeframes(bytes(b))
def spiele(p): winsound.PlaySound(p, winsound.SND_FILENAME | winsound.SND_ASYNC)
def da(p, t=70):
    t0 = time.time()
    while not os.path.exists(p) and time.time() - t0 < t: time.sleep(1)
    if not os.path.exists(p): raise SystemExit("Datei noch nicht sichtbar: " + p)
TS = r"C:\Program Files\Wireshark\tshark.exe"
def antworten(p):
    """(Zeit, {(Block, Kanal, Tag): Wert}) – auch bei abgeschnittenen Antworten"""
    r = subprocess.run([TS, "-r", p, "-Y", "usb.control.Response", "-T", "fields", "-e", "frame.time_relative", "-e", "usb.control.Response"], capture_output=True, text=True)
    for z in r.stdout.splitlines():
        t, h = z.split("\t"); b = bytes.fromhex(h.replace(":", ""))
        if b[:4] != b"\xa1\x03\x01\x00": continue
        i, blk, ch, d = 4, None, None, {}
        while i + 1 < len(b):
            tag, typ = b[i], b[i+1]; i += 2
            n = {1: 0, 2: 1, 3: 2, 4: 4}.get(typ)
            if n is None or i + n > len(b): break
            v = int.from_bytes(b[i:i+n], "little"); i += n
            if tag == 0x61: blk = v
            elif tag == 0x62: ch = v
            else: d[(blk, ch, tag)] = v
        yield float(t), d
