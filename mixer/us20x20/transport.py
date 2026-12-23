"""USB access to the US-20x20 via pyusb (libusb).

The mixer commands go to the device as vendor requests (endpoint 0). No interface is
claimed, so snd-usb-audio can stay loaded.

Protection: send() only lets through messages that can be split completely into documented
commands. "Save into the unit" and an external clock need an explicit permission.
"""
from __future__ import annotations

import threading

from . import protocol as P

TIMEOUT_MS = 500


class DeviceGone(Exception):
    """Device not found or unplugged during access."""


class TransferFailed(DeviceGone):
    """Transfer failed (e.g. timeout), but the device is probably still there: try again."""


class Refused(Exception):
    """Message not documented, not permitted or rejected by the device."""


ALLOW_SAVE = "save"
ALLOW_EXTERNAL_CLOCK = "external_clock"


def check(data: bytes, allow: frozenset | set = frozenset()) -> list:
    """Check a message to be sent. Returns the commands or raises Refused."""
    try:
        cmds = P.parse_commands(data)
    except (P.ParseError, P.Truncated, ValueError) as e:
        raise Refused(f"not documented: {data.hex()} ({e})") from None
    if P.encode_commands(cmds) != data:
        raise Refused(f"ambiguous: {data.hex()}")
    for c in cmds:
        if isinstance(c, P.Save) and ALLOW_SAVE not in allow:
            raise Refused("Save into the unit only with permission")
        if isinstance(c, P.Global) and c.tag == 0x19 and c.val != 1 and ALLOW_EXTERNAL_CLOCK not in allow:
            raise Refused("external clock only with permission")
    if len(data) > P.REPLY_LEN:
        raise Refused(f"message longer than {P.REPLY_LEN} bytes")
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
            raise DeviceGone("US-20x20 not found (lsusb -d 0644:8053)")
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
            raise DeviceGone("not open")
        try:
            return self.dev.ctrl_transfer(*args, timeout=self.timeout)
        except usb.core.USBError as e:
            if e.errno in (19, 5) or "No such device" in str(e):     # ENODEV, EIO
                self.dev = None
                raise DeviceGone(str(e)) from None
            if e.errno == 32:                                        # EPIPE: sending it again would not help
                raise Refused(f"rejected by the device: {e}") from None
            raise TransferFailed(str(e)) from None

    def send(self, data: bytes, allow=frozenset()):
        check(data, allow)
        with self.lock:
            self._ctrl(P.REQTYPE_OUT, P.REQ_SET, 0, 0, data)

    def recv(self) -> bytes:
        with self.lock:
            return bytes(self._ctrl(P.REQTYPE_IN, P.REQ_GET, 0, 0, P.REPLY_LEN))

    def query(self, data: bytes, allow=frozenset()) -> bytes:
        """Send and fetch the reply right away, without another thread getting in between."""
        check(data, allow)
        with self.lock:
            self._ctrl(P.REQTYPE_OUT, P.REQ_SET, 0, 0, data)
            return bytes(self._ctrl(P.REQTYPE_IN, P.REQ_GET, 0, 0, P.REPLY_LEN))
