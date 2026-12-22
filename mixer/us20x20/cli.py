"""Kommandozeile zum Testen am Gerät.

  python3 -m us20x20.cli status [--hello] [--raw]   Status lesen (ändert nichts)
  python3 -m us20x20.cli meter [--sekunden N]       Pegel im Terminal anzeigen (ändert nichts)
  python3 -m us20x20.cli set [--trocken] <Befehl …> Einstellung senden, Befehle: us20x20/befehle.py
  python3 -m us20x20.cli zustand zeigen [PFAD]       App-Stand anzeigen (~/.config/us20x20/state.json)
  python3 -m us20x20.cli zustand setze PFAD WERT     App-Stand ändern und ans Gerät senden
  python3 -m us20x20.cli zustand schreiben           kompletten App-Stand ins Gerät schreiben
  python3 -m us20x20.cli szene liste|speichern|laden|loeschen [NAME]
  python3 -m us20x20.cli pin                         PIN für die Web-Oberfläche setzen
"""
from __future__ import annotations

import argparse
import json
import sys
import time

from . import protocol as P
from .transport import DeviceGone, UsbTransport


def drain(t: UsbTransport, max_reads: int = 12) -> list[tuple[bytes, P.Reply]]:
    """Antworten holen, bis die Warteschlange des Geräts leer ist.

    Das Gerät sammelt Antworten in einer Warteschlange; ein Lesevorgang liefert höchstens
    64 Bytes. Passt ein Element nicht mehr ganz hinein, kommt es im nächsten Lesevorgang
    vollständig noch einmal (am 22.12.2026 am Gerät beobachtet).
    """
    out = []
    for _ in range(max_reads):
        raw = t.recv()
        if not raw[len(P.REPLY_HEADER):].strip(bytes(1)):
            break
        out.append((raw, P.parse_reply(raw)))
    return out


def read_status(t: UsbTransport, raw: bool = False, timeout: float = 0.5) -> dict:
    """Statusabfrage einmal senden und alle Antworten zusammenführen. Ändert nichts am Gerät."""
    drain(t)                                     # Altes aus der Warteschlange verwerfen
    t.send(P.STATUS_QUERY)
    want = {0x18, 0x1A, 0x1B, 0xC1, 0x32, 0x33, 0x34}
    status, debug, i = {}, [], 0
    deadline = time.monotonic() + timeout
    while not want <= status.keys() and time.monotonic() < deadline:
        time.sleep(0.02)
        for data, r in drain(t):
            i += 1
            if raw:
                print(f"  Antwort {i}: {data.rstrip(bytes(1)).hex(' ')}")
            status.update(r.status)
            debug += r.debug
    if raw and debug:
        print("  Firmware-Protokoll: " + "".join(debug).replace("\n", " | "))
    return status


def show_status(s: dict):
    def get(tag, fmt=lambda v: v):
        return fmt(s[tag]) if tag in s else "– (keine Antwort)"
    print(f"Gerät        {get(0x34)}")
    print(f"Firmware     {get(0x32, lambda v: f'{v / 100:.2f}')}  Build {get(0x33, lambda v: f'{v:04d}')}")
    print(f"Erstellt     {get(0x35)} {s.get(0x36, '')}")
    print(f"Betriebsart  {get(0xC1, lambda v: P.MODES.get(v, v))}")
    print(f"Samplerate   {get(0x18, lambda v: f'{v} Hz')}")
    print(f"Clock        {get(0x1A, lambda v: P.CLOCK_SOURCES.get(v, v))}, "
          f"{get(0x1B, lambda v: 'eingerastet' if v else 'NICHT eingerastet')}")


NAMES = [f"MIC {i}" for i in range(1, 9)] + ["LINE 9", "LINE 10", "COAX L", "COAX R"] + \
        [f"OPT {i}" for i in range(1, 9)]          # Belegung laut USB-SCHNITTSTELLE.md
BAR = 40            # Zeichen für −60 … 0 dB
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
                lines = ["\x1b[H\x1b[1mUS-20x20 Pegel\x1b[0m  (Strg+C beendet)  "
                         f"Kanal-Meter: hinter Kompressor, vor Fader\x1b[K", "\x1b[K"]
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
                          f"{'' if st.get(0x1B, 1) else ' NICHT eingerastet'}\x1b[K"]
                print("\n".join(lines), flush=True)
        except KeyboardInterrupt:
            pass
        finally:
            p.stop()


def peak_summary(seconds: float):
    """N Sekunden lesen und je Kanal den höchsten Wert ausgeben (für Proben ohne Bildschirm)."""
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
    """Wert von der Kommandozeile: -inf → None, Zahlen, an/aus, sonst Text."""
    t = text.strip()
    if t.lower() in ("-inf", "−∞", "none", "null", "lcf"):
        return None
    if t.lower() in ("an", "true", "ein"):
        return True
    if t.lower() in ("aus", "false"):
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


def zustand(a):
    from .store import Store
    store = Store()
    st = store.load_state()
    if a.aktion == "zeigen":
        if a.pfad:
            print(json.dumps(_get_json(st, a.pfad), ensure_ascii=False, indent=1))
        else:
            for path, v in st.paths():
                print(f"{path:<28} {v}")
        print(f"\nim Gerät gespeichert: {'nein, es gibt Änderungen' if st.unsaved else 'ja'}")
        return
    with UsbTransport() as t:
        mode = current_mode(t)
        if a.aktion == "setze":
            if not a.pfad or a.wert is None:
                sys.exit("Aufruf: zustand setze PFAD WERT")
            msgs = st.set(a.pfad, parse_value(a.wert), mode=mode)
            n = send_all(t, msgs)
            store.save_state(st)
            print(f"{a.pfad} = {st.get(a.pfad)}  ({n} Nachricht(en))")
        elif a.aktion == "schreiben":
            t0 = time.monotonic()
            msgs = st.full_dump(mode)
            n = send_all(t, msgs)
            print(f"App-Stand geschrieben: {len(msgs)} Kommandos in {n} Nachrichten, "
                  f"{(time.monotonic() - t0) * 1000:.0f} ms, Betriebsart {P.MODES.get(mode, mode)}")


def _get_json(st, path):
    v = st.get(path)
    return json.loads(json.dumps(v, default=str)) if isinstance(v, dict) else v


def szene(a):
    from .store import Store
    store = Store()
    if a.aktion == "liste":
        for s in store.list_scenes():
            print(f"{s['name']:<40} {time.strftime('%d.%m.%Y %H:%M', time.localtime(s['geaendert']))}")
        return
    if not a.name:
        sys.exit("Name fehlt")
    if a.aktion == "speichern":
        store.save_scene(a.name, store.load_state())
        print(f"Szene „{a.name}“ gespeichert")
    elif a.aktion == "loeschen":
        store.delete_scene(a.name)
        print(f"Szene „{a.name}“ gelöscht")
    elif a.aktion == "laden":
        st = store.load_scene(a.name)
        st.unsaved = True
        with UsbTransport() as t:
            n = send_all(t, st.full_dump(current_mode(t)))
        store.save_state(st)
        print(f"Szene „{a.name}“ geladen und ins Gerät geschrieben ({n} Nachrichten)")


def pin():
    import getpass
    from .store import Store
    p1 = getpass.getpass("Neue PIN (4–12 Ziffern): ")
    if p1 != getpass.getpass("PIN wiederholen: "):
        sys.exit("Die beiden Eingaben stimmen nicht überein")
    try:
        Store().set_pin(p1)
    except ValueError as e:
        sys.exit(str(e))
    print("PIN gespeichert")


def main(argv=None):
    ap = argparse.ArgumentParser(prog="us20x20")
    sub = ap.add_subparsers(dest="cmd", required=True)
    st = sub.add_parser("status", help="Status lesen, ändert nichts")
    st.add_argument("--hello", action="store_true", help="vorher 8a 02 01 senden wie das Panel")
    st.add_argument("--raw", action="store_true", help="Antworten roh zeigen")
    me = sub.add_parser("meter", help="Pegel anzeigen, ändert nichts")
    me.add_argument("--sekunden", type=float, help="nach N Sekunden beenden")
    me.add_argument("--spitzen", action="store_true", help="ohne Anzeige, am Ende Höchstwerte ausgeben")
    se = sub.add_parser("set", help="Einstellung senden (siehe us20x20/befehle.py)")
    se.add_argument("--trocken", action="store_true", help="nur Bytes zeigen, nichts senden")
    se.add_argument("worte", nargs=argparse.REMAINDER)
    zu = sub.add_parser("zustand", help="App-Stand zeigen, ändern, ins Gerät schreiben")
    zu.add_argument("aktion", choices=["zeigen", "setze", "schreiben"])
    zu.add_argument("pfad", nargs="?")
    zu.add_argument("wert", nargs="?")
    sz = sub.add_parser("szene", help="Szenen verwalten")
    sz.add_argument("aktion", choices=["liste", "speichern", "laden", "loeschen"])
    sz.add_argument("name", nargs="?")
    sub.add_parser("pin", help="PIN für die Web-Oberfläche setzen")
    a = ap.parse_args(argv)
    if a.cmd in ("zustand", "szene", "pin"):
        from .state import StateError
        try:
            {"zustand": zustand, "szene": szene}.get(a.cmd, lambda _a: pin())(a)
        except (StateError, ValueError, FileNotFoundError) as e:
            sys.exit(f"Fehler: {e}")
        except DeviceGone as e:
            sys.exit(f"Gerät nicht erreichbar: {e}")
        return
    if a.cmd == "set":
        from .befehle import BefehlFehler, build
        try:
            data, allow = build(a.worte)
        except BefehlFehler as e:
            sys.exit(f"Fehler: {e}")
        print(data.hex(" "))
        if a.trocken:
            return
        try:
            with UsbTransport() as t:
                t.send(data, allow)
        except DeviceGone as e:
            sys.exit(f"Gerät nicht erreichbar: {e}")
        print("gesendet")
        return
    if a.cmd == "meter":
        try:
            if a.spitzen:
                peak_summary(a.sekunden or 10)
            else:
                show_meter(a.sekunden)
        except DeviceGone as e:
            sys.exit(f"Gerät nicht erreichbar: {e}")
        return
    try:
        with UsbTransport() as t:
            if a.cmd == "status":
                if a.hello:
                    t.send(P.HELLO)
                    print("8a 02 01 gesendet")
                show_status(read_status(t, raw=a.raw))
    except DeviceGone as e:
        sys.exit(f"Gerät nicht erreichbar: {e}")


if __name__ == "__main__":
    main()
