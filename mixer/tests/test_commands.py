"""Command-line text commands → bytes, without a device."""
import pathlib
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from us20x20 import protocol as P               # noqa: E402
from us20x20.commands import CommandError, build  # noqa: E402
from us20x20.transport import Refused, check     # noqa: E402

CASES = {
    "fader 20 -10": "610204620214 8102f6",
    "fader 9 -inf": "610204620209 810281",
    "pan 1 L20": "610204620201 820281",
    "pan 1 R20": "610204620201 82027f",
    "pan 1 C": "610204620201 820200",
    "mute 1 on": "610204620201 830201",
    "phase 1 on": "610204620201 850201",
    "eq 1 lomid 0 18000 1 on": "610204620201 510202 52020c 53023f 540202 550201",
    "eq 1 low lcf 80 on": "610204620201 510201 5202ff 530205 5402ff 550201",
    "comp 1 0 1 2 10 0 on": "610204620201 910200 92020a 930202 940201 950200 960201 970201",
    "master 6": "610202620201 810206 610202620202 810206",
    "master-mute on": "610202620201 830201 610202620202 830201",
    "aux 1 1 pre -inf": "610204620201 4101 610205620201 4201 440202 450281 4601",
    "aux-master 2 -13": "610202620201 4101 610205620202 4201 440201 4502f3 4601",
    "reverb room": "d10202 d20219 d3020e d4023c d501",
    "return -20 on": "4702ec 480201",
    "route 10 pc 20": "610203620214 4101 61020162020a 4201 4301",
    "route 1 master L": "610202620201 4101 610201620201 4201 4301",
    "route 20 aux 4": "610205620204 4101 610201620214 4201 4301",
    "pc-stereo off": "490200",
    "bypass on": "4a0201",
    "coax aes": "860202",
    "clock int": "190201",
    "rate 48000": "170480bb0000",
}


class Commands(unittest.TestCase):
    def test_bytes(self):
        for text, hexs in CASES.items():
            with self.subTest(text):
                data, allow = build(text.split())
                self.assertEqual(data.hex(), hexs.replace(" ", ""))
                check(data, allow)                       # passes the protection in the transport

    def test_errors(self):
        for text in ["", "fader 21 0", "fader 1 7", "pan 1 L21", "eq 1 high 0 1000 on", "eq 1 himid 0 1000 on",
                     "eq 1 lomid 0 1001 1 on", "comp 1 0 1.2 2 10 0 on", "comp 1 0 1 2 15 0 on",
                     "route 1 channel 1", "clock word", "save", "save confirm", "rate 32000", "aux 1 5 pre 0", "foo"]:
            with self.subTest(text), self.assertRaises(CommandError):
                build(text.split())

    def test_permissions(self):
        data, allow = build("save --confirm".split())
        self.assertEqual(data, P.save_into_unit())
        check(data, allow)
        with self.assertRaises(Refused):
            check(data)
        data, allow = build("clock word --confirm-external".split())
        check(data, allow)
        with self.assertRaises(Refused):
            check(data)

    def test_protection_unknown(self):
        for hexs in ["7101ff01", "61020462020999 0201", "a2", "6102046202"]:
            with self.subTest(hexs), self.assertRaises(Refused):
                check(bytes.fromhex(hexs.replace(" ", "")))


if __name__ == "__main__":
    unittest.main()


class Values(unittest.TestCase):
    def test_parse_value(self):
        from us20x20.cli import parse_value
        for text, v in [("-10", -10), ("-inf", None), ("inf", "inf"), ("on", True), ("off", False),
                        ("2.5", 2.5), ("pre", "pre"), ("pc:3", "pc:3"), ("Snare", "Snare"), ("nan", "nan")]:
            with self.subTest(text):
                self.assertEqual(parse_value(text), v)
