"""Poller ohne Gerät: eine Attrappe spielt Antworten aus den Mitschnitten ab."""
import pathlib
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from us20x20 import protocol as P  # noqa: E402
from us20x20.poller import Poller  # noqa: E402

LEER = P.REPLY_HEADER + bytes(60)


def h(s):
    return bytes.fromhex(s.replace(" ", "")).ljust(64, b"\0")


class FakeTransport:
    def __init__(self, replies):
        self.replies = list(replies)
        self.sent = []

    def send(self, data, allow=frozenset()):
        self.sent.append(data)

    def recv(self):
        return self.replies.pop(0) if self.replies else LEER


class PollerTest(unittest.TestCase):
    def test_umlauf_am_geraet(self):
        # zwei Antworten auf 71 01, so am 22.12.2026 am Gerät gelesen (Kanal 1 mit Wert 1000 ergänzt)
        a = h("a1030100 6102046202017203e803 610204620202720300 00" + "".join(
            f"610204 6202{n:02x} 72030000" for n in range(3, 7)))
        b = h("a1030100 610204620213 72030000 610204620214 72030500 610202620201 72038804"
              " 610202620202 72038904 0000 0462020b 7203")
        p = Poller(FakeTransport([a, b]))
        p.poll_once()
        self.assertEqual(p.t.sent, [P.METER_QUERY])
        self.assertEqual(p.levels.channels[0], 1000)
        self.assertEqual(p.levels.channels[19], 5)
        self.assertEqual(p.levels.master, [0x488, 0x489])
        self.assertNotIn((P.B_CH, 11), p.levels.seen)      # Reste hinter 00 00 zählen nicht

    def test_status_und_gr(self):
        st = h("a1030100 180480bb0000 1a0201 1b0201 c10201 61020462020a b2030d21")
        p = Poller(FakeTransport([st]), gr_channels=[10, 11])
        p.poll_once(with_status=True)
        p.poll_once()
        p.poll_once()
        p.poll_once()
        self.assertEqual(p.t.sent, [P.STATUS_QUERY, P.METER_QUERY, P.gr_query(10), P.METER_QUERY,
                                    P.METER_QUERY, P.gr_query(11)])
        self.assertEqual(p.status[0x18], 48000)
        self.assertEqual(p.levels.gr[10], 0x210D)

    def test_mitschnitt_antworten(self):
        with open(ROOT / "tests" / "daten" / "mitschnitt_in.txt") as f:
            replies = [bytes.fromhex(z.strip()) for z in f if z.strip()]
        p = Poller(FakeTransport(replies))
        while p.t.replies:
            p.drain()
        self.assertEqual(len(p.levels.seen), 22)
        self.assertTrue(all(0 <= v <= 0xFFFF for v in p.levels.channels + p.levels.master))


if __name__ == "__main__":
    unittest.main()
