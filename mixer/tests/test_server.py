"""Service with a fake device: two clients, login, lockout, scenes, HTTP. No hardware."""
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

import usb.core                                         # noqa: E402
from websockets.asyncio.client import connect           # noqa: E402

from us20x20 import protocol as P                       # noqa: E402
from us20x20 import server as S                         # noqa: E402
from us20x20.store import Store                         # noqa: E402
from us20x20.transport import DeviceGone, UsbTransport  # noqa: E402

PIN = "4711"


class StubUsb:
    """Stands in for the pyusb device: records messages or fails with a USB error."""

    def __init__(self):
        self.errno, self.failed, self.sent = None, 0, []

    def ctrl_transfer(self, reqtype, req, value, index, data, timeout=None):
        if self.errno:
            self.failed += 1
            raise usb.core.USBError("simulated", errno=self.errno)
        self.sent.append(bytes(data))

    def commands(self):
        return [P.encode_commands([c]) for m in self.sent for c in P.parse_commands(m)]


class Service(unittest.IsolatedAsyncioTestCase):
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

    async def test_two_clients_in_sync(self):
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
        # link: change on the partner comes along
        await b.send(json.dumps({"t": "set", "p": "ch.1.comp.link", "v": True}))
        await b.send(json.dumps({"t": "set", "p": "ch.2.comp.gain", "v": 4}))
        got = set()
        while ("ch.1.comp.gain", 4) not in got:
            got |= {tuple(c) for c in (await self.until(a, "changed"))["c"]}
        self.assertIn(("ch.2.comp.gain", 4), got)
        # reverb type loads presets
        await a.send(json.dumps({"t": "set", "p": "reverb.type", "v": "ROOM"}))
        c = await self.until_change(b, "reverb.type")
        self.assertEqual((c["reverb.type"], c["reverb.time"]), ("ROOM", 1.4))
        await a.close()
        await b.close()

    async def test_errors_and_coalescing(self):
        a, _ = await self.login()
        await a.send(json.dumps({"t": "set", "p": "ch.9.fader", "v": 9}))
        e = await self.until(a, "error")
        self.assertEqual((e["p"], e["v"]), ("ch.9.fader", 0))
        await a.send("not json")
        self.assertEqual((await self.until(a, "error"))["code"], "json")
        self.hub.device.sent.clear()
        for v in range(-40, 1):
            await a.send(json.dumps({"t": "set", "p": "ch.3.fader", "v": v}))
        await asyncio.sleep(0.3)
        faders = [c for m in self.hub.device.sent for c in P.parse_commands(m) if isinstance(c, P.Fader)]
        self.assertLess(len(faders), 41)                            # coalesced
        self.assertEqual(faders[-1].db, 0)                          # last value wins
        self.assertEqual(json.loads(self.store.state_file.read_text())["mixer"]["ch"]["3"]["fader"], 0)
        await a.close()

    async def test_pin_token_lockout(self):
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
        ws, m = await self.login(token="wrong")
        self.assertEqual(m["code"], "auth")
        await ws.close()
        for _ in range(S.MAX_FAILS):
            ws, m = await self.login(pin="1")
            await ws.close()
        ws, m = await self.login()
        self.assertEqual(m["code"], "locked")
        await ws.close()
        # a new PIN invalidates old tokens
        self.store.set_pin("2222")
        self.hub.fails.clear()
        ws, m = await self.login(token=token)
        self.assertEqual(m["code"], "auth")
        await ws.close()

    async def test_without_hello(self):
        ws = await connect(self.url)
        await ws.send(json.dumps({"t": "set", "p": "ch.1.fader", "v": -5}))
        m = json.loads(await ws.recv())
        self.assertEqual(m["code"], "hello")
        self.assertEqual(self.hub.state.get("ch.1.fader"), 0)
        await ws.close()

    async def test_meter_and_save(self):
        a, _ = await self.login()
        m = await self.until(a, "meter")
        self.assertEqual((len(m["ch"]), len(m["m"])), (20, 2))
        await a.send(json.dumps({"t": "save"}))
        self.assertEqual((await self.until(a, "error"))["code"], "save")
        await a.send(json.dumps({"t": "set", "p": "ch.1.mute", "v": True}))
        await a.send(json.dumps({"t": "save", "confirm": True}))
        while True:
            d = await self.until(a, "device")
            if not d["unsaved"] and P.save_into_unit() in self.hub.device.sent:
                break
        i = self.hub.device.sent.index(P.save_into_unit())
        self.assertIn(P.mute(1, True), b"".join(self.hub.device.sent[:i]))   # values first, then save
        await a.close()

    async def test_scenes_and_mode(self):
        a, _ = await self.login()
        b, _ = await self.login()
        await a.send(json.dumps({"t": "set", "p": "ch.5.fader", "v": -20}))
        await a.send(json.dumps({"t": "scene.save", "name": "Rehearsal"}))
        sc = await self.until(b, "scenes")
        self.assertEqual([s["name"] for s in sc["list"]], ["Rehearsal"])
        await a.send(json.dumps({"t": "set", "p": "ch.5.fader", "v": 3}))
        self.hub.device.sent.clear()
        await a.send(json.dumps({"t": "scene.load", "name": "Rehearsal"}))
        snap = await self.until(b, "snapshot")
        self.assertEqual(snap["snapshot"]["ch"]["5"]["fader"], -20)
        await asyncio.sleep(0.1)
        self.assertGreater(len(self.hub.device.sent), 50)        # complete state written
        await a.send(json.dumps({"t": "scene.load", "name": "../etc"}))
        self.assertEqual((await self.until(a, "error"))["code"], "scene")
        # switch to MIXER: mixer routing is written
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
        for bad in ["/../us20x20/server.py", "/%2e%2e/PLAN.md", "/doesnotexist.js"]:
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
        self.assertEqual(wa["config"]["start"], "keep")
        m = await self.until(a, "clients")
        self.assertEqual([c["id"] for c in m["list"]], [wa["you"]])
        b, wb = await self.login()
        m = await self.until(a, "clients", cond=lambda m: len(m["list"]) == 2)
        await b.close()
        await self.until(a, "clients", cond=lambda m: len(m["list"]) == 1)

        await a.send(json.dumps({"t": "config", "start": "write"}))
        self.assertEqual((await self.until(a, "config"))["start"], "write")
        self.assertEqual(self.store.load_config()["start"], "write")
        await a.send(json.dumps({"t": "config", "start": "whatever"}))
        self.assertEqual((await self.until(a, "error"))["code"], "config")

        await a.send(json.dumps({"t": "pin.change", "old": "0000", "new": "1234"}))
        self.assertEqual((await self.until(a, "error"))["code"], "pin")
        await a.send(json.dumps({"t": "pin.change", "old": PIN, "new": "12"}))
        self.assertEqual((await self.until(a, "error"))["code"], "pin")
        await a.send(json.dumps({"t": "pin.change", "old": PIN, "new": "1234"}))
        tok = (await self.until(a, "pin.changed"))["token"]
        await a.close()
        c, wc = await self.login(token=wa["token"])          # old token no longer valid
        self.assertEqual(wc["t"], "error")
        d, wd = await self.login(token=tok)
        self.assertEqual(wd["t"], "welcome")
        await d.close()

    async def test_external_clock_only_with_confirm(self):
        a, _ = await self.login()
        dev = self.hub.device
        await a.send(json.dumps({"t": "set", "p": "device.clock", "v": "WORD"}))
        err = await self.until(a, "error")
        self.assertEqual((err["code"], err["v"]), ("clock", "INTERNAL"))
        self.assertEqual(self.hub.state.data["device"]["clock"], "INTERNAL")
        n = len(dev.sent)
        await a.send(json.dumps({"t": "set", "p": "device.clock", "v": "WORD", "confirm": True}))
        await self.until_change(a, "device.clock")
        self.assertIn(P.clock_source(2), dev.sent[n:])
        await a.send(json.dumps({"t": "set", "p": "device.clock", "v": "INTERNAL"}))
        await self.until_change(a, "device.clock")
        await asyncio.sleep(0.15)
        cmds = [c for m in dev.sent[n:] for c in P.parse_commands(m)]
        self.assertIn(P.parse_commands(P.clock_source(1))[0], cmds)
        await a.close()


    # USB timeouts: the fake device sends through the real transport onto a stub of the USB device
    def usb_stub(self):
        hub, stub = self.hub, StubUsb()
        t = UsbTransport()
        t.dev = stub

        def send(data, allow=frozenset()):
            if not hub.device.connected:
                raise DeviceGone("not connected")
            t.send(data, allow)
        hub.device.send = send
        return stub

    async def wait_for(self, cond, timeout=3.0):
        end = asyncio.get_running_loop().time() + timeout
        while not cond():
            self.assertLess(asyncio.get_running_loop().time(), end, "timed out")
            await asyncio.sleep(0.02)

    async def test_changes_survive_usb_timeout(self):
        stub = self.usb_stub()
        a, _ = await self.login()
        stub.errno = 110
        await a.send(json.dumps({"t": "set", "p": "ch.9.fader", "v": -10}))
        await a.send(json.dumps({"t": "set", "p": "ch.4.pan", "v": 5}))
        await self.wait_for(lambda: stub.failed >= 1)
        await a.send(json.dumps({"t": "set", "p": "ch.9.fader", "v": -20}))     # newer value during the fault
        await self.until(a, "changed", cond=lambda m: ["ch.9.fader", -20] in m["c"])
        stub.errno = None
        await self.wait_for(lambda: P.pan(4, 5) in stub.commands() and P.fader(9, -20) in stub.commands())
        self.assertNotIn(P.fader(9, -10), stub.commands())         # an outdated value is not sent afterwards
        await a.send(json.dumps({"t": "set", "p": "ch.9.fader", "v": -3}))      # and it keeps working
        await self.wait_for(lambda: P.fader(9, -3) in stub.commands())
        await a.close()

    async def test_changes_during_reconnect(self):
        stub, dev = self.usb_stub(), self.hub.device
        a, _ = await self.login()
        for stalled, value in ((True, -11), (False, -12)):
            dev.stalled = stalled
            dev.unplug()
            await a.send(json.dumps({"t": "set", "p": "ch.9.fader", "v": value}))
            await self.until_change(a, "ch.9.fader")
            await asyncio.sleep(0.1)
            dev.plug()
            if stalled:                                            # short fault: sent after reconnecting
                await self.wait_for(lambda: P.fader(9, -11) in stub.commands())
        await asyncio.sleep(0.8)                                   # really unplugged: device stays unchanged
        self.assertNotIn(P.fader(9, -12), stub.commands())
        await a.close()

    async def test_save_during_usb_timeout(self):
        stub = self.usb_stub()
        a, _ = await self.login()
        await a.send(json.dumps({"t": "set", "p": "ch.9.fader", "v": -10}))
        await self.wait_for(lambda: P.fader(9, -10) in stub.commands())
        stub.errno = 110
        for change in (False, True):                               # save itself fails / a change is still pending
            if change:
                await a.send(json.dumps({"t": "set", "p": "ch.9.fader", "v": -15}))
            await a.send(json.dumps({"t": "save", "confirm": True}))
            self.assertEqual((await self.until(a, "error"))["code"], "device")
            self.assertTrue(self.hub.state.unsaved)
        stub.errno = None
        await self.wait_for(lambda: P.fader(9, -15) in stub.commands())
        self.assertNotIn(P.save_into_unit(), stub.commands())      # never saved later without being asked
        await a.send(json.dumps({"t": "save", "confirm": True}))
        await self.wait_for(lambda: P.save_into_unit() in stub.commands())
        await a.close()

    async def test_rejected_message_does_not_block(self):
        stub = self.usb_stub()
        a, _ = await self.login()
        stub.errno = 32                                            # EPIPE: the device rejects the message
        await a.send(json.dumps({"t": "set", "p": "ch.9.fader", "v": -10}))
        await self.wait_for(lambda: stub.failed >= 1)
        stub.errno = None
        await a.send(json.dumps({"t": "set", "p": "ch.4.pan", "v": 5}))
        await self.wait_for(lambda: P.pan(4, 5) in stub.commands())
        self.assertEqual(stub.failed, 1)
        self.assertNotIn(P.fader(9, -10), stub.commands())
        await a.close()


if __name__ == "__main__":
    unittest.main()
