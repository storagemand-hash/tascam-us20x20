#!/usr/bin/env python3
"""
Analysis of USBPcap captures (.pcapng) of the TASCAM US-20x20.

Shows all non-audio transfers (control, bulk, interrupt) of a device as a table:
time, endpoint, direction, setup packet (bmRequestType, bRequest, wValue, wIndex, wLength) and data.

Requires Wireshark (tshark) and Python 3. Only the standard library is used.

Examples (PowerShell, in the folder phase2):
  python usb_analysis.py ..\\mitschnitte\\00_leerlauf.pcapng --devices
      -> lists USB addresses in the capture; note the one of the US-20x20 (or automatic)
  python usb_analysis.py ..\\mitschnitte\\20_ch1_fader_0dB_-10dB.pcapng
      -> all control transfers of the US-20x20
  python usb_analysis.py ..\\mitschnitte\\20_ch1_fader_0dB_-10dB.pcapng --base ..\\mitschnitte\\00_leerlauf.pcapng
      -> only transfers that do not occur in the idle capture (the interesting ones)
  python usb_analysis.py ... --csv result.csv
"""
import argparse
import collections
import csv
import os
import shutil
import subprocess
import sys

WANTED_FIELDS = [
    "frame.number",
    "frame.time_relative",
    "usb.device_address",
    "usb.endpoint_address",
    "usb.transfer_type",
    "usb.irp_info.direction",
    "usb.control_stage",
    "usb.bmRequestType",
    "usb.setup.bRequest",
    "usb.setup.wValue",
    "usb.setup.wIndex",
    "usb.setup.wLength",
    "usb.data_fragment",
    "usb.capdata",
]
TYPE = {"0x00": "ISO", "0x01": "INT", "0x02": "CTRL", "0x03": "BULK"}


def find_tshark():
    t = shutil.which("tshark")
    if t:
        return t
    for p in (r"C:\Program Files\Wireshark\tshark.exe", r"C:\Program Files (x86)\Wireshark\tshark.exe"):
        if os.path.exists(p):
            return p
    sys.exit("tshark not found. Install Wireshark or add tshark to the PATH.")


def valid_fields(tshark):
    """Only use fields that this Wireshark version knows."""
    out = subprocess.run([tshark, "-G", "fields"], capture_output=True, text=True, errors="replace").stdout
    known = {z.split("\t")[2] for z in out.splitlines() if z.startswith("F\t") and z.count("\t") >= 2}
    fields = [f for f in WANTED_FIELDS if f in known]
    missing = [f for f in WANTED_FIELDS if f not in known]
    if missing:
        print("Note: tshark does not know these fields, they are omitted:", ", ".join(missing), file=sys.stderr)
    return fields


def read(tshark, file, fields, filter_):
    cmd = [tshark, "-r", file, "-Y", filter_, "-T", "fields", "-E", "separator=\t", "-E", "occurrence=f"]
    for f in fields:
        cmd += ["-e", f]
    r = subprocess.run(cmd, capture_output=True, text=True, errors="replace")
    if r.returncode != 0:
        sys.exit("tshark error:\n" + r.stderr)
    rows = []
    for z in r.stdout.splitlines():
        values = z.split("\t")
        values += [""] * (len(fields) - len(values))
        rows.append(dict(zip(fields, values)))
    return rows


def hexnorm(s):
    return s.replace(":", "").replace(" ", "").lower()


def device_overview(tshark, file, fields):
    rows = read(tshark, file, fields, "usb")
    count = collections.Counter()
    for z in rows:
        count[(z.get("usb.device_address", ""), TYPE.get(z.get("usb.transfer_type", ""), z.get("usb.transfer_type", "")),
               z.get("usb.endpoint_address", ""))] += 1
    print("Address  Type  Endpoint  Packets")
    for (a, t, e), n in sorted(count.items(), key=lambda x: (x[0][0], x[0][1], x[0][2])):
        print(f"{a:>7}  {t:<5} {e:<9} {n}")
    print("\nThe US-20x20 has isochronous endpoints 0x83 (IN), 0x07 (OUT) and 0x85 (feedback),")
    print("bulk 0x02/0x81 (MIDI). Pass this address with --address (or trust the automatic detection).")


def guess_address(tshark, file, fields):
    rows = read(tshark, file, fields, "usb.transfer_type == 0x00")
    count = collections.Counter(z.get("usb.device_address", "") for z in rows
                                if z.get("usb.endpoint_address", "").lower() in ("0x83", "0x07", "0x85"))
    if not count:
        return None
    return count.most_common(1)[0][0]


def signature(z, with_in_data):
    direction_in = z.get("usb.irp_info.direction", "") in ("1", "0x01") or z.get("usb.endpoint_address", "").lower().startswith("0x8")
    data = hexnorm(z.get("usb.data_fragment", "") or z.get("usb.capdata", ""))
    if direction_in and not with_in_data:
        data = "<in>"
    return (z.get("usb.endpoint_address", ""), z.get("usb.transfer_type", ""), z.get("usb.bmRequestType", ""),
            z.get("usb.setup.bRequest", ""), z.get("usb.setup.wValue", ""), z.get("usb.setup.wIndex", ""), data)


def row_text(z):
    typ = TYPE.get(z.get("usb.transfer_type", ""), z.get("usb.transfer_type", ""))
    d = z.get("usb.irp_info.direction", "")
    direction = "←device" if d in ("1", "0x01") else ("→device" if d in ("0", "0x00") else "")
    setup = ""
    if z.get("usb.bmRequestType"):
        setup = (f"bmRT={z.get('usb.bmRequestType')} bReq={z.get('usb.setup.bRequest')} "
                 f"wVal={z.get('usb.setup.wValue')} wIdx={z.get('usb.setup.wIndex')} wLen={z.get('usb.setup.wLength')}")
    data = hexnorm(z.get("usb.data_fragment", "") or z.get("usb.capdata", ""))
    data = " ".join(data[i:i + 2] for i in range(0, len(data), 2))
    return (f"{z.get('frame.number', ''):>6} {float(z.get('frame.time_relative') or 0):8.3f}s "
            f"EP {z.get('usb.endpoint_address', ''):<5} {typ:<4} {direction:<7} {setup}  {data}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("file", help="capture (.pcapng)")
    ap.add_argument("--devices", action="store_true", help="only list the USB addresses in the capture")
    ap.add_argument("--address", help="USB address of the US-20x20 (otherwise automatic via the audio endpoints)")
    ap.add_argument("--base", help="comparison capture (e.g. idle); hide transfers that occur there")
    ap.add_argument("--with-in-data", action="store_true",
                    help="also consider response data from the device in the comparison (otherwise meter values change everything)")
    ap.add_argument("--csv", help="also save the result as CSV")
    a = ap.parse_args()

    tshark = find_tshark()
    fields = valid_fields(tshark)
    if a.devices:
        device_overview(tshark, a.file, fields)
        return

    adr = a.address or guess_address(tshark, a.file, fields)
    if not adr:
        sys.exit("US-20x20 not detected automatically (no audio endpoints in the capture). Check with --devices "
                 "and pass --address.")
    print(f"US-20x20 = USB address {adr}", file=sys.stderr)
    filt = f"usb.device_address == {adr} && usb.transfer_type != 0x00"
    rows = read(tshark, a.file, fields, filt)

    if a.base:
        badr = a.address or guess_address(tshark, a.base, fields) or adr
        base = collections.Counter(signature(z, a.with_in_data)
                                   for z in read(tshark, a.base, fields,
                                                 f"usb.device_address == {badr} && usb.transfer_type != 0x00"))
        new = []
        for z in rows:
            s = signature(z, a.with_in_data)
            if base[s] > 0:
                base[s] -= 1
            else:
                new.append(z)
        print(f"{len(rows)} control transfers, {len(new)} of them not in the base capture:\n", file=sys.stderr)
        rows = new

    for z in rows:
        print(row_text(z))

    if a.csv:
        with open(a.csv, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=fields)
            w.writeheader()
            w.writerows(rows)
        print(f"\nCSV: {a.csv}", file=sys.stderr)


if __name__ == "__main__":
    main()
