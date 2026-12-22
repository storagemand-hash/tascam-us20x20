"""Tests für us20x20.protocol.

Laufen ohne Gerät: python3 -m unittest discover -s tests -v   (oder pytest, falls installiert)

Geprüft wird gegen
  - jedes Beispiel aus docs/USB-SCHNITTSTELLE.md (byte-genau über die Bau-Funktionen),
  - jede vom Panel gesendete Nachricht aus 91 Mitschnitten (tests/daten/mitschnitt_out.txt):
    zerlegen in Kommandos und wieder zusammensetzen muss exakt dieselben Bytes ergeben,
  - jede Antwort des Geräts (tests/daten/mitschnitt_in.txt) muss sich auswerten lassen.
Die Testdaten erzeugt tools/mitschnitte_extrahieren.py.
"""
import math
import pathlib
import re
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from us20x20 import protocol as P  # noqa: E402

DATEN = ROOT / "tests" / "daten"
DOKU = ROOT / "docs" / "USB-SCHNITTSTELLE.md"


def h(s: str) -> bytes:
    return bytes.fromhex(s.replace(" ", ""))


def mitschnitt_out():
    with open(DATEN / "mitschnitt_out.txt") as f:
        zeilen = f.read().splitlines()
    for z in zeilen:
        if not z.startswith("#"):
            hexs, anzahl, datei = z.split("\t")
            yield bytes.fromhex(hexs), datei


def mitschnitt_in():
    with open(DATEN / "mitschnitt_in.txt") as f:
        zeilen = f.read().splitlines()
    for z in zeilen:
        if z.strip():
            yield bytes.fromhex(z.strip())


# Beispiele aus USB-SCHNITTSTELLE.md und die Bau-Funktion, die sie erzeugen muss
DOKU_BEISPIELE = [
    ("61 02 04 62 02 14 81 02 f6", lambda: P.fader(20, -10)),
    ("61 02 04 62 02 01 82 02 81", lambda: P.pan(1, -20)),
    ("61 02 04 62 02 01 83 02 01", lambda: P.mute(1, True)),
    ("61 02 04 62 02 01 84 02 01", lambda: P.solo(1, True)),
    ("61 02 04 62 02 01 85 02 01", lambda: P.phase(1, True)),
    ("61 02 04 62 02 01 51 02 02 52 02 0c 53 02 3f 54 02 02 55 02 01", lambda: P.eq_band(1, 2, 0, 63, 2, True)),
    ("61 02 04 62 02 01 51 02 01 52 02 ff 53 02 05 54 02 ff 55 02 01", lambda: P.eq_band(1, 1, None, 5, None, True)),
    ("61 02 04 62 02 01 91 02 00 92 02 0a 93 02 02 94 02 01 95 02 00 96 02 01 97 02 01",
     lambda: P.compressor(1, 0, 10, 2, 1, 0, True)),
    ("61 02 02 62 02 01 81 02 06 61 02 02 62 02 02 81 02 06", lambda: P.master_fader(6)),
    ("61 02 02 62 02 01 83 02 01 61 02 02 62 02 02 83 02 01", lambda: P.master_mute(True)),
    ("61 02 04 62 02 01 41 01 61 02 05 62 02 01 42 01 44 02 02 45 02 81 46 01",
     lambda: P.aux_send(1, 1, P.TAP_PRE, None)),
    ("61 02 04 62 02 01 41 01 61 02 05 62 02 01 42 01 44 02 01 45 02 06 46 01",
     lambda: P.aux_send(1, 1, P.TAP_OFF, 6)),
    ("61 02 02 62 02 01 41 01 61 02 05 62 02 02 42 01 44 02 01 45 02 f3 46 01", lambda: P.aux_master(2, -13)),
    ("d1 02 02 d2 02 19 d3 02 0e d4 02 3c d5 01 47 02 81 48 02 01",
     lambda: P.reverb_sound(2, 25, 14, 60) + P.reverb_return(None, True)),
    ("47 02 ec 48 02 01", lambda: P.reverb_return(-20, True)),
    ("61 02 02 62 02 01 41 01 61 02 01 62 02 01 42 01 43 01", lambda: P.route(1, P.B_MASTER, 1)),
    ("61 02 05 62 02 01 41 01 61 02 01 62 02 01 42 01 43 01", lambda: P.route(1, P.B_AUX, 1)),
    ("61 02 03 62 02 14 41 01 61 02 01 62 02 0a 42 01 43 01", lambda: P.route(10, P.B_PC, 20)),
    ("61 02 05 62 02 04 41 01 61 02 01 62 02 14 42 01 43 01", lambda: P.route(20, P.B_AUX, 4)),
    ("49 02 00", lambda: P.computer_to_stereo(False)),
    ("19 02 02", lambda: P.clock_source(2)),
    ("19 02 04 87 02 00", lambda: P.clock_source(4, optical_high=False)),
    ("17 04 80 bb 00 00", lambda: P.internal_rate(48000)),
    ("86 02 02", lambda: P.coax_format(2)),
    ("4a 02 01", lambda: P.true_bypass(True)),
    ("a2 01", lambda: P.save_into_unit()),
    ("31 01 18 01 1a 01 1b 01 71 01 c1 01", lambda: P.STATUS_QUERY),
    ("8a 02 01", lambda: P.HELLO),
]


class Elemente(unittest.TestCase):
    def test_typen(self):
        els = P.decode(h("7101 830201 7203 4101 1704 80bb0000 3405 08 5553 2d32 3078 3230"))
        self.assertEqual(els, [P.Element(0x71, 1), P.Element(0x83, 2, 1), P.Element(0x72, 3, 321),
                               P.Element(0x17, 4, 48000), P.Element(0x34, 5, "US-20x20")])
        self.assertEqual(P.encode(els).hex(), "7101830201720341011704" "80bb0000340508" + b"US-20x20".hex())

    def test_nullen_beenden(self):
        self.assertEqual(P.decode(h("7101 0000 0000")), [P.Element(0x71, 1)])

    def test_abgeschnitten(self):
        data = h("61020462020172030500 6102046202 02 7203")
        with self.assertRaises(P.Truncated):
            P.decode(data)
        self.assertEqual(len(P.decode(data, strict=False)), 5)

    def test_antwortkopf(self):
        with self.assertRaises(ValueError):
            P.decode_reply(h("7101"))


class Umrechnung(unittest.TestCase):
    def test_db(self):
        self.assertEqual(P.db_to_byte(None), 0x81)
        self.assertEqual(P.db_to_byte(-10), 0xF6)
        self.assertEqual(P.db_to_byte(6), 0x06)
        self.assertIsNone(P.byte_to_db(0x81))
        self.assertEqual(P.byte_to_db(0xA0), -96)

    def test_pan(self):
        self.assertEqual(P.pan_from_step(-20), -127)
        self.assertEqual(P.pan_from_step(0), 0)
        self.assertEqual(P.pan_from_step(20), 127)
        for s in range(-20, 21):
            self.assertEqual(P.pan_to_step(P.pan_from_step(s)), s)
            self.assertEqual(P.pan_from_step(-s), -P.pan_from_step(s))

    def test_meter(self):
        # Tabelle aus USB-SCHNITTSTELLE.md, Abschnitt 12
        for roh, db in [(32767, 0), (16092, -6.2), (8046, -12.2), (3204, -20.2), (321, -40.2), (32, -60.2)]:
            self.assertAlmostEqual(P.meter_to_db(roh), db, delta=0.05)
        self.assertEqual(P.meter_to_db(0), -math.inf)

    def test_tabellen(self):
        self.assertEqual(len(P.EQ_FREQ_HZ), 64)
        self.assertEqual(P.EQ_FREQ_HZ, sorted(P.EQ_FREQ_HZ))
        for idx, hz in [(5, 80), (14, 300), (27, 1200), (32, 1700), (47, 5000), (59, 14000), (63, 18000)]:
            self.assertEqual(P.EQ_FREQ_HZ[idx], hz)
            self.assertEqual(P.freq_index(hz), idx)
        self.assertEqual(len(P.COMP_RATIO_BYTES), 15)
        self.assertEqual(P.ratio_label(40), "4:1")
        self.assertEqual(P.ratio_label(255), "∞:1")


class DokuBeispiele(unittest.TestCase):
    def test_bau_funktionen(self):
        for hexs, bau in DOKU_BEISPIELE:
            with self.subTest(hexs):
                self.assertEqual(bau(), h(hexs))
                self.assertEqual(P.encode_commands(P.parse_commands(h(hexs))), h(hexs))

    def test_alle_hexzeilen_der_doku(self):
        """Jede Hex-Zeile in einem Codeblock der Doku muss sich zerlegen lassen."""
        text = DOKU.read_text(encoding="utf-8")
        zeilen = []
        for block in re.findall(r"```\n(.*?)```", text, re.S):
            for z in block.splitlines():
                m = re.match(r"((?:[0-9a-f]{2} +)*[0-9a-f]{2})(?=\s{3,}|$)", z)
                if m:
                    zeilen.append(m[1])
        self.assertGreaterEqual(len(zeilen), 25)
        abgedeckt = {h(x) for x, _ in DOKU_BEISPIELE}
        for z in zeilen:
            b = h(z)
            with self.subTest(z):
                if b.startswith(P.REPLY_HEADER):
                    self.assertTrue(P.parse_reply(b).meters)
                elif b[0] in (0x18,):          # Ausschnitt einer Statusantwort
                    self.assertEqual(P.decode(b)[0].val, 48000)
                else:
                    self.assertIn(b, abgedeckt, "Doku-Beispiel ohne Test in DOKU_BEISPIELE")


class Mitschnitte(unittest.TestCase):
    def test_gesendet_rundreise(self):
        n = 0
        for b, datei in mitschnitt_out():
            with self.subTest(datei=datei, hex=b.hex()):
                self.assertEqual(P.encode_commands(P.parse_commands(b)), b)
            n += 1
        self.assertGreater(n, 900)

    def test_gesendet_wertebereiche(self):
        pans = {P.pan_from_step(s) for s in range(-20, 21)}
        for b, datei in mitschnitt_out():
            for c in P.parse_commands(b):
                with self.subTest(datei=datei, cmd=c):
                    if isinstance(c, P.Fader):
                        self.assertTrue(c.db is None or P.FADER_MIN <= c.db <= P.FADER_MAX)
                    elif isinstance(c, P.Pan):
                        self.assertIn(c.val, pans)
                    elif isinstance(c, P.EqBand):
                        self.assertIn(c.band, P.EQ_BANDS)
                        self.assertTrue(0 <= c.freq < 64)
                        if c.gain is None:
                            self.assertEqual(c.band, 1)
                        else:
                            self.assertTrue(-12 <= c.gain <= 12)
                        self.assertEqual(c.q is None, c.band in (1, 4))
                        if c.band == 1:
                            self.assertLessEqual(c.freq, 31)
                        if c.band == 4:
                            self.assertGreaterEqual(c.freq, 32)
                    elif isinstance(c, P.Compressor):
                        self.assertTrue(P.COMP_THR_MIN <= c.threshold <= 0)
                        self.assertIn(c.ratio, P.COMP_RATIO_BYTES)
                        self.assertTrue(2 <= c.attack <= 200 and 1 <= c.release <= 100 and 0 <= c.gain <= 20)
                        self.assertIn(c.link, (1, 2, 3))
                    elif isinstance(c, P.AuxSend):
                        self.assertIn(c.tap, (1, 2, 3))
                        self.assertTrue(1 <= c.aux <= 4)
                    elif isinstance(c, P.Route):
                        self.assertTrue(1 <= c.out <= 20)
                        self.assertIn(c.src_block, (P.B_MASTER, P.B_PC, P.B_AUX))
                    elif isinstance(c, P.ReverbSound):
                        self.assertIn(c.type, P.REVERB_TYPES)

    def test_bau_funktionen_treffen_panel(self):
        """Jedes Kommando des Panels lässt sich über die öffentlichen Bau-Funktionen erzeugen."""
        for b, datei in mitschnitt_out():
            for c in P.parse_commands(b):
                with self.subTest(datei=datei, cmd=c):
                    if isinstance(c, P.Fader) and c.block == P.B_CH:
                        self.assertEqual(P.fader(c.n, c.db), c.encode())
                    elif isinstance(c, P.Pan):
                        self.assertEqual(P.pan(c.ch, P.pan_to_step(c.val)), c.encode())
                    elif isinstance(c, P.EqBand):
                        self.assertEqual(P.eq_band(c.ch, c.band, c.gain, c.freq, c.q, c.on), c.encode())
                    elif isinstance(c, P.Compressor) and c.link == P.LINK_NONE:
                        self.assertEqual(P.compressor(c.ch, c.threshold, c.ratio, c.attack, c.release,
                                                      c.gain, c.on), c.encode())
                    elif isinstance(c, P.Route):
                        self.assertEqual(P.route(c.out, c.src_block, c.src_n), c.encode())
                    elif isinstance(c, P.ReverbSound):
                        self.assertEqual(P.reverb_sound(c.type, c.predelay, c.time, c.diffusion), c.encode())

    def test_antworten(self):
        n = meter = status = 0
        for b in mitschnitt_in():
            r = P.parse_reply(b)
            n += 1
            meter += bool(r.meters)
            status += 0xC1 in r.status
            for (block, num), v in r.meters.items():
                self.assertIn(block, (P.B_MASTER, P.B_CH))
                self.assertTrue(0 <= v <= 0xFFFF)
        self.assertGreater(n, 2000)
        self.assertGreater(meter, 1000)
        self.assertGreater(status, 100)

    def test_status_firmware(self):
        gefunden = [P.parse_reply(b).status for b in mitschnitt_in() if 0x32 in P.parse_reply(b).status]
        self.assertTrue(gefunden)
        self.assertIn(200, {s[0x32] for s in gefunden})
        self.assertTrue(all(s.get(0x34) == "US-20x20" for s in gefunden if 0x34 in s))


class Pruefungen(unittest.TestCase):
    def test_ungueltige_werte(self):
        for f in [lambda: P.fader(1, 7), lambda: P.pan(1, 21), lambda: P.eq_band(1, 2, None, 10, 2, True),
                  lambda: P.eq_band(1, 1, 0, 5, 2, True), lambda: P.eq_band(1, 2, 13, 10, 2, True),
                  lambda: P.compressor(1, -33, 10, 2, 1, 0, True), lambda: P.compressor(1, 0, 12, 2, 1, 0, True),
                  lambda: P.route(21, P.B_PC, 1), lambda: P.route(1, P.B_CH, 1), lambda: P.clock_source(5),
                  lambda: P.internal_rate(32000), lambda: P.reverb_sound(6, 0, 0, 0),
                  lambda: P.compressor_linked(2, {}, True)]:
            with self.assertRaises(ValueError):
                f()

    def test_link(self):
        msg = P.compressor_linked(1, dict(threshold=-10, ratio=40, attack=10, release=10, gain=2), True)
        cmds = P.parse_commands(msg)
        self.assertEqual([(c.ch, c.link) for c in cmds], [(1, P.LINK_LEFT), (2, P.LINK_RIGHT)])


if __name__ == "__main__":
    unittest.main()
