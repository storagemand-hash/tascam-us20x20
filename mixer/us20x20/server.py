"""us20x20d: service for the web UI.

  python3 -m us20x20.server [--fake] [--port 8020] [--host 0.0.0.0]
  python3 -m us20x20.server --set-pin

HTTP serves the files from web/, /ws is the WebSocket connection. Messages are JSON:

Client → service
  {"t":"hello","pin":"1234"} or {"t":"hello","token":"…"}      first, within 10 s
  {"t":"set","p":"ch.9.fader","v":-10}                          "single":true moves a fader without its group
  {"t":"save","confirm":true}                                         Save into the unit
  {"t":"write_all"}                                              complete app state to the device
  {"t":"scene.list"} | {"t":"scene.save","name":…} | {"t":"scene.load","name":…} | {"t":"scene.delete","name":…}
  {"t":"ping","id":…,"rtt":ms}                                    reply pong; rtt = last measured round trip
  {"t":"config","start":"write"|"keep"}             startup behavior
  {"t":"pin.change","old":"1234","new":"5678"}                   invalidates all stored logins
  set on device.clock (external) or device.optical_high additionally needs "confirm":true

Service → client
  {"t":"welcome","token":…,"snapshot":{…},"device":{…},"scenes":[…]}
  {"t":"changed","c":[["ch.9.fader",-10], …]}                  to all
  {"t":"device", …}                                              connection, mode, clock, unsaved
  {"t":"meter","ch":[20 raw values],"m":[L,R],"gr":{"9":raw}}   about 20 times per second, latest only;
                                                                 gr only for channels with the compressor on
  {"t":"scenes","list":[…]}
  {"t":"snapshot","snapshot":{…}}                                after loading a scene, to all
  {"t":"clients","list":[{"id","ip","agent","since","rtt"}]}           connected devices, to all
  {"t":"config","start":…,"addresses":[url…]}                   to all; QR code per address at /qr/<i>.svg
  {"t":"pin.changed","token":…}                                  new token for the client that made the change
  {"t":"error","code":…,"msg":…}

The PIN only protects against accidental access in the home network. Do not expose the service to the internet.
"""
from __future__ import annotations

import argparse
import asyncio
import collections
import getpass
import hashlib
import json
import logging
import mimetypes
import pathlib
import secrets
import shutil
import subprocess
import sys
import time

from websockets.asyncio.server import ServerConnection, serve
from websockets.datastructures import Headers
from websockets.exceptions import ConnectionClosed
from websockets.http11 import Response

from . import protocol as P
from .device import FakeDevice, RealDevice
from .state import ROUTE_KEY, MixerState, StateError, pack
from .store import START_KEEP, START_WRITE, Store, check_pin, read_json, write_json
from .transport import ALLOW_EXTERNAL_CLOCK, ALLOW_SAVE, DeviceGone, Refused, TransferFailed

WEB_DIR = pathlib.Path(__file__).resolve().parent.parent / "web"
METER_INTERVAL = 0.05
RETRY_SECONDS = 0.5             # after a failed transfer
HELLO_TIMEOUT = 10
MAX_FAILS, LOCK_SECONDS = 5, 60
TOKEN_DAYS = 180


# --- Helpers -----------------------------------------------------------------------------------
def flat(obj, prefix=""):
    """Split a nested JSON state into path → value."""
    out = {}
    for k, v in obj.items():
        p = f"{prefix}.{k}" if prefix else str(k)
        if isinstance(v, dict):
            out.update(flat(v, p))
        else:
            out[p] = v
    return out


def block_key(msg: bytes):
    """Key for coalescing: a later message for the same block replaces the earlier one."""
    key = []
    for c in P.parse_commands(msg):
        name = type(c).__name__
        if isinstance(c, (P.Fader, P.Mute)):
            key.append((name, c.block, c.n))
        elif isinstance(c, (P.Pan, P.Solo, P.Phase, P.Compressor)):
            key.append((name, c.ch))
        elif isinstance(c, P.EqBand):
            key.append((name, c.ch, c.band))
        elif isinstance(c, P.AuxSend):
            key.append((name, c.src_block, c.src_n, c.aux))
        elif isinstance(c, P.Route):
            key.append((name, c.out))
        elif isinstance(c, P.Global):
            key.append((name, c.tag))
        else:
            key.append((name,))
    return tuple(key)


def quiet_ws_logger(log):
    """Logger for websockets: aborted handshakes (browser closes early, network scanners)
    as a single line instead of a traceback; everything else unchanged."""
    lg = logging.getLogger("us20x20d.websockets")

    class ShortFilter(logging.Filter):
        def filter(self, rec):
            if rec.getMessage().startswith("opening handshake failed"):
                exc = rec.exc_info[1] if rec.exc_info else None
                log(f"handshake aborted: {exc}" if exc else "handshake aborted")
                return False
            return True

    if not any(isinstance(f, ShortFilter) for f in lg.filters):
        lg.addFilter(ShortFilter())
    return lg


def describe_agent(ua: str) -> str:
    """Short description of the browser for the list of connected devices."""
    if not ua:
        return "unknown"
    os_ = next((n for k, n in (("iPad", "iPad"), ("iPhone", "iPhone"), ("Android", "Android"), ("Windows", "Windows"),
                                ("Macintosh", "Mac"), ("Linux", "Linux")) if k in ua), "")
    br = next((n for k, n in (("Firefox/", "Firefox"), ("Edg/", "Edge"), ("Chrome/", "Chrome"), ("Safari/", "Safari"))
               if k in ua), "Browser")
    return f"{br} · {os_}" if os_ else br


class Tokens:
    """Login tokens, stored as hashes in tokens.json. A new PIN invalidates old tokens."""

    def __init__(self, store: Store):
        self.path = store.dir / "tokens.json"
        self.store = store

    def _pin_tag(self):
        h = self.store.load_config().get("pin_hash") or ""
        return hashlib.sha256(h.encode()).hexdigest()[:16]

    def issue(self) -> str:
        tok = secrets.token_urlsafe(32)
        data = read_json(self.path, {}) or {}
        now = time.time()
        data = {k: v for k, v in data.items() if v.get("exp", 0) > now}
        data[hashlib.sha256(tok.encode()).hexdigest()] = {"exp": now + TOKEN_DAYS * 86400, "pin": self._pin_tag()}
        write_json(self.path, data)
        return tok

    def valid(self, tok) -> bool:
        if not isinstance(tok, str) or len(tok) > 100:
            return False
        rec = (read_json(self.path, {}) or {}).get(hashlib.sha256(tok.encode()).hexdigest())
        return bool(rec) and rec.get("exp", 0) > time.time() and rec.get("pin") == self._pin_tag()


class Client:
    def __init__(self, ws: ServerConnection):
        self.ws = ws
        self.id = secrets.token_hex(4)
        self.since = int(time.time())
        ra = ws.remote_address
        self.ip = ra[0] if ra else "?"
        ua = ""
        try:
            ua = ws.request.headers.get("User-Agent", "")
        except AttributeError:
            pass
        self.agent = describe_agent(ua)
        self.rtt = None                            # round-trip time in ms, measured by the browser
        self.queue: asyncio.Queue = asyncio.Queue()
        self.meter = None
        self.wake = asyncio.Event()

    def push(self, obj):
        self.queue.put_nowait(json.dumps(obj, ensure_ascii=False, separators=(",", ":")))
        self.wake.set()

    def push_meter(self, text):
        self.meter = text            # only the latest counts
        self.wake.set()

    async def writer(self):
        while True:
            await self.wake.wait()
            self.wake.clear()
            while not self.queue.empty():
                await self.ws.send(self.queue.get_nowait())
            if self.meter is not None:
                m, self.meter = self.meter, None
                await self.ws.send(m)


# --- Service -----------------------------------------------------------------------------------
class Hub:
    def __init__(self, store: Store, device_factory, log=print):
        self.store = store
        self.cfg = store.load_config()
        self.state = store.load_state()
        self.tokens = Tokens(store)
        self.log = log
        self.clients: set[Client] = set()
        self.pending: "collections.OrderedDict[tuple, bytes]" = collections.OrderedDict()
        self.pending_event = asyncio.Event()
        self.flush_lock = asyncio.Lock()
        self.fails: dict[str, list] = {}
        self.loop = asyncio.get_running_loop()
        self.last_mode = None
        self.addresses: list[str] = []
        self.qr_cache: dict[int, bytes | None] = {}
        self.device = device_factory(on_connect=self._dev_connect_cb, on_disconnect=self._dev_disconnect_cb)
        self.tasks: list[asyncio.Task] = []

    # device events come from a thread
    def _dev_connect_cb(self):
        self.loop.call_soon_threadsafe(lambda: asyncio.ensure_future(self.on_device_connect()))

    def _dev_disconnect_cb(self):
        self.loop.call_soon_threadsafe(self.on_device_disconnect)

    def on_device_disconnect(self):
        self.log("device disconnected, waiting for reconnect")
        self.broadcast_device()

    async def on_device_connect(self):
        # The first status arrives shortly after opening; without the mode, "write" could be wrong.
        for _ in range(40):
            if self.device.mode is not None or not self.device.connected:
                break
            await asyncio.sleep(0.05)
        self.last_mode = self.device.mode
        self.log(f"device connected, mode {P.MODES.get(self.last_mode, self.last_mode)}")
        if self.cfg.get("start") == START_WRITE:
            await self.write_all()
        self.broadcast_device()

    def update_gr_channels(self):
        self.device.set_gr_channels([n for n in range(1, 21) if self.state.data["ch"][n]["comp"]["on"]])

    def start(self):
        self.update_gr_channels()
        self.device.start()
        self.tasks = [asyncio.create_task(self.sender()), asyncio.create_task(self.meter_task()),
                      asyncio.create_task(self.status_task())]

    async def stop(self):
        for t in self.tasks:
            t.cancel()
        await asyncio.to_thread(self.device.stop)
        self.store.flush()

    # Sending to the device -----------------------------------------------------------------
    def queue_msgs(self, msgs):
        for m in msgs:
            k = block_key(m)
            self.pending.pop(k, None)            # move to the end, latest value wins
            self.pending[k] = m
        if msgs:
            self.pending_event.set()

    async def flush_pending(self) -> bool:
        """Send everything pending. False if something is left over and has to be sent again.

        After a failed transfer (timeout) the unsent messages stay pending, also while the device
        reconnects. If the device was unplugged, they are dropped: they stay in the app state and
        are sent again on write.
        """
        async with self.flush_lock:              # otherwise an old value could be put back after a newer one was sent
            if not self.pending:
                return True
            if not self.device.connected:
                if self.device.stalled:
                    return False
                self.pending.clear()
                return True
            msgs = list(self.pending.values())
            self.pending.clear()
            for m in pack(msgs):
                n = size = 0                     # number of commands in this message
                while size < len(m):
                    size += len(msgs[n])
                    n += 1
                try:
                    await asyncio.to_thread(self.device.send, m)
                except DeviceGone as e:
                    if isinstance(e, TransferFailed):
                        self.log(f"sending failed, trying again: {e}")
                    newer = self.pending
                    self.pending = collections.OrderedDict((block_key(x), x) for x in msgs)
                    for k, x in newer.items():   # values changed in the meantime win
                        self.pending.pop(k, None)
                        self.pending[k] = x
                    return False
                except Refused as e:
                    self.log(f"refused: {e}")
                del msgs[:n]
            return True

    async def sender(self):
        while True:
            await self.pending_event.wait()
            self.pending_event.clear()
            try:
                done = await self.flush_pending()
            except Exception as e:               # this task must never end, or no change reaches the device any more
                self.log(f"sending failed: {e!r}")
                done = True
            if not done:
                self.pending_event.set()
            await asyncio.sleep(0.01 if done else RETRY_SECONDS)     # 0.01 bundles fast fader moves

    async def write_all(self):
        mode = self.device.mode or 1
        self.pending.clear()
        self.queue_msgs(self.state.full_dump(mode))
        await self.flush_pending()

    # Periodic tasks -----------------------------------------------------------------------
    async def meter_task(self):
        while True:
            await asyncio.sleep(METER_INTERVAL)
            if not self.clients or not self.device.connected:
                continue
            lv = self.device.levels
            gr = {str(c): v for c, v in list(lv.gr.items()) if self.state.data["ch"][c]["comp"]["on"]}
            text = json.dumps({"t": "meter", "ch": lv.channels, "m": lv.master, "gr": gr}, separators=(",", ":"))
            for c in list(self.clients):
                c.push_meter(text)

    async def status_task(self):
        last = None
        while True:
            await asyncio.sleep(0.5)
            if not self.device.connected:
                continue
            mode = self.device.mode
            if mode != self.last_mode and self.last_mode is not None and mode is not None:
                self.log(f"mode changed: {P.MODES.get(mode, mode)}")
                key = ROUTE_KEY.get(mode)
                msgs = [self.state.route_msg(key, o) for o in range(1, 21)] if key else []
                msgs += self.state.mute_msgs(mode, force=True)
                self.queue_msgs(msgs)
            self.last_mode = mode
            info = self.device_info()
            if info != last:
                last = info
                self.broadcast({"t": "device", **info})

    def device_info(self):
        s = self.device.status
        return {
            "connected": bool(self.device.connected), "mode": P.MODES.get(s.get(0xC1)), "rate": s.get(0x18),
            "clock": P.CLOCK_SOURCES.get(s.get(0x1A)), "locked": bool(s.get(0x1B, 0)),
            "fw": s.get(0x32), "build": s.get(0x33), "name": s.get(0x34),
            "built": " ".join(x for x in (s.get(0x35), s.get(0x36)) if x) or None, "unsaved": self.state.unsaved,
            "fake": isinstance(self.device, FakeDevice),
        }

    def broadcast(self, obj):
        for c in list(self.clients):
            c.push(obj)

    def public_config(self):
        return {"start": self.cfg.get("start"), "addresses": self.addresses}

    def broadcast_clients(self):
        lst = [{"id": c.id, "ip": c.ip, "agent": c.agent, "since": c.since, "rtt": c.rtt}
               for c in sorted(self.clients, key=lambda c: c.since)]
        self.broadcast({"t": "clients", "list": lst})

    def broadcast_device(self):
        self.broadcast({"t": "device", **self.device_info()})

    # Messages from clients -----------------------------------------------------------------
    def _scope(self, path: str):
        parts = path.split(".")
        if parts[0] == "link" or path.endswith(".comp.link"):
            return ["ch", "link"]
        if parts[0] == "ch" and len(parts) > 1 and parts[1].isdigit() and 1 <= int(parts[1]) <= 20:
            n = int(parts[1])
            other = n + 1 if n % 2 else n - 1
            chans = set(self.state.group_of(n)) | ({other} if 1 <= other <= 20 else set())
            return [f"ch.{m}" for m in sorted(chans)]
        return [parts[0]]

    def _snap(self, scopes):
        js = self.state.to_json()
        out = {}
        for sc in scopes:
            node = js
            for part in sc.split("."):
                node = node.get(part, {})
            out.update(flat(node, sc) if isinstance(node, dict) else {sc: node})
        return out

    async def handle(self, client: Client, msg: dict):
        t = msg.get("t")
        if t == "set":
            path, value = msg.get("p"), msg.get("v")
            if not isinstance(path, str):
                return client.push({"t": "error", "code": "set", "msg": "path missing"})
            external = (path == "device.clock" and value != "INTERNAL") or \
                (path == "device.optical_high" and self.state.data["device"]["clock"] == "OPTICAL")
            if external and msg.get("confirm") is not True:
                return client.push({"t": "error", "code": "clock", "p": path, "v": self._snap([path]).get(path),
                                    "msg": "external clock needs confirm:true"})
            scopes = self._scope(path)
            before, was_unsaved = self._snap(scopes), self.state.unsaved
            try:
                msgs = self.state.set(path, value, mode=self.device.mode or 1, alone=msg.get("single") is True)
            except StateError as e:
                cur = None
                try:
                    cur = self._snap([path]).get(path)
                except Exception:
                    pass
                return client.push({"t": "error", "code": "set", "p": path, "msg": str(e), "v": cur})
            if external:
                await self.flush_pending()
                for m in msgs:
                    try:
                        await asyncio.to_thread(self.device.send, m, {ALLOW_EXTERNAL_CLOCK})
                    except (DeviceGone, Refused) as e:       # not repeated on its own: only on request
                        client.push({"t": "error", "code": "device", "msg": f"clock not switched: {e}"})
                msgs = []
                self.log(f"Clock: {self.state.data['device']['clock']}")
            self.queue_msgs(msgs)
            if ".comp." in path:
                self.update_gr_channels()
            after = self._snap(scopes)
            changes = [[p, v] for p, v in after.items() if before.get(p, object()) != v]
            if changes:
                self.broadcast({"t": "changed", "c": changes})
            if path in after and after[path] != value:
                # e.g. the group hits the top: the sender should see the real value, even while dragging
                client.push({"t": "changed", "c": [[path, after[path]]], "force": True})
            self.store.save_state_later(self.state)
            if self.state.unsaved != was_unsaved:
                self.broadcast_device()
        elif t == "save":
            if msg.get("confirm") is not True:
                return client.push({"t": "error", "code": "save", "msg": "save needs confirm:true"})
            if not await self.flush_pending():               # otherwise an incomplete state would be saved
                return client.push({"t": "error", "code": "device", "msg": "device does not respond, not saved"})
            try:
                await asyncio.to_thread(self.device.send, P.save_into_unit(), {ALLOW_SAVE})
            except (TransferFailed, Refused):
                return client.push({"t": "error", "code": "device",
                                    "msg": "no confirmation from the device, please save again"})
            except DeviceGone:
                return client.push({"t": "error", "code": "device", "msg": "device not connected"})
            self.state.unsaved = False
            self.store.save_state(self.state)
            self.log("saved to device")
            self.broadcast_device()
        elif t == "write_all":
            await self.write_all()
            self.broadcast_device()
        elif t == "ping":
            client.push({"t": "pong", "id": msg.get("id")})
            rtt = msg.get("rtt")
            if isinstance(rtt, (int, float)) and 0 <= rtt < 60000:
                client.rtt = round(rtt, 1)
                self.broadcast_clients()
        elif t == "config":
            start = msg.get("start")
            if start not in (START_WRITE, START_KEEP):
                return client.push({"t": "error", "code": "config", "msg": "start: write or keep"})
            self.cfg = self.store.load_config()
            self.cfg["start"] = start
            self.store.save_config(self.cfg)
            self.broadcast({"t": "config", **self.public_config()})
        elif t == "pin.change":
            cfg = self.store.load_config()
            ok = await asyncio.to_thread(check_pin, str(msg.get("old", "")), cfg.get("pin_hash"))
            if not ok:
                self.fail(client.ip)
                return client.push({"t": "error", "code": "pin", "msg": "current PIN is wrong"})
            try:
                self.store.set_pin(str(msg.get("new", "")))
            except ValueError as e:
                return client.push({"t": "error", "code": "pin", "msg": str(e)})
            self.cfg = self.store.load_config()
            self.log("PIN changed, all stored logins are invalid")
            client.push({"t": "pin.changed", "token": self.tokens.issue()})
        elif t == "scene.list":
            client.push({"t": "scenes", "list": self.store.list_scenes()})
        elif t in ("scene.save", "scene.load", "scene.delete"):
            name = msg.get("name")
            try:
                if t == "scene.save":
                    self.store.save_scene(name, self.state)
                elif t == "scene.delete":
                    self.store.delete_scene(name)
                else:
                    st = self.store.load_scene(name)
                    st.unsaved = True
                    self.state = st
                    self.update_gr_channels()
                    self.store.save_state(st)
                    await self.write_all()
                    self.broadcast({"t": "snapshot", "snapshot": st.to_json()})
                    self.broadcast_device()
            except (ValueError, FileNotFoundError, OSError) as e:
                return client.push({"t": "error", "code": "scene", "msg": str(e) or "not found"})
            self.broadcast({"t": "scenes", "list": self.store.list_scenes()})
        else:
            client.push({"t": "error", "code": "unknown", "msg": f"unknown message {t!r}"})

    # Login ---------------------------------------------------------------------------------
    def locked(self, ip) -> float:
        n, until = self.fails.get(ip, [0, 0])
        return max(0.0, until - time.monotonic())

    def fail(self, ip):
        rec = self.fails.setdefault(ip, [0, 0])
        rec[0] += 1
        if rec[0] >= MAX_FAILS:
            rec[0], rec[1] = 0, time.monotonic() + LOCK_SECONDS

    async def authenticate(self, ws) -> str | None:
        """Returns a token (new for a PIN, empty for a valid token) or None."""
        ip = ws.remote_address[0] if ws.remote_address else "?"
        try:
            raw = await asyncio.wait_for(ws.recv(), HELLO_TIMEOUT)
            msg = json.loads(raw)
        except (asyncio.TimeoutError, ValueError, ConnectionClosed):
            return None
        if not isinstance(msg, dict) or msg.get("t") != "hello":
            await ws.send(json.dumps({"t": "error", "code": "hello", "msg": "send hello first"}))
            return None
        wait = self.locked(ip)
        if wait:
            await ws.send(json.dumps({"t": "error", "code": "locked", "msg": f"locked, {wait:.0f} s remaining",
                                      "seconds": round(wait)}))
            return None
        if "token" in msg and self.tokens.valid(msg["token"]):
            return ""
        pin_hash = self.store.load_config().get("pin_hash")
        if "pin" in msg and await asyncio.to_thread(check_pin, str(msg["pin"]), pin_hash):
            self.fails.pop(ip, None)
            return self.tokens.issue()
        if "pin" in msg:
            self.fail(ip)
        await ws.send(json.dumps({"t": "error", "code": "auth",
                                  "msg": "wrong PIN" if "pin" in msg else "login expired, enter PIN"}))
        return None

    async def connection(self, ws: ServerConnection):
        token = await self.authenticate(ws)
        if token is None:
            await ws.close(4001, "login failed")
            return
        client = Client(ws)
        client.push({"t": "welcome", "token": token or None, "snapshot": self.state.to_json(),
                     "device": self.device_info(), "scenes": self.store.list_scenes(),
                     "config": self.public_config(), "you": client.id})
        self.clients.add(client)
        self.broadcast_clients()
        writer = asyncio.create_task(client.writer())
        try:
            async for raw in ws:
                try:
                    msg = json.loads(raw)
                    if not isinstance(msg, dict):
                        raise ValueError
                except ValueError:
                    client.push({"t": "error", "code": "json", "msg": "not a valid JSON object"})
                    continue
                await self.handle(client, msg)
        except ConnectionClosed:
            pass
        finally:
            self.clients.discard(client)
            writer.cancel()
            self.broadcast_clients()


# --- HTTP ----------------------------------------------------------------------------------------
SKIP_IFACES = ("lo", "virbr", "docker", "br-", "veth", "tun", "tap", "vnet")


def lan_urls(host: str, port: int) -> list[str]:
    """Addresses at which a tablet and other devices in the home network reach the service."""
    if host not in ("0.0.0.0", "", "::"):
        return [f"http://{host}:{port}/"]
    try:
        out = subprocess.run(["ip", "-4", "-o", "addr", "show", "scope", "global"], capture_output=True,
                             text=True, timeout=2).stdout
    except (OSError, subprocess.SubprocessError):
        return []
    urls = []
    for line in out.splitlines():
        f = line.split()
        if len(f) >= 4 and not f[1].startswith(SKIP_IFACES):
            urls.append(f"http://{f[3].split('/')[0]}:{port}/")
    return urls


def qr_svg(text: str) -> bytes | None:
    """QR code as SVG via the qrencode program; None if it is missing."""
    exe = shutil.which("qrencode")
    if not exe:
        return None
    try:
        r = subprocess.run([exe, "-t", "SVG", "-m", "1", "-l", "M", "-o", "-", text], capture_output=True, timeout=3)
    except (OSError, subprocess.SubprocessError):
        return None
    return r.stdout if r.returncode == 0 and r.stdout else None


def static_response(path: str, web_dir: pathlib.Path) -> Response:
    rel = path.split("?", 1)[0].lstrip("/") or "index.html"
    target = (web_dir / rel).resolve()
    headers = Headers()
    headers["X-Content-Type-Options"] = "nosniff"
    headers["Cache-Control"] = "no-cache"
    headers["Content-Security-Policy"] = ("default-src 'self'; connect-src 'self' ws: wss:; "
                                          "img-src 'self' data:; style-src 'self' 'unsafe-inline'")
    inside = web_dir.resolve() in target.parents
    if not inside or not target.is_file():
        headers["Content-Type"] = "text/plain; charset=utf-8"
        return Response(404, "Not Found", headers, "not found\n".encode())
    ctype = mimetypes.guess_type(target.name)[0] or "application/octet-stream"
    if ctype.startswith("text/") or ctype in ("application/javascript", "application/json"):
        ctype += "; charset=utf-8"
    headers["Content-Type"] = ctype
    body = target.read_bytes()
    headers["Content-Length"] = str(len(body))
    return Response(200, "OK", headers, body)


async def run(args, store: Store, ready=None, stop_event: asyncio.Event | None = None, log=print):
    if args.fake:
        def factory(**kw):
            return FakeDevice(mode=args.fake_mode, **kw)
    else:
        factory = RealDevice
    hub = Hub(store, factory, log=log)
    web_dir = pathlib.Path(args.web or WEB_DIR)

    def process_request(conn, request):
        path = request.path.split("?")[0]
        if path == "/ws":
            return None
        if path.startswith("/qr/") and path.endswith(".svg"):
            return qr_response(path[4:-4])
        return static_response(request.path, web_dir)

    def qr_response(idx):
        # only for our own addresses, so nobody can send arbitrary text through qrencode
        i = int(idx) if idx.isdigit() else -1
        if 0 <= i < len(hub.addresses):
            if i not in hub.qr_cache:
                hub.qr_cache[i] = qr_svg(hub.addresses[i])
            body = hub.qr_cache[i]
            if body:
                h = Headers()
                h["Content-Type"] = "image/svg+xml"
                h["Content-Length"] = str(len(body))
                h["Cache-Control"] = "no-cache"
                h["X-Content-Type-Options"] = "nosniff"
                return Response(200, "OK", h, body)
        return static_response("/__missing__", web_dir)

    hub.start()
    async with serve(hub.connection, args.host, args.port, process_request=process_request,
                     max_size=64 * 1024, compression=None, logger=quiet_ws_logger(hub.log)) as server:
        port = server.sockets[0].getsockname()[1]
        hub.addresses = lan_urls(args.host, port)
        hub.log(f"us20x20d running on http://{args.host}:{port}/  ({'fake device' if args.fake else 'USB'})")
        if ready:
            ready(hub, port)
        try:
            await (stop_event.wait() if stop_event else asyncio.Future())
        finally:
            await hub.stop()


def main(argv=None):
    ap = argparse.ArgumentParser(prog="us20x20d", description="Service for the US-20x20 web UI")
    ap.add_argument("--fake", action="store_true", help="fake device instead of USB")
    ap.add_argument("--fake-mode", type=int, default=1, choices=[1, 2, 3], help="mode of the fake device")
    ap.add_argument("--host", help="address (default from config.json: 0.0.0.0)")
    ap.add_argument("--port", type=int, help="port (default from config.json: 8020)")
    ap.add_argument("--config", help="folder for state and settings (default ~/.config/us20x20)")
    ap.add_argument("--web", help="folder of the web UI")
    ap.add_argument("--set-pin", action="store_true", help="set the PIN and exit")
    args = ap.parse_args(argv)
    store = Store(pathlib.Path(args.config) if args.config else None)
    if args.set_pin:
        p1 = getpass.getpass("New PIN (4–12 digits): ")
        if p1 != getpass.getpass("Repeat PIN: "):
            sys.exit("The two entries do not match")
        try:
            store.set_pin(p1)
        except ValueError as e:
            sys.exit(str(e))
        print(f"PIN saved in {store.dir / 'config.json'}")
        return
    cfg = store.load_config()
    if not cfg.get("pin_hash"):
        sys.exit("No PIN set. First run: python3 -m us20x20.server --set-pin")
    args.host = args.host or cfg.get("host", "0.0.0.0")
    args.port = args.port if args.port is not None else cfg.get("port", 8020)
    try:
        asyncio.run(run(args, store))
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
