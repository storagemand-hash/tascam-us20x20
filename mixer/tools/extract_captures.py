#!/usr/bin/env python3
"""Extracts the vendor messages from all captures and writes them as test data.

Output:
  tests/data/capture_out.txt  each distinct sent message (0x40/0x1D) as hex,
                                  with how often and in which capture it first appeared
  tests/data/capture_in.txt   each distinct reply (0xC0/0x1E) as hex

Usage: python3 tools/extract_captures.py [CAPTURE-FOLDER]
tshark reads the file from standard input, so folder permissions do not get in the way.
"""
import collections
import pathlib
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

PROJECT = pathlib.Path(__file__).resolve().parent.parent
FOLDER = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else PROJECT.parent.parent / "tascam-us20x20-archiv" / "mitschnitte"
TARGET = PROJECT / "tests" / "data"


def read_capture(path):
    filt = "usb.transfer_type == 2 && ((usb.setup.bRequest == 0x1d && usb.data_fragment) || usb.control.Response)"
    with open(path, "rb") as f:
        r = subprocess.run(["tshark", "-r", "-", "-Y", filt, "-T", "fields",
                            "-e", "usb.setup.bRequest", "-e", "usb.data_fragment", "-e", "usb.control.Response"],
                           stdin=f, capture_output=True, text=True)
    sent, replies = [], []
    for line in r.stdout.splitlines():
        fields = (line.split("\t") + ["", "", ""])[:3]
        req, data, reply = fields
        if data and req.strip() in ("29", "0x1d", "0x001d"):
            sent.append(data.replace(":", "").strip())
        elif reply:
            h = reply.replace(":", "").strip()
            if h.startswith("a1030100"):
                replies.append(h)
    return path, sent, replies


def main():
    files = sorted(FOLDER.rglob("*.pcapng"))
    if not files:
        sys.exit(f"no captures in {FOLDER}\nThey are not published, see tests/data/README.md")
    sent_n, sent_first, replies = collections.Counter(), {}, set()
    with ThreadPoolExecutor(4) as ex:
        for path, sent, e in ex.map(read_capture, files):
            name = str(path.relative_to(FOLDER))
            for h in sent:
                sent_n[h] += 1
                sent_first.setdefault(h, name)
            replies.update(e)
            print(f"{name}: {len(sent)} sent, {len(e)} replies", file=sys.stderr)
    TARGET.mkdir(parents=True, exist_ok=True)
    with open(TARGET / "capture_out.txt", "w") as f:
        f.write("# hex\tcount\tfirst_capture\n")
        for h in sorted(sent_n):
            f.write(f"{h}\t{sent_n[h]}\t{sent_first[h]}\n")
    with open(TARGET / "capture_in.txt", "w") as f:
        for h in sorted(replies):
            f.write(h + "\n")
    print(f"{len(files)} captures: {len(sent_n)} distinct sent messages, {len(replies)} distinct replies")


if __name__ == "__main__":
    main()
