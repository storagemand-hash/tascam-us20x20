"""USB-Zugriff auf das US-20x20 über pyusb (libusb).

Die Mixer-Kommandos gehen als Vendor-Requests an das Gerät (Endpoint 0). Ein Interface wird
nicht belegt, snd-usb-audio kann also geladen bleiben.

Schutz: send() lässt nur Nachrichten durch, die sich vollständig in dokumentierte Kommandos
zerlegen lassen. „Save into the unit“ und externe Clock brauchen eine ausdrückliche Freigabe.
"""
from __future__ import annotations

import threading

from . import protocol as P

TIMEOUT_MS = 500


class DeviceGone(Exception):
    """Gerät nicht gefunden oder während des Zugriffs abgezogen."""


class Refused(Exception):
    """Nachricht nicht dokumentiert oder nicht freigegeben."""


ALLOW_SAVE = "save"
ALLOW_EXTERNAL_CLOCK = "external_clock"


def check(data: bytes, allow: frozenset | set = frozenset()) -> list:
    """Prüft eine zu sendende Nachricht. Gibt die Kommandos zurück oder wirft Refused."""
    try:
        cmds = P.parse_commands(data)
    except (P.ParseError, P.Truncated, ValueError) as e:
        raise Refused(f"nicht dokumentiert: {data.hex()} ({e})") from None
    if P.encode_commands(cmds) != data:
        raise Refused(f"nicht eindeutig: {data.hex()}")
    for c in cmds:
        if isinstance(c, P.Save) and ALLOW_SAVE not in allow:
            raise Refused("Save into the unit nur mit Freigabe")
        if isinstance(c, P.Global) and c.tag == 0x19 and c.val != 1 and ALLOW_EXTERNAL_CLOCK not in allow:
            raise Refused("externe Clock nur mit Freigabe")
    if len(data) > P.REPLY_LEN:
        raise Refused(f"Nachricht länger als {P.REPLY_LEN} Bytes")
    return cmds


class UsbTransport:
    def __init__(self, timeout_ms: int = TIMEOUT_MS):
        self.timeout = timeout_ms
        self.dev = None
        self.lock = threading.Lock()

    def open(self):
        import usb.core
        dev = usb.core.find(idVendor=P.VENDOR_ID, idProduct=P.PRODUCT_ID)
        if dev is None:
            raise DeviceGone("US-20x20 nicht gefunden (lsusb -d 0644:8053)")
        self.dev = dev
        return self

    def close(self):
        if self.dev is not None:
            import usb.util
            usb.util.dispose_resources(self.dev)
            self.dev = None

    def __enter__(self):
        return self.open()

    def __exit__(self, *exc):
        self.close()

    def _ctrl(self, *args):
        import usb.core
        if self.dev is None:
            raise DeviceGone("nicht geöffnet")
        try:
            return self.dev.ctrl_transfer(*args, timeout=self.timeout)
        except usb.core.USBError as e:
            if e.errno in (19, 5) or "No such device" in str(e):     # ENODEV, EIO
                self.dev = None
                raise DeviceGone(str(e)) from None
            raise

    def send(self, data: bytes, allow=frozenset()):
        check(data, allow)
        with self.lock:
            self._ctrl(P.REQTYPE_OUT, P.REQ_SET, 0, 0, data)

    def recv(self) -> bytes:
        with self.lock:
            return bytes(self._ctrl(P.REQTYPE_IN, P.REQ_GET, 0, 0, P.REPLY_LEN))

    def query(self, data: bytes, allow=frozenset()) -> bytes:
        """Senden und direkt die Antwort holen, ohne dass ein anderer Thread dazwischenkommt."""
        check(data, allow)
        with self.lock:
            self._ctrl(P.REQTYPE_OUT, P.REQ_SET, 0, 0, data)
            return bytes(self._ctrl(P.REQTYPE_IN, P.REQ_GET, 0, 0, P.REPLY_LEN))
