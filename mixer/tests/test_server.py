"""Dienst mit Schein-Gerät: zwei Clients, Anmeldung, Sperre, Szenen, HTTP. Ohne Hardware."""
import argparse
import asyncio
import json
import pathlib
import sys
import tempfile
import unittest
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from websockets.asyncio.client import connect           # noqa: E402

from us20x20 import protocol as P                       # noqa: E402
from us20x20 import server as S                         # noqa: E402
from us20x20.store import Store                         # noqa: E402

PIN = "4711"


class Dienst(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.store = Store(pathlib.Path(self.tmp.name), delay=0.05)
        self.store.set_pin(PIN)
        self.stop = asyncio.Event()
        started = asyncio.get_running_loop().create_future()
        args = argparse.Namespace(fake=True, fake_mode=1, host="127.0.0.1", port=0, web=str(ROOT / "web"))
        self.task = asyncio.create_task(S.run(args, self.store, ready=lambda hub, port: started.set_result((hub, port)),
                                              stop_event=self.stop, log=lambda *a: None))
        self.hub, self.port = await asyncio.wait_for(started, 5)
        self.url = f"ws://127.0.0.1:{self.port}/ws"

    async def asyncTearDown(self):
        self.stop.set()
        await asyncio.wait_for(self.task, 5)
        self.tmp.cleanup()

    async def login(self, **hello):
        ws = await connect(self.url)
        await ws.send(json.dumps({"t": "hello", **(hello or {"pin": PIN})}))
        msg = json.loads(await ws.recv())
        return ws, msg

    async def until(self, ws, typ, timeout=2.0, cond=lambda m: True):
        async def loop():
            while True:
                m = json.loads(await ws.recv())
                if m["t"] == typ and cond(m):
                    return m
        return await asyncio.wait_for(loop(), timeout)

    async def until_change(self, ws, path, timeout=2.0):
        m = await self.until(ws, "changed", timeout, lambda m: any(p == path for p, _ in m["c"]))
        return dict(map(tuple, m["c"]))

    async def test_zwei_clients_synchron(self):
        a, wa = await self.login()
        b, wb = await self.login()
        self.assertEqual(wa["t"], "welcome")
        self.assertTrue(wa["token"])
        self.assertEqual(wa["snapshot"]["ch"]["9"]["fader"], 0)
        self.assertEqual(wa["device"]["mode"], "AUDIO I/F")
        await a.send(json.dumps({"t": "set", "p": "ch.9.fader", "v": -10}))
        mb = await self.until(b, "changed")
        self.assertEqual(mb["c"], [["ch.9.fader", -10]])
        ma = await self.until(a, "changed")
        self.assertEqual(ma["c"], [["ch.9.fader", -10]])
        await asyncio.sleep(0.1)
        self.assertIn(P.fader(9, -10), self.hub.device.sent)
        await self.until(b, "device", cond=lambda m: m["unsaved"])
        # Link: Änderung am Partner kommt mit
        await b.send(json.dumps({"t": "set", "p": "ch.1.comp.link", "v": True}))
        await b.send(json.dumps({"t": "set", "p": "ch.2.comp.gain", "v": 4}))
        got = set()
        while ("ch.1.comp.gain", 4) not in got:
            got |= {tuple(c) for c in (await self.until(a, "changed"))["c"]}
        self.assertIn(("ch.2.comp.gain", 4), got)
        # Reverb-Typ lädt Vorgaben
        await a.send(json.dumps({"t": "set", "p": "reverb.type", "v": "ROOM"}))
        c = await self.until_change(b, "reverb.type")
        self.assertEqual((c["reverb.type"], c["reverb.time"]), ("ROOM", 1.4))
        await a.close()
        await b.close()

    async def test_fehler_und_zusammenfassen(self):
        a, _ = await self.login()
        await a.send(json.dumps({"t": "set", "p": "ch.9.fader", "v": 9}))
        e = await self.until(a, "error")
        self.assertEqual((e["p"], e["v"]), ("ch.9.fader", 0))
        await a.send("kein json")
        self.assertEqual((await self.until(a, "error"))["code"], "json")
        self.hub.device.sent.clear()
        for v in range(-40, 1):
            await a.send(json.dumps({"t": "set", "p": "ch.3.fader", "v": v}))
        await asyncio.sleep(0.3)
        faders = [c for m in self.hub.device.sent for c in P.parse_commands(m) if isinstance(c, P.Fader)]
        self.assertLess(len(faders), 41)                            # zusammengefasst
        self.assertEqual(faders[-1].db, 0)                          # letzter Wert gewinnt
        self.assertEqual(json.loads(self.store.state_file.read_text())["mixer"]["ch"]["3"]["fader"], 0)
        await a.close()

    async def test_pin_token_sperre(self):
        ws, m = await self.login(pin="0000")
        self.assertEqual(m["code"], "auth")
        await ws.close()
        ws, m = await self.login()
        token = m["token"]
        await ws.close()
        ws, m = await self.login(token=token)
        self.assertEqual(m["t"], "welcome")
        self.assertIsNone(m["token"])
        await ws.close()
        ws, m = await self.login(token="falsch")
        self.assertEqual(m["code"], "auth")
        await ws.close()
        for _ in range(S.MAX_FAILS):
            ws, m = await self.login(pin="1")
            await ws.close()
        ws, m = await self.login()
        self.assertEqual(m["code"], "locked")
        await ws.close()
        # neue PIN macht alte Tokens ungültig
        self.store.set_pin("2222")
        self.hub.fails.clear()
        ws, m = await self.login(token=token)
        self.assertEqual(m["code"], "auth")
        await ws.close()

    async def test_ohne_hello(self):
        ws = await connect(self.url)
        await ws.send(json.dumps({"t": "set", "p": "ch.1.fader", "v": -5}))
        m = json.loads(await ws.recv())
        self.assertEqual(m["code"], "hello")
        self.assertEqual(self.hub.state.get("ch.1.fader"), 0)
        await ws.close()

    async def test_meter_und_speichern(self):
        a, _ = await self.login()
        m = await self.until(a, "meter")
        self.assertEqual((len(m["ch"]), len(m["m"])), (20, 2))
        await a.send(json.dumps({"t": "save"}))
        self.assertEqual((await self.until(a, "error"))["code"], "save")
        await a.send(json.dumps({"t": "set", "p": "ch.1.mute", "v": True}))
        await a.send(json.dumps({"t": "save", "ja": True}))
        while True:
            d = await self.until(a, "device")
            if not d["unsaved"] and P.save_into_unit() in self.hub.device.sent:
                break
        i = self.hub.device.sent.index(P.save_into_unit())
        self.assertIn(P.mute(1, True), b"".join(self.hub.device.sent[:i]))   # erst Werte, dann speichern
        await a.close()

    async def test_szenen_und_betriebsart(self):
        a, _ = await self.login()
        b, _ = await self.login()
        await a.send(json.dumps({"t": "set", "p": "ch.5.fader", "v": -20}))
        await a.send(json.dumps({"t": "scene.save", "name": "Probe"}))
        sc = await self.until(b, "scenes")
        self.assertEqual([s["name"] for s in sc["list"]], ["Probe"])
        await a.send(json.dumps({"t": "set", "p": "ch.5.fader", "v": 3}))
        self.hub.device.sent.clear()
        await a.send(json.dumps({"t": "scene.load", "name": "Probe"}))
        snap = await self.until(b, "snapshot")
        self.assertEqual(snap["snapshot"]["ch"]["5"]["fader"], -20)
        await asyncio.sleep(0.1)
        self.assertGreater(len(self.hub.device.sent), 50)        # kompletter Stand geschrieben
        await a.send(json.dumps({"t": "scene.load", "name": "../etc"}))
        self.assertEqual((await self.until(a, "error"))["code"], "scene")
        # Wechsel nach MIXER: Mixer-Routing wird geschrieben
        self.hub.device.sent.clear()
        self.hub.device.set_mode(3)
        d = await self.until(b, "device", timeout=3, cond=lambda m: m["mode"] == "MIXER")
        self.assertTrue(d["connected"])
        await asyncio.sleep(0.2)
        routes = [c for m in self.hub.device.sent for c in P.parse_commands(m) if isinstance(c, P.Route)]
        self.assertEqual(len(routes), 20)
        self.assertEqual((routes[0].out, routes[0].src_block), (1, P.B_MASTER))
        await a.close()
        await b.close()

    async def test_http(self):
        def get(path):
            try:
                with urllib.request.urlopen(f"http://127.0.0.1:{self.port}{path}", timeout=2) as r:
                    return r.status, r.headers.get("Content-Type"), r.read()
            except urllib.error.HTTPError as e:
                e.close()
                return e.code, None, b""
        st, ct, body = await asyncio.to_thread(get, "/")
        self.assertEqual((st, ct), (200, "text/html; charset=utf-8"))
        self.assertIn(b"US-20x20", body)
        for bad in ["/../us20x20/server.py", "/%2e%2e/PLAN.md", "/gibtsnicht.js"]:
            self.assertEqual((await asyncio.to_thread(get, bad))[0], 404, bad)
        self.assertEqual(self.hub.addresses, [f"http://127.0.0.1:{self.port}/"])
        if S.shutil.which("qrencode"):
            st, ct, body = await asyncio.to_thread(get, "/qr/0.svg")
            self.assertEqual((st, ct), (200, "image/svg+xml"))
            self.assertIn(b"<svg", body)
        for bad in ["/qr/1.svg", "/qr/x.svg", "/qr/-1.svg"]:
            self.assertEqual((await asyncio.to_thread(get, bad))[0], 404, bad)

    async def test_clients_config_pin(self):
        a, wa = await self.login()
        self.assertEqual(wa["config"]["start"], "unveraendert")
        m = await self.until(a, "clients")
        self.assertEqual([c["id"] for c in m["list"]], [wa["you"]])
        b, wb = await self.login()
        m = await self.until(a, "clients", cond=lambda m: len(m["list"]) == 2)
        await b.close()
        await self.until(a, "clients", cond=lambda m: len(m["list"]) == 1)

        await a.send(json.dumps({"t": "config", "start": "schreiben"}))
        self.assertEqual((await self.until(a, "config"))["start"], "schreiben")
        self.assertEqual(self.store.load_config()["start"], "schreiben")
        await a.send(json.dumps({"t": "config", "start": "egal"}))
        self.assertEqual((await self.until(a, "error"))["code"], "config")

        await a.send(json.dumps({"t": "pin.change", "old": "0000", "new": "1234"}))
        self.assertEqual((await self.until(a, "error"))["code"], "pin")
        await a.send(json.dumps({"t": "pin.change", "old": PIN, "new": "12"}))
        self.assertEqual((await self.until(a, "error"))["code"], "pin")
        await a.send(json.dumps({"t": "pin.change", "old": PIN, "new": "1234"}))
        tok = (await self.until(a, "pin.changed"))["token"]
        await a.close()
        c, wc = await self.login(token=wa["token"])          # altes Token gilt nicht mehr
        self.assertEqual(wc["t"], "error")
        d, wd = await self.login(token=tok)
        self.assertEqual(wd["t"], "welcome")
        await d.close()

    async def test_externe_clock_nur_mit_ja(self):
        a, _ = await self.login()
        dev = self.hub.device
        await a.send(json.dumps({"t": "set", "p": "device.clock", "v": "WORD"}))
        err = await self.until(a, "error")
        self.assertEqual((err["code"], err["v"]), ("clock", "INTERNAL"))
        self.assertEqual(self.hub.state.data["device"]["clock"], "INTERNAL")
        n = len(dev.sent)
        await a.send(json.dumps({"t": "set", "p": "device.clock", "v": "WORD", "ja": True}))
        await self.until_change(a, "device.clock")
        self.assertIn(P.clock_source(2), dev.sent[n:])
        await a.send(json.dumps({"t": "set", "p": "device.clock", "v": "INTERNAL"}))
        await self.until_change(a, "device.clock")
        await asyncio.sleep(0.15)
        cmds = [c for m in dev.sent[n:] for c in P.parse_commands(m)]
        self.assertIn(P.parse_commands(P.clock_source(1))[0], cmds)
        await a.close()


if __name__ == "__main__":
    unittest.main()
