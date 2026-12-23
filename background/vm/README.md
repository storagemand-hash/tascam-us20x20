# Windows VM for the protocol analysis

| File | Contents |
|---|---|
| `vm-setup.md` | complete setup of host and VM, step by step |
| `host-setup.sh` | does steps A2 and A3 (capture permissions, libvirt network, Samba share); install the packages from A1 first |
| `capture-service.sh` | runs on the host and records captures requested from the VM |
| `analysis-agent-instructions.md` | instructions for the analysis agent in the VM |
| `docker-compose.override.yml` | Docker setting from phase 1 |

To record single captures by hand on the host, the steps A1, A2, A4, A5, B1–B4 and B8 of `vm-setup.md` are enough. How to record is described in [`../protocol-evidence/README.md`](../protocol-evidence/README.md).

## Getting the third-party files

These files are not in the repository because of their copyright. Checked on 2026-12-23:

| File | Source |
|---|---|
| Settings Panel and driver V4.00 (`TASCAM_US-20x20_4.00.exe`) | [product page](https://www.tascam.com/us/product/us-20x20), `us-20x20_settingspanel_v400_win.zip` |
| Firmware 2.00 (`us-20x20_firmware_2.00.exe`) | same page, `us-20x20_fw_v200_win.zip`. Only needed if the device has an older version; the INTERFACE page of the panel shows it |
| Reference Manual, Owner's Manual | same page, or the links in [`../device/device-info.md`](../device/device-info.md) |
| `mixer_us16x08.c`, `mixer_us16x08.h` | Linux kernel, [`sound/usb/`](https://git.kernel.org/pub/scm/linux/kernel/git/torvalds/linux.git/tree/sound/usb). After `driver/build/build.sh` also in `~/us20x20-build/linux-source-*/sound/usb/` |
| Pictures of the panel | screenshots of your own panel, or the Reference Manual |

A firmware update is at your own risk; the device is no longer manufactured.

## Folders for the automatic captures

`capture.py`, `panel.py`, `capture-service.sh` and the agent instructions still use the original folder names. The share `Z:` is `~/tascam-data` on the host. From the repository folder:

```bash
Z=~/tascam-data
mkdir -p "$Z/auftraege" "$Z/windows-uebergabe/mitschnitte" "$Z/windows-uebergabe/phase2"
cp background/tools/*.py background/protocol-evidence/*.md "$Z/windows-uebergabe/phase2/"
IFACE=usbmon4 bash background/vm/capture-service.sh      # bus number from: lsusb -d 0644:8053
```

`capture-service.sh` never overwrites a capture. The new files are in `~/tascam-data/windows-uebergabe/mitschnitte/`.

| Name in the agent instructions | Today |
|---|---|
| `Z:\ERKENNTNISSE.md` | `mixer/docs/USB-PROTOCOL.md` and `../protocol-evidence/protocol.md` |
| `Z:\windows-uebergabe\CLAUDE.md` | `development/DEVELOPMENT.md` |
| `Z:\versions.txt` | `../device/versions.txt` |
| `Z:\windows-uebergabe\referenz\`, `Z:\tascam-us20x20-originals\` | table "Getting the third-party files" |

`panel.py` clicks at fixed positions and compares with its own screenshots in `C:\tascam\screens\`, among them `40_zurueck.png` (panel with initial values). It has to be adapted to your own setup.
