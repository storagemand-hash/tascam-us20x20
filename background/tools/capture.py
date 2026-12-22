#!/usr/bin/env python3
"""
Request a capture on the host (from the Windows VM).

The capture service must be running on the host (~/Documents/capture-service.sh).
It captures on usbmon4 and puts the file at Z:\\windows-uebergabe\\mitschnitte\\NAME.pcapng.

  python capture.py start NAME DURATION   requests a capture and waits until it is running (then perform the action)
  python capture.py wait NAME             waits until the capture is finished, prints path and packet count

From your own Python script:
  from capture import start, wait
  start("25_ch1_pan_C_L", 20); time.sleep(3); <action>; wait("25_ch1_pan_C_L")

Note: Windows sometimes sees new files on Z: only after a few seconds.
So choose a generous duration (action + 15 s).
"""
import os, re, sys, time

Z = os.environ.get("TASCAM_Z", "Z:\\")
REQUESTS = os.path.join(Z, "auftraege")
CAPTURES = os.path.join(Z, "windows-uebergabe", "mitschnitte")


def _wait_for(name, extensions, timeout):
    t0 = time.time()
    while time.time() - t0 < timeout:
        for e in extensions:
            p = os.path.join(REQUESTS, name + e)
            if os.path.exists(p):
                return e, p
        time.sleep(0.3)
    return None, None


def start(name, duration, timeout=30):
    if not re.fullmatch(r"[A-Za-z0-9_.+-]{1,80}", name) or not 1 <= int(duration) <= 900:
        raise SystemExit("Name only from A-Z a-z 0-9 _ . + - (max. 80 characters), duration 1–900 s")
    os.makedirs(REQUESTS, exist_ok=True)
    if os.path.exists(os.path.join(CAPTURES, name + ".pcapng")):
        raise SystemExit(f"Capture {name} already exists")
    with open(os.path.join(REQUESTS, name + ".request"), "w") as f:
        f.write(str(int(duration)))
    e, p = _wait_for(name, (".running", ".done", ".error"), timeout)
    if e == ".running":
        print(f"running: {name} ({duration} s)")
        return
    if e == ".error":
        raise SystemExit("Error: " + open(p).read())
    if e == ".done":
        raise SystemExit("Capture was already finished before the VM saw it running – choose a longer duration")
    raise SystemExit("No answer from the host. Is capture-service.sh running on the host? Ask the user.")


def wait(name, timeout=960):
    e, p = _wait_for(name, (".done", ".error"), timeout)
    if e == ".done":
        info = open(p).read().strip().splitlines()
        os.remove(p)
        print(f"done: {os.path.join(CAPTURES, name + '.pcapng')}  " + " ".join(l for l in info if "Packets captured" in l))
        return os.path.join(CAPTURES, name + ".pcapng")
    if e == ".error":
        raise SystemExit("Error: " + open(p).read())
    raise SystemExit("Timeout while waiting for " + name)


if __name__ == "__main__":
    if len(sys.argv) == 4 and sys.argv[1] == "start":
        start(sys.argv[2], int(sys.argv[3]))
    elif len(sys.argv) == 3 and sys.argv[1] == "wait":
        wait(sys.argv[2])
    else:
        print(__doc__)
        sys.exit(1)
