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
| `check_doc.py` | Linux, Windows | checks the examples in `USB-PROTOCOL.md` against the captures (needs `tshark`) |
| `panel.py`, `capture.py` | Windows VM | operate the panel with the mouse and have the host record a capture |
| `tone.py`, `iso.py` | Windows VM | play a test tone, read levels from the audio stream of a capture |

The captures themselves (about 700 MB), manuals and installers are not published. [`ARCHIVE.md`](ARCHIVE.md) lists which tools need them. How to get or create them:

- Captures: [`protocol-evidence/README.md`](protocol-evidence/README.md)
- Windows VM, installers, manuals: [`vm/README.md`](vm/README.md)
- Test data of the mixer: [`../mixer/tests/data/README.md`](../mixer/tests/data/README.md)

The kernel model for a later mixer driver is `sound/usb/mixer_us16x08.c` (sister device US-16x08) in the Linux kernel.
