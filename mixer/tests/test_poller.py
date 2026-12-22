"""Poller without a device: a stub plays back replies from the captures."""
import pathlib
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from us20x20 import protocol as P  # noqa: E402
from us20x20.poller import Poller  # noqa: E402

EMPTY = P.REPLY_HEADER + bytes(60)


def h(s):
    return bytes.fromhex(s.replace(" ", "")).ljust(64, b"\0")


class FakeTransport:
    def __init__(self, replies):
        self.replies = list(replies)
        self.sent = []

    def send(self, data, allow=frozenset()):
        self.sent.append(data)

    def recv(self):
        return self.replies.pop(0) if self.replies else EMPTY


class PollerTest(unittest.TestCase):
    def test_round_at_device(self):
        # two replies to 71 01, read like this at the device on 2026-12-22 (channel 1 with value 1000 added)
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
        self.assertNotIn((P.B_CH, 11), p.levels.seen)      # leftovers after 00 00 do not count

    def test_status_and_gr(self):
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

    def test_capture_replies(self):
        with open(ROOT / "tests" / "data" / "capture_in.txt") as f:
            replies = [bytes.fromhex(line.strip()) for line in f if line.strip()]
        p = Poller(FakeTransport(replies))
        while p.t.replies:
            p.drain()
        self.assertEqual(len(p.levels.seen), 22)
        self.assertTrue(all(0 <= v <= 0xFFFF for v in p.levels.channels + p.levels.master))


if __name__ == "__main__":
    unittest.main()
