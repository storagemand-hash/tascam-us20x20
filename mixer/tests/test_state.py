"""Zustandsmodell und Dateiablage, ohne Gerät."""
import json
import math
import pathlib
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from us20x20 import protocol as P                                    # noqa: E402
from us20x20.state import MODE_AUDIO, MODE_MIXER, MixerState, StateError, pack  # noqa: E402
from us20x20.store import Store, check_pin, hash_pin                 # noqa: E402
from us20x20.transport import check                                  # noqa: E402


def h(s):
    return bytes.fromhex(s.replace(" ", ""))


class Startwerte(unittest.TestCase):
    def test_kanal_wie_panel(self):
        st = MixerState()
        # Kompressor-Startwerte des Panels für Kanal 9 (Mitschnitt 02b)
        self.assertEqual(st.comp_msg(9), h("61020462020991020092020a930202940201950200960201970200"))
        self.assertEqual(st.eq_msg(1, 2), h("610204620201 510202 52020c 53020e 540202 550200"))
        self.assertEqual(st.eq_msg(1, 1), h("610204620201 510201 52020c 530205 5402ff 550200"))
        self.assertEqual(st.eq_msg(1, 4), h("610204620201 510204 52020c 53022f 5402ff 550200"))

    def test_routing(self):
        st = MixerState()
        self.assertEqual(st.data["route"]["audio"][10], "pc:10")
        mix = st.data["route"]["mixer"]
        self.assertEqual([mix[o] for o in (1, 2, 3, 6, 7, 10, 11, 12, 13, 20)],
                         ["master:L", "master:R", "aux:1", "aux:4", "aux:1", "aux:4", "master:L", "master:R",
                          "aux:1", "aux:4"])

    def test_dump_dokumentiert_und_gepackt(self):
        st = MixerState()
        for mode in (MODE_AUDIO, MODE_MIXER, 2):
            msgs = st.full_dump(mode)
            packed = pack(msgs)
            self.assertEqual(b"".join(packed), b"".join(msgs))
            for m in packed:
                self.assertLessEqual(len(m), 64)
                check(m)                                   # nur dokumentierte Kommandos
            cmds = [c for m in packed for c in P.parse_commands(m)]
            self.assertEqual(sum(isinstance(c, P.Route) for c in cmds), 20 if mode != 2 else 0)
            self.assertEqual(sum(isinstance(c, P.Solo) for c in cmds), 20 if mode == MODE_MIXER else 0)
            self.assertFalse(any(isinstance(c, P.Save) for c in cmds))


class Setzen(unittest.TestCase):
    def setUp(self):
        self.st = MixerState()

    def test_kanal(self):
        self.assertEqual(self.st.set("ch.20.fader", -10), [h("61020462021481 02f6")])
        self.assertEqual(self.st.set("ch.1.pan", -20), [h("610204620201820281")])
        self.assertEqual(self.st.set("ch.9.fader", None), [h("610204620209810281")])
        self.assertTrue(self.st.unsaved)
        self.assertEqual(self.st.set("ch.3.name", "Vocal"), [])
        self.assertEqual(self.st.get("ch.3.name"), "Vocal")

    def test_eq(self):
        self.assertEqual(self.st.set("ch.1.eq.2.freq", 18000), [h("610204620201 510202 52020c 53023f 540202 550200")])
        msgs = self.st.set("ch.1.eq.on", True)
        self.assertEqual(len(msgs), 4)
        self.assertTrue(all(m.endswith(h("550201")) for m in msgs))
        self.assertEqual(self.st.set("ch.1.eq.1.gain", None), [h("610204620201 510201 5202ff 530205 5402ff 550201")])
        for path, v in [("ch.1.eq.2.gain", None), ("ch.1.eq.2.gain", 13), ("ch.1.eq.1.freq", 1700),
                        ("ch.1.eq.4.freq", 1600), ("ch.1.eq.2.freq", 1001), ("ch.1.eq.2.q", 3)]:
            with self.subTest(path=path, v=v), self.assertRaises(StateError):
                self.st.set(path, v)

    def test_kompressor_und_link(self):
        self.st.set("ch.9.comp.threshold", -32)
        self.st.set("ch.9.comp.ratio", "inf")
        self.assertEqual(self.st.set("ch.9.comp.on", True),
                         [h("6102046202099102e09202ff930202940201950200960201970201")])
        self.st.set("ch.1.comp.ratio", 4)
        msgs = self.st.set("ch.1.comp.link", True)
        cmds = P.parse_commands(msgs[0])
        self.assertEqual([(c.ch, c.link, c.ratio) for c in cmds], [(1, 2, 40), (2, 3, 40)])
        msgs = self.st.set("ch.2.comp.gain", 5)                   # rechter Partner ändert beide
        self.assertEqual([c.gain for c in P.parse_commands(msgs[0])], [5, 5])
        self.assertEqual(self.st.get("ch.1.comp.gain"), 5)
        with self.assertRaises(StateError):
            self.st.set("ch.2.comp.link", True)
        with self.assertRaises(StateError):
            self.st.set("ch.1.comp.release", 15)

    def test_gruppen(self):
        st = self.st
        st.set("ch.3.comp.ratio", 4)
        st.set("ch.3.mute", True)
        st.set("ch.3.fader", -10)
        st.set("ch.4.fader", -20)
        st.set("ch.5.fader", 0)
        st.set("link.3", True)                                     # 3+4: Paar, auch im Gerät gekoppelt
        self.assertTrue(st.get("ch.3.comp.link"))
        self.assertEqual((st.get("ch.4.comp.ratio"), st.get("ch.4.mute")), (4, True))
        msgs = st.set("link.4", True)                              # 5 kommt dazu: Gruppe 3–5
        self.assertEqual(st.group_of(5), [3, 4, 5])
        self.assertEqual(st.get("ch.5.comp.ratio"), 4)
        self.assertFalse(st.get("ch.5.comp.link"))
        st.set("ch.5.solo", True)
        self.assertEqual([st.get(f"ch.{n}.solo") for n in (3, 4, 5, 6)], [True, True, True, False])
        st.set("ch.4.phase", True)                                 # Phase bleibt einzeln
        self.assertEqual([st.get(f"ch.{n}.phase") for n in (3, 4, 5)], [False, True, False])
        msgs = st.set("ch.5.comp.gain", 6)
        self.assertEqual(sorted(c.ch for m in msgs for c in P.parse_commands(m)), [3, 4, 5])
        # Fader fahren gemeinsam in dB
        st.set("ch.3.fader", -5)
        self.assertEqual([st.get(f"ch.{n}.fader") for n in (3, 4, 5)], [-5, -15, 5])
        st.set("ch.3.fader", 6)                                    # 5 stößt an +6: alle bleiben stehen
        self.assertEqual([st.get(f"ch.{n}.fader") for n in (3, 4, 5)], [-4, -14, 6])
        st.set("ch.5.fader", -80)                                  # 4 rutscht unter −96 …
        self.assertEqual([st.get(f"ch.{n}.fader") for n in (3, 4, 5)], [-90, None, -80])
        st.set("ch.5.fader", 0)                                    # … und kommt mit Abstand zurück
        self.assertEqual([st.get(f"ch.{n}.fader") for n in (3, 4, 5)], [-10, -20, 0])
        st.set("ch.4.fader", -30, alone=True)                      # Abgleich: nur einer
        self.assertEqual([st.get(f"ch.{n}.fader") for n in (3, 4, 5)], [-10, -30, 0])
        st.set("ch.5.fader", None)                                 # −∞: Abstände bleiben gemerkt
        st.set("ch.5.fader", 0)
        self.assertEqual([st.get(f"ch.{n}.fader") for n in (3, 4, 5)], [-10, -30, 0])
        # lösen
        msgs = st.set("link.3", False)
        self.assertFalse(st.get("ch.3.comp.link"))
        self.assertEqual(sorted(c.ch for m in msgs for c in P.parse_commands(m) if isinstance(c, P.Compressor)), [3, 4, 5])
        self.assertEqual(st.group_of(4), [4, 5])
        with self.assertRaises(StateError):
            st.set("link.10", True)
        # Speichern und Laden behält Gruppen
        st2 = MixerState.from_json(json.loads(json.dumps(st.to_json())))
        self.assertEqual(st2.groups()[2:5], [[3], [4, 5], [6]])
        self.assertEqual([st2.get(f"ch.{n}.fader") for n in (3, 4, 5)], [-10, -30, 0])

    def test_solo_audio_if(self):
        msgs = self.st.set("ch.3.solo", True, mode=MODE_AUDIO)
        cmds = [c for m in msgs for c in P.parse_commands(m)]
        self.assertEqual({c.n: c.on for c in cmds if isinstance(c, P.Mute)},
                         {n: n != 3 for n in range(1, 21)})
        self.st.set("ch.5.mute", True, mode=MODE_AUDIO)
        msgs = self.st.set("ch.3.solo", False, mode=MODE_AUDIO)
        muted = {c.n: c.on for m in msgs for c in P.parse_commands(m) if isinstance(c, P.Mute)}
        self.assertTrue(muted.get(5, True))                          # eigenes Mute bleibt
        self.assertEqual(muted[1], False)
        self.assertFalse(any(isinstance(c, P.Solo) for m in msgs for c in P.parse_commands(m)))

    def test_solo_mixer(self):
        msgs = self.st.set("ch.3.solo", True, mode=MODE_MIXER)
        cmds = [c for m in msgs for c in P.parse_commands(m)]
        self.assertIn(P.Solo(3, True), cmds)
        self.assertFalse(any(isinstance(c, P.Mute) and c.on for c in cmds))

    def test_master_aux_reverb(self):
        self.assertEqual(self.st.set("master.fader", 6), [P.master_fader(6)])
        self.assertEqual(self.st.set("aux.2.master", -13), [P.aux_master(2, -13)])
        self.assertEqual(self.st.set("ch.1.aux.1.tap", "pre"), [P.aux_send(1, 1, P.TAP_PRE, None)])
        self.assertEqual(self.st.set("reverb.type", "ROOM"), [h("d10202 d20219 d3020e d4023c d501")])
        self.assertEqual(self.st.get("reverb.time"), 1.4)
        self.assertEqual(self.st.set("reverb.return", -20), [h("4702ec 480201")])

    def test_routing_je_betriebsart(self):
        self.assertEqual(self.st.set("route.audio.10", "pc:20", mode=MODE_AUDIO), [P.route(10, P.B_PC, 20)])
        self.assertEqual(self.st.set("route.mixer.1", "aux:1", mode=MODE_AUDIO), [])   # gilt erst in MIXER
        self.assertEqual(self.st.get("route.mixer.1"), "aux:1")
        for bad in ["pc:21", "master:X", "aux:5", "kanal:1", 3]:
            with self.subTest(bad), self.assertRaises(StateError):
                self.st.set("route.audio.1", bad)

    def test_geraet(self):
        self.assertEqual(self.st.set("device.rate", 96000, mode=MODE_AUDIO), [])
        self.assertEqual(self.st.set("device.rate", 96000, mode=MODE_MIXER), [P.internal_rate(96000)])
        self.assertEqual(self.st.set("device.clock", "OPTICAL"), [P.clock_source(4, False)])
        self.st.set("device.clock", "INTERNAL")
        for path, v in [("device.clock", "USB"), ("device.coax", "x"), ("foo.bar", 1), ("ch.21.fader", 0),
                        ("ch.1.fader", 7), ("ch.1.fader", True), ("ch.1.mute", 1), ("ch.1.unbekannt", 1)]:
            with self.subTest(path=path), self.assertRaises(StateError):
                self.st.set(path, v)


class Dateien(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.store = Store(pathlib.Path(self.tmp.name), delay=0.05)

    def tearDown(self):
        self.tmp.cleanup()

    def test_rundreise(self):
        st = MixerState()
        st.set("ch.9.comp.ratio", "inf")
        st.set("ch.9.eq.1.gain", None)
        st.set("ch.4.name", "Snare")
        st.set("route.mixer.3", "master:R")
        self.store.save_state(st)
        obj = json.loads(self.store.state_file.read_text())
        self.assertEqual(obj["mixer"]["ch"]["9"]["comp"]["ratio"], "inf")
        st2 = self.store.load_state()
        self.assertEqual(st2.to_json(), st.to_json())
        self.assertEqual(st2.get("ch.9.comp.ratio"), math.inf)
        self.assertTrue(st2.unsaved)
        self.assertEqual(st2.full_dump(MODE_AUDIO), st.full_dump(MODE_AUDIO))

    def test_fehlende_und_kaputte_werte(self):
        self.store.state_file.parent.mkdir(parents=True, exist_ok=True)
        self.store.state_file.write_text(json.dumps({"mixer": {"ch": {"1": {"fader": -5}}}}))
        st = self.store.load_state()
        self.assertEqual(st.get("ch.1.fader"), -5)
        self.assertEqual(st.get("ch.2.fader"), 0)
        self.store.state_file.write_text(json.dumps({"mixer": {"ch": {"1": {"fader": 99}}}}))
        st = self.store.load_state()
        self.assertEqual(st.get("ch.1.fader"), 0)
        self.assertTrue(list(self.store.dir.glob("state.broken-*.json")))

    def test_verzoegert(self):
        st = MixerState()
        for v in range(-10, 0):
            st.set("ch.1.fader", v)
            self.store.save_state_later(st)
        self.assertFalse(self.store.state_file.exists())
        self.store.flush()
        self.assertEqual(self.store.load_state().get("ch.1.fader"), -1)

    def test_szenen(self):
        st = MixerState()
        st.set("ch.1.fader", -7)
        self.store.save_scene("Probe Sonntag", st)
        self.assertEqual([s["name"] for s in self.store.list_scenes()], ["Probe Sonntag"])
        self.assertEqual(self.store.load_scene("Probe Sonntag").get("ch.1.fader"), -7)
        for bad in ["../x", "a/b", "", ".versteckt", "x" * 41]:
            with self.subTest(bad), self.assertRaises(ValueError):
                self.store.save_scene(bad, st)
        self.store.delete_scene("Probe Sonntag")
        self.assertEqual(self.store.list_scenes(), [])

    def test_pin(self):
        hsh = hash_pin("1234")
        self.assertTrue(check_pin("1234", hsh))
        self.assertFalse(check_pin("1235", hsh))
        self.assertFalse(check_pin("1234", None))
        with self.assertRaises(ValueError):
            hash_pin("12a4")
        self.store.set_pin("98765")
        cfg = self.store.load_config()
        self.assertTrue(check_pin("98765", cfg["pin_hash"]))
        self.assertEqual(cfg["port"], 8020)


if __name__ == "__main__":
    unittest.main()
