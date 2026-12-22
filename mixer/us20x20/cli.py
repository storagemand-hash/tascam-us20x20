"""Command line for testing at the device.

  python3 -m us20x20.cli status [--hello] [--raw]   read status (changes nothing)
  python3 -m us20x20.cli meter [--seconds N]        show meters in the terminal (changes nothing)
  python3 -m us20x20.cli set [--dry-run] <cmd …>    send a setting, commands: us20x20/commands.py
  python3 -m us20x20.cli state show [PATH]          show app state (~/.config/us20x20/state.json)
  python3 -m us20x20.cli state set PATH VALUE       change app state and send it to the device
  python3 -m us20x20.cli state write                write the complete app state to the device
  python3 -m us20x20.cli scene list|save|load|delete [NAME]
  python3 -m us20x20.cli pin                        set the PIN for the web UI
"""
from __future__ import annotations

import argparse
import json
import sys
import time

from . import protocol as P
from .transport import DeviceGone, UsbTransport


def drain(t: UsbTransport, max_reads: int = 12) -> list[tuple[bytes, P.Reply]]:
    """Fetch replies until the device's queue is empty.

    The device collects replies in a queue; one read returns at most 64 bytes. If an
    element no longer fits completely, it comes again in full with the next read
    (observed at the device on 2026-12-22).
    """
    out = []
    for _ in range(max_reads):
        raw = t.recv()
        if not raw[len(P.REPLY_HEADER):].strip(bytes(1)):
            break
        out.append((raw, P.parse_reply(raw)))
    return out


def read_status(t: UsbTransport, raw: bool = False, timeout: float = 0.5) -> dict:
    """Send the status query once and merge all replies. Changes nothing on the device."""
    drain(t)                                     # discard old entries from the queue
    t.send(P.STATUS_QUERY)
    want = {0x18, 0x1A, 0x1B, 0xC1, 0x32, 0x33, 0x34}
    status, debug, i = {}, [], 0
    deadline = time.monotonic() + timeout
    while not want <= status.keys() and time.monotonic() < deadline:
        time.sleep(0.02)
        for data, r in drain(t):
            i += 1
            if raw:
                print(f"  Reply {i}: {data.rstrip(bytes(1)).hex(' ')}")
            status.update(r.status)
            debug += r.debug
    if raw and debug:
        print("  Firmware log: " + "".join(debug).replace("\n", " | "))
    return status


def show_status(s: dict):
    def get(tag, fmt=lambda v: v):
        return fmt(s[tag]) if tag in s else "– (no reply)"
    print(f"Device       {get(0x34)}")
    print(f"Firmware     {get(0x32, lambda v: f'{v / 100:.2f}')}  Build {get(0x33, lambda v: f'{v:04d}')}")
    print(f"Built        {get(0x35)} {s.get(0x36, '')}")
    print(f"Mode         {get(0xC1, lambda v: P.MODES.get(v, v))}")
    print(f"Samplerate   {get(0x18, lambda v: f'{v} Hz')}")
    print(f"Clock        {get(0x1A, lambda v: P.CLOCK_SOURCES.get(v, v))}, "
          f"{get(0x1B, lambda v: 'locked' if v else 'NOT locked')}")


NAMES = [f"MIC {i}" for i in range(1, 9)] + ["LINE 9", "LINE 10", "COAX L", "COAX R"] + \
        [f"OPT {i}" for i in range(1, 9)]          # assignment per USB-PROTOCOL.md
BAR = 40            # characters for −60 … 0 dB
FLOOR = -60.0


def bar(db: float, peak: float) -> str:
    n = 0 if db <= FLOOR else round((db - FLOOR) / -FLOOR * BAR)
    pk = None if peak <= FLOOR else min(BAR - 1, round((peak - FLOOR) / -FLOOR * BAR))
    cells = []
    for i in range(BAR):
        c = "█" if i < n else " "
        if i == pk and i >= n:
            c = "│"
        col = "32" if i < BAR * 0.7 else ("33" if i < BAR * 0.9 else "31")
        cells.append(f"\x1b[{col}m{c}")
    return "".join(cells) + "\x1b[0m"


def show_meter(seconds: float | None):
    from .poller import Poller
    peaks, hold = [FLOOR] * 22, [0.0] * 22
    with UsbTransport() as t:
        p = Poller(t).start()
        t0 = time.monotonic()
        print("\x1b[2J", end="")
        try:
            while seconds is None or time.monotonic() - t0 < seconds:
                time.sleep(0.05)
                if p.error:
                    raise p.error
                raw = p.levels.channels + p.levels.master
                names = NAMES + ["MASTER L", "MASTER R"]
                now = time.monotonic()
                lines = ["\x1b[H\x1b[1mUS-20x20 meters\x1b[0m  (Ctrl+C quits)  "
                         f"Channel meters: after compressor, before fader\x1b[K", "\x1b[K"]
                for i, (name, v) in enumerate(zip(names, raw)):
                    db = P.meter_to_db(v)
                    if db >= peaks[i] or now - hold[i] > 1.5:
                        peaks[i], hold[i] = max(db, FLOOR), now
                    txt = "  −∞  " if db == float("-inf") else f"{db:6.1f}"
                    if i == 20:
                        lines.append("\x1b[K")
                    lines.append(f"{i + 1 if i < 20 else '':>2} {name:<9}{txt} dB {bar(db, peaks[i])}"
                                 f" {v:5d}\x1b[K")
                st = p.status
                lines += ["\x1b[K", f"{P.MODES.get(st.get(0xC1), '?')}, {st.get(0x18, '?')} Hz, "
                          f"Clock {P.CLOCK_SOURCES.get(st.get(0x1A), '?')}"
                          f"{'' if st.get(0x1B, 1) else ' NOT locked'}\x1b[K"]
                print("\n".join(lines), flush=True)
        except KeyboardInterrupt:
            pass
        finally:
            p.stop()


def peak_summary(seconds: float):
    """Read for N seconds and print the highest value per channel (for checks without a display)."""
    from .poller import Poller
    mx = [0] * 22
    with UsbTransport() as t:
        p = Poller(t)
        p.drain()
        t0 = time.monotonic()
        while time.monotonic() - t0 < seconds:
            p.poll_once()
            mx = [max(a, b) for a, b in zip(mx, p.levels.channels + p.levels.master)]
            time.sleep(0.025)
    names = NAMES + ["MASTER L", "MASTER R"]
    for i, (name, v) in enumerate(zip(names, mx)):
        db = P.meter_to_db(v)
        mark = "  <-- Signal" if db > -50 else ""
        print(f"{i + 1 if i < 20 else '':>2} {name:<9} {v:5d}  "
              f"{'  −∞' if v == 0 else f'{db:6.1f}'} dB{mark}")


def parse_value(text: str):
    """Value from the command line: -inf → None, numbers, on/off, otherwise text."""
    t = text.strip()
    if t.lower() in ("-inf", "−∞", "none", "null", "lcf"):
        return None
    if t.lower() in ("on", "true"):
        return True
    if t.lower() in ("off", "false"):
        return False
    if t.lower() in ("inf", "∞"):
        return "inf"
    try:
        f = float(t)
        if f != f or f in (float("inf"), float("-inf")):
            return t
        return int(f) if f == int(f) and "." not in t else f
    except ValueError:
        return t


def current_mode(t: UsbTransport) -> int:
    return read_status(t).get(0xC1, 1)


def send_all(t: UsbTransport, msgs: list[bytes]) -> int:
    from .state import pack
    packed = pack(msgs)
    for m in packed:
        t.send(m)
    return len(packed)


def state(a):
    from .store import Store
    store = Store()
    st = store.load_state()
    if a.action == "show":
        if a.path:
            print(json.dumps(_get_json(st, a.path), ensure_ascii=False, indent=1))
        else:
            for path, v in st.paths():
                print(f"{path:<28} {v}")
        print(f"\nsaved in device: {'no, there are changes' if st.unsaved else 'yes'}")
        return
    with UsbTransport() as t:
        mode = current_mode(t)
        if a.action == "set":
            if not a.path or a.value is None:
                sys.exit("Usage: state set PATH VALUE")
            msgs = st.set(a.path, parse_value(a.value), mode=mode)
            n = send_all(t, msgs)
            store.save_state(st)
            print(f"{a.path} = {st.get(a.path)}  ({n} message(s))")
        elif a.action == "write":
            t0 = time.monotonic()
            msgs = st.full_dump(mode)
            n = send_all(t, msgs)
            print(f"App state written: {len(msgs)} commands in {n} messages, "
                  f"{(time.monotonic() - t0) * 1000:.0f} ms, mode {P.MODES.get(mode, mode)}")


def _get_json(st, path):
    v = st.get(path)
    return json.loads(json.dumps(v, default=str)) if isinstance(v, dict) else v


def scene(a):
    from .store import Store
    store = Store()
    if a.action == "list":
        for s in store.list_scenes():
            print(f"{s['name']:<40} {time.strftime('%Y-%m-%d %H:%M', time.localtime(s['modified']))}")
        return
    if not a.name:
        sys.exit("Name missing")
    if a.action == "save":
        store.save_scene(a.name, store.load_state())
        print(f"Scene \"{a.name}\" saved")
    elif a.action == "delete":
        store.delete_scene(a.name)
        print(f"Scene \"{a.name}\" deleted")
    elif a.action == "load":
        st = store.load_scene(a.name)
        st.unsaved = True
        with UsbTransport() as t:
            n = send_all(t, st.full_dump(current_mode(t)))
        store.save_state(st)
        print(f"Scene \"{a.name}\" loaded and written to the device ({n} messages)")


def pin():
    import getpass
    from .store import Store
    p1 = getpass.getpass("New PIN (4–12 digits): ")
    if p1 != getpass.getpass("Repeat PIN: "):
        sys.exit("The two entries do not match")
    try:
        Store().set_pin(p1)
    except ValueError as e:
        sys.exit(str(e))
    print("PIN saved")


def main(argv=None):
    ap = argparse.ArgumentParser(prog="us20x20")
    sub = ap.add_subparsers(dest="cmd", required=True)
    st = sub.add_parser("status", help="read status, changes nothing")
    st.add_argument("--hello", action="store_true", help="send 8a 02 01 first, like the panel")
    st.add_argument("--raw", action="store_true", help="show raw replies")
    me = sub.add_parser("meter", help="show meters, changes nothing")
    me.add_argument("--seconds", type=float, help="quit after N seconds")
    me.add_argument("--peaks", action="store_true", help="no display, print peak values at the end")
    se = sub.add_parser("set", help="send a setting (see us20x20/commands.py)")
    se.add_argument("--dry-run", action="store_true", help="only show bytes, send nothing")
    se.add_argument("words", nargs=argparse.REMAINDER)
    sa = sub.add_parser("state", help="show app state, change it, write it to the device")
    sa.add_argument("action", choices=["show", "set", "write"])
    sa.add_argument("path", nargs="?")
    sa.add_argument("value", nargs="?")
    sc = sub.add_parser("scene", help="manage scenes")
    sc.add_argument("action", choices=["list", "save", "load", "delete"])
    sc.add_argument("name", nargs="?")
    sub.add_parser("pin", help="set the PIN for the web UI")
    a = ap.parse_args(argv)
    if a.cmd in ("state", "scene", "pin"):
        from .state import StateError
        try:
            {"state": state, "scene": scene}.get(a.cmd, lambda _a: pin())(a)
        except (StateError, ValueError, FileNotFoundError) as e:
            sys.exit(f"Error: {e}")
        except DeviceGone as e:
            sys.exit(f"Device not reachable: {e}")
        return
    if a.cmd == "set":
        from .commands import CommandError, build
        try:
            data, allow = build(a.words)
        except CommandError as e:
            sys.exit(f"Error: {e}")
        print(data.hex(" "))
        if a.dry_run:
            return
        try:
            with UsbTransport() as t:
                t.send(data, allow)
        except DeviceGone as e:
            sys.exit(f"Device not reachable: {e}")
        print("sent")
        return
    if a.cmd == "meter":
        try:
            if a.peaks:
                peak_summary(a.seconds or 10)
            else:
                show_meter(a.seconds)
        except DeviceGone as e:
            sys.exit(f"Device not reachable: {e}")
        return
    try:
        with UsbTransport() as t:
            if a.cmd == "status":
                if a.hello:
                    t.send(P.HELLO)
                    print("8a 02 01 sent")
                show_status(read_status(t, raw=a.raw))
    except DeviceGone as e:
        sys.exit(f"Device not reachable: {e}")


if __name__ == "__main__":
    main()
