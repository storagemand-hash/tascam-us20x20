# Protocol evidence and how to create the captures

| File | Contents |
|---|---|
| `protocol.md` | every protocol statement with the capture that proves it |
| `experiment-log.md` | log of all experiments with the panel |
| `capture-plan.md` | list of the experiments, file names, values before and after |

The captures named here (`fw200/01_…`, `22_ch1_fader_…`) are not in the repository, see [`../ARCHIVE.md`](../ARCHIVE.md). The messages they contain are: `mixer/tests/data/capture_out.txt` lists every distinct message the panel sent, together with the capture it first appeared in.

## Creating the captures again

You need the device, a Linux computer and a Windows VM with the TASCAM Settings Panel. The panel runs in the VM, the capture on the Linux host.

**1. Preparation** (once): set up host and VM, see [`../vm/README.md`](../vm/README.md).

**2. Release the device.** The mixer service and the panel must never use it at the same time:

```bash
systemctl --user stop us20x20d
```

Then pass the device to the VM (step B8 in `../vm/vm-setup.md`), set the MODE button to AUDIO I/F and open the panel.

**3. Find the bus.** `lsusb -d 0644:8053` shows e.g. `Bus 004`; the interface is then `usbmon4`.

**4. Record one experiment.** Take number and name from `capture-plan.md`, one change per capture:

```bash
mkdir -p ~/captures/fw200
dumpcap -i usbmon4 -a duration:20 -w "$HOME/captures/23_ch2_fader_0dB_-10dB.pcapng"
```

Wait 3 s after the start, make exactly **one** change in the panel, then wait until the capture ends. Do not play audio, otherwise the files become very large (exception: the experiments 92c/92d and 97/98 with a test tone).

**5. Check it:**

```bash
python3 background/tools/tascam_decoder.py ~/captures/23_ch2_fader_0dB_-10dB.pcapng --short
```

For this example it must show block 4, channel 2, tag 0x81 with the last value -10.

**6. Give the device back:** remove it from the VM, then `systemctl --user start us20x20d`.

Instead of steps 4 and 5 by hand, `../tools/capture.py` and `../vm/capture-service.sh` let a script in the VM request the captures.

### Folder layout

| Path | Contents |
|---|---|
| `NN_….pcapng` | the experiments with firmware 2.00 |
| `fw200/01_start_panel_oeffnen.pcapng` | opening the panel with firmware 2.00; the panel writes its complete state, which makes this the most useful single capture |
| `fw102/` | three captures with the older firmware 1.02, for comparison only |

The captures with firmware 1.02 can only be repeated with a device that still has it. `check_doc.py` does not need them.

### Caution

These experiments change something in the device or need a person next to it:

- **95, 98 (Save into the unit)** overwrite the state stored in the device.
- **90 (external clock)** leaves the device without a clock until it is set back to INTERNAL.
- **97, 98 (test tone)** turn down the outputs first.
- Decline firmware updates offered by the panel unless you want them. Firmware functions are not part of the experiments.

## Checking the protocol description

```bash
CAPTURES=~/captures python3 background/tools/check_doc.py
```

This compares the examples and the tag table in `mixer/docs/USB-PROTOCOL.md` with the captures (needs `tshark`). It reads the top folder and `fw200/` and skips files over 3 MB. With the original captures the result is:

```
77 captures, 2630 distinct messages, 30 examples; not found: []
In captures, not in table 16: []
In table 16, never seen: ['0xa1']
Dead links: []
```
