"""Meter, Kompressor-Reduktion und Status zyklisch lesen.

Das Gerät liefert Meterwerte reihum: eine Antwort enthält nur einige Kanäle (Block 04, 1–20)
und den Master (Block 02, 1–2). Der Poller fragt 71 01 und liest die Warteschlange leer.
Ein abgeschnittenes Element am Ende einer Antwort kommt im nächsten Lesevorgang vollständig.
"""
from __future__ import annotations

import threading
import time
from dataclasses import dataclass, field

from . import protocol as P
from .transport import DeviceGone, UsbTransport


@dataclass
class Levels:
    channels: list = field(default_factory=lambda: [0] * 20)   # Rohwerte 0 … 32767
    master: list = field(default_factory=lambda: [0, 0])
    gr: dict = field(default_factory=dict)                     # Kanal -> Rohwert (32765 = 0 dB)
    seen: set = field(default_factory=set)                     # (Block, Nummer) seit Start
    updated: float = 0.0


class Poller:
    """Liest im eigenen Thread. on_update(levels, status) wird nach jedem Durchlauf gerufen."""

    def __init__(self, transport: UsbTransport, interval: float = 0.025, status_every: float = 1.0,
                 gr_channels=(), on_update=None):
        self.t = transport
        self.interval = interval
        self.status_every = status_every
        self.gr_channels = list(gr_channels)
        self.on_update = on_update
        self.levels = Levels()
        self.status: dict = {}
        self.debug: list[str] = []
        self.error: Exception | None = None
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None
        self.reads = 0

    # --- Auswertung ---------------------------------------------------------------------
    def absorb(self, reply: P.Reply):
        lv = self.levels
        for (block, num), v in reply.meters.items():
            if block == P.B_CH and 1 <= num <= 20:
                lv.channels[num - 1] = v
            elif block == P.B_MASTER and num in (1, 2):
                lv.master[num - 1] = v
            else:
                continue
            lv.seen.add((block, num))
        lv.gr.update(reply.gr)
        self.status.update(reply.status)
        self.debug += reply.debug
        del self.debug[:-50]
        if reply.meters or reply.gr:
            lv.updated = time.monotonic()

    def drain(self, max_reads: int = 16) -> int:
        n = 0
        for _ in range(max_reads):
            raw = self.t.recv()
            self.reads += 1
            if not raw[len(P.REPLY_HEADER):].strip(bytes(1)):
                break
            self.absorb(P.parse_reply(raw))
            n += 1
        return n

    def poll_once(self, with_status: bool = False):
        """Eine Runde: Meter (oder Status) abfragen und lesen, dann jede zweite Runde die
        Reduktion eines Kanals abfragen; deren Antwort liest die nächste Runde.

        Am 22.12.2026 geprüft: Mit der Meterabfrage in einer Nachricht zusammengelegt beantwortet
        das Gerät die Reduktion nur für manche Kanäle, als eigene Nachricht für alle.
        """
        self.t.send(P.STATUS_QUERY if with_status else P.METER_QUERY)
        self.drain()
        chans = list(self.gr_channels)
        self._round = getattr(self, "_round", 0) + 1
        if chans and self._round % 2 == 0:
            self._gr_next = (getattr(self, "_gr_next", -1) + 1) % len(chans)
            self.t.send(P.gr_query(chans[self._gr_next]))

    # --- Thread -------------------------------------------------------------------------
    def run(self):
        last_status = 0.0
        try:
            self.drain()
            while not self._stop.is_set():
                now = time.monotonic()
                st = now - last_status >= self.status_every
                if st:
                    last_status = now
                self.poll_once(with_status=st)
                if self.on_update:
                    self.on_update(self.levels, self.status)
                self._stop.wait(self.interval)
        except DeviceGone as e:
            self.error = e

    def start(self):
        self._thread = threading.Thread(target=self.run, name="us20x20-poller", daemon=True)
        self._thread.start()
        return self

    def stop(self):
        self._stop.set()
        if self._thread:
            self._thread.join(2)
