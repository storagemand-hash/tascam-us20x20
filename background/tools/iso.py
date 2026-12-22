import subprocess, math
from tone import TS
def recording(p, channels=12):
    """(time, [peak per channel in dBFS]) per URB from the recording stream EP 0x83 (S24_3LE)"""
    r = subprocess.Popen([TS, "-r", p, "-Y", "usb.endpoint_address==0x83 && usb.iso.data", "-T", "fields", "-e", "frame.time_relative", "-e", "usb.iso.data"], stdout=subprocess.PIPE, text=True)
    fb = 3 * channels
    for line in r.stdout:
        t, h = line.rstrip("\n").split("\t"); pk = [0] * channels
        for part in h.split(","):
            b = bytes.fromhex(part.replace(":", ""))
            for i in range(0, len(b) - fb + 1, fb):
                for k in range(channels):
                    o = i + 3 * k; v = abs(int.from_bytes(b[o:o+3], "little", signed=True))
                    if v > pk[k]: pk[k] = v
        yield float(t), [20 * math.log10(max(x, 1) / 8388607) for x in pk], len(h)

