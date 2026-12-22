"""Gerät für den Dienst: echt über USB oder als Schein-Gerät ohne Hardware.

Beide bieten dieselbe Schnittstelle:
  start(), stop(), send(data, allow), connected, status (dict), levels (poller.Levels), mode
Das echte Gerät liest Meter und Status in einem eigenen Thread (poller.Poller) und baut die
Verbindung selbst wieder auf, wenn das Gerät abgezogen oder neu eingeschaltet wurde.
"""
from __future__ import annotations

import math
import random
import threading
import time

from . import protocol as P
from .poller import Levels, Poller
from .transport import DeviceGone, UsbTransport, check


class RealDevice:
    def __init__(self, retry: float = 2.0, on_connect=None, on_disconnect=None):
        self.retry = retry
        self.on_connect = on_connect          # werden im Geräte-Thread aufgerufen
        self.on_disconnect = on_disconnect
        self.t: UsbTransport | None = None
        self.poller: Poller | None = None
        self.connected = False
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None
        self.levels = Levels()
        self.status: dict = {}
        self.gr_channels: list[int] = []

    def set_gr_channels(self, chans):
        """Kanäle, deren Kompressor-Reduktion abgefragt wird (die mit eingeschaltetem Kompressor)."""
        self.gr_channels = list(chans)
        if self.poller:
            self.poller.gr_channels = self.gr_channels

    @property
    def mode(self):
        return self.status.get(0xC1)

    def start(self):
        self._thread = threading.Thread(target=self._run, name="us20x20-device", daemon=True)
        self._thread.start()
        return self

    def stop(self):
        self._stop.set()
        if self.poller:
            self.poller.stop()
        if self._thread:
            self._thread.join(3)
        if self.t:
            self.t.close()

    def _run(self):
        while not self._stop.is_set():
            try:
                self.t = UsbTransport().open()
                self.poller = Poller(self.t, gr_channels=self.gr_channels)
                self.levels = self.poller.levels
                self.status = self.poller.status
                self.poller.drain()
                self.poller.poll_once(with_status=True)
                self.connected = True
                if self.on_connect:
                    self.on_connect()
                self.poller.run()                    # bis zum Fehler oder stop()
                if self.poller.error:
                    raise self.poller.error
            except DeviceGone:
                pass
            except Exception as e:                   # USB-Fehler aller Art: neu verbinden
                print(f"Gerät: {e!r}")
            if self.connected:
                self.connected = False
                if self.on_disconnect:
                    self.on_disconnect()
            if self.t:
                self.t.close()
                self.t = None
            self._stop.wait(self.retry)

    def send(self, data: bytes, allow=frozenset()):
        if not self.connected or self.t is None:
            raise DeviceGone("nicht verbunden")
        self.t.send(data, allow)


class FakeDevice:
    """Schein-Gerät: prüft und merkt sich alles Gesendete, erfindet Meterwerte."""

    def __init__(self, mode: int = 1, on_connect=None, on_disconnect=None):
        self.connected = False
        self.status = {0xC1: mode, 0x18: 48000, 0x1A: 1, 0x1B: 1, 0x32: 200, 0x33: 53, 0x34: "US-20x20 (Schein)"}
        self.levels = Levels()
        self.sent: list[bytes] = []
        self.gr_channels: list[int] = []
        self.on_connect = on_connect
        self.on_disconnect = on_disconnect
        self._stop = threading.Event()
        self._thread = None

    @property
    def mode(self):
        return self.status.get(0xC1)

    def set_gr_channels(self, chans):
        self.gr_channels = list(chans)

    def start(self):
        self.connected = True
        if self.on_connect:
            self.on_connect()
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()
        return self

    def stop(self):
        self._stop.set()

    def _run(self):
        t0 = time.monotonic()
        while not self._stop.wait(0.03):
            t = time.monotonic() - t0
            for i in range(20):
                db = -18 + 10 * math.sin(t * (0.7 + i * 0.13) + i) - (40 if i >= 10 else 0)
                self.levels.channels[i] = int(P.METER_FULL * 10 ** (db / 20) * random.uniform(0.8, 1))
            self.levels.master = [int(P.METER_FULL * 10 ** ((-12 + 6 * math.sin(t * 1.1 + k)) / 20))
                                  for k in (0, 1)]
            self.levels.gr = {c: int(P.METER_FULL * 10 ** (-max(0, 8 * math.sin(t * 0.9 + c)) / 20))
                              for c in self.gr_channels}
            self.levels.updated = time.monotonic()

    def send(self, data: bytes, allow=frozenset()):
        if not self.connected:
            raise DeviceGone("nicht verbunden")
        check(data, allow)
        self.sent.append(bytes(data))

    # Für Tests
    def set_mode(self, mode: int):
        self.status[0xC1] = mode

    def unplug(self):
        self.connected = False
        if self.on_disconnect:
            self.on_disconnect()

    def plug(self):
        self.connected = True
        if self.on_connect:
            self.on_connect()
