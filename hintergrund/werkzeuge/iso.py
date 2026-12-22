import subprocess, math
from ton import TS
def aufnahme(p, kanaele=12):
    """(Zeit, [Spitze je Kanal in dBFS]) je URB aus dem Aufnahmestrom EP 0x83 (S24_3LE)"""
    r = subprocess.Popen([TS, "-r", p, "-Y", "usb.endpoint_address==0x83 && usb.iso.data", "-T", "fields", "-e", "frame.time_relative", "-e", "usb.iso.data"], stdout=subprocess.PIPE, text=True)
    fb = 3 * kanaele
    for z in r.stdout:
        t, h = z.rstrip("\n").split("\t"); sp = [0] * kanaele
        for teil in h.split(","):
            b = bytes.fromhex(teil.replace(":", ""))
            for i in range(0, len(b) - fb + 1, fb):
                for k in range(kanaele):
                    o = i + 3 * k; v = abs(int.from_bytes(b[o:o+3], "little", signed=True))
                    if v > sp[k]: sp[k] = v
        yield float(t), [20 * math.log10(max(x, 1) / 8388607) for x in sp], len(h)

