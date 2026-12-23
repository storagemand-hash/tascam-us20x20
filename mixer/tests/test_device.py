"""Real device thread with a stubbed USB transport: timeout or unplugged? No hardware."""
import pathlib
import sys
import threading
import time
import unittest
from unittest import mock

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from us20x20 import device as D                                 # noqa: E402
from us20x20 import protocol as P                               # noqa: E402
from us20x20.transport import DeviceGone, TransferFailed        # noqa: E402


class StubTransport:
    error = None                    # raised by every access while set

    def open(self):
        if isinstance(self.error, DeviceGone) and not isinstance(self.error, TransferFailed):
            raise self.error
        return self

    def close(self):
        pass

    def send(self, data, allow=frozenset()):
        if self.error:
            raise self.error

    def recv(self):
        if self.error:
            raise self.error
        return P.REPLY_HEADER + bytes(60)


class RealDeviceTest(unittest.TestCase):
    def test_timeout_and_unplugged(self):
        for error, stalled in ((TransferFailed("timeout"), True), (DeviceGone("unplugged"), False)):
            with self.subTest(error=error), mock.patch.object(D, "UsbTransport", StubTransport), \
                    mock.patch("builtins.print"):
                StubTransport.error = None
                up, down = threading.Event(), threading.Event()
                dev = D.RealDevice(retry=0.05, on_connect=up.set, on_disconnect=down.set).start()
                try:
                    self.assertTrue(up.wait(2))
                    up.clear()
                    StubTransport.error = error
                    self.assertTrue(down.wait(2))
                    time.sleep(0.15)                            # several attempts to reconnect
                    self.assertFalse(dev.connected)
                    self.assertEqual(dev.stalled, stalled)
                    StubTransport.error = None
                    self.assertTrue(up.wait(2))                 # comes back by itself
                    self.assertTrue(dev.connected)
                finally:
                    dev.stop()


if __name__ == "__main__":
    unittest.main()
