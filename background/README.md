# Background

Material that is not needed to use the project but explains where the knowledge comes from.

| Folder | Content |
|---|---|
| `device/` | `device-info.md` (expected behavior according to the manual), `lsusb -v` in all modes and on USB 2.0, `versions.txt` (firmware, driver, test environment), `US-20x20_Setting.ini` (settings file of the Windows panel) |
| `protocol-evidence/` | `protocol.md`: every protocol statement with the capture that proves it; `experiment-log.md`: experiment log of all panel experiments; `capture-plan.md`: list of the experiments |
| `tools/` | Analysis tools, see below |
| `vm/` | Setup of the Windows VM for capturing: `vm-setup.md`, `host-setup.sh` (libvirt, Samba, usbmon), `capture-service.sh`, `analysis-agent-instructions.md` (instructions for the analysis agent in the VM), Docker setting from phase 1 (`docker-compose.override.yml`) |
| `design/` | Icon sources at 1024 px |

## Tools

| File | Runs on | Purpose |
|---|---|---|
| `tascam_decoder.py` | Linux, Windows | decodes the vendor messages of a capture (needs `tshark`) |
| `usb_analysis.py` | Linux, Windows | shows all non-audio transfers of a capture as a table |
| `check_doc.py` | Windows VM | checks the examples in `USB-PROTOCOL.md` against the captures |
| `panel.py`, `capture.py` | Windows VM | operate the panel with the mouse and have the host record a capture |
| `tone.py`, `iso.py` | Windows VM | play a test tone, read levels from the audio stream of a capture |

The captures themselves (about 700 MB) are not in the repository. The scripts expect them in the archive next to the repository (`../tascam-us20x20-archiv/mitschnitte/`) (stored there as `mitschnitte.zip`, unpack it first) or via the environment variable `CAPTURES`. The instructions in `vm/` describe the original setup with the share as drive `Z:`; the paths there are historical.

The kernel model for a later mixer driver is `sound/usb/mixer_us16x08.c` (sister device US-16x08) in the Linux kernel.
