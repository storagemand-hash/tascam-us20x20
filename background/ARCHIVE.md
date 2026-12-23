# The archive: what is not in the repository

During development there was an archive folder `tascam-us20x20-archiv/` next to the repository. It is **not published**: the USB captures are too large (about 700 MB), and manuals and installers belong to the manufacturer.

**Nobody needs it to use the project.** Driver, mixer and all automated tests work without it. It is only needed to repeat the protocol analysis, and everything required for that can be obtained or created again.

## Tools that need archive data

| File | Needs | Without it | How to get the data |
|---|---|---|---|
| [`mixer/tools/extract_captures.py`](../mixer/tools/extract_captures.py) | USB captures | aborts with "no captures in …". Only needed to regenerate `mixer/tests/data/`, which is in the repository | [`mixer/tests/data/README.md`](../mixer/tests/data/README.md) |
| [`background/tools/check_doc.py`](tools/check_doc.py) | USB captures | aborts with a message | [`protocol-evidence/README.md`](protocol-evidence/README.md) |
| `background/tools/tascam_decoder.py`, `usb_analysis.py`, `iso.py` | any capture as an argument | – | [`protocol-evidence/README.md`](protocol-evidence/README.md) |

Both tools that read all captures look in `../tascam-us20x20-archiv/mitschnitte/` next to the repository. For another folder:

```bash
python3 mixer/tools/extract_captures.py FOLDER
CAPTURES=FOLDER python3 background/tools/check_doc.py
```

## Files that only mention archive data

| File | Mentions | Where to find it |
|---|---|---|
| `protocol-evidence/protocol.md`, `experiment-log.md`, `capture-plan.md` | single captures as evidence | [`protocol-evidence/README.md`](protocol-evidence/README.md) |
| `device/versions.txt` | captures, firmware and panel installer | [`vm/README.md`](vm/README.md) |
| `vm/analysis-agent-instructions.md` | manuals, panel pictures, `mixer_us16x08.c`, earlier notes | [`vm/README.md`](vm/README.md) |
| `tools/capture.py`, `tools/panel.py`, `vm/capture-service.sh` | old folder names of the Windows VM setup; they create captures and read nothing from the archive | [`vm/README.md`](vm/README.md) |

## Contents of the archive

| Folder / file | Contents | Used in the repository |
|---|---|---|
| `mitschnitte.zip` | 92 USB captures, among them the first driver installation | yes, see above |
| `originale/` | manuals, Windows installers, pictures of device and panel | only mentioned |
| `referenz/` | `mixer_us16x08.c/.h` from the Linux kernel | only mentioned |
| `alte-dokumente/` | outdated plans and notes | only mentioned |
| `logs/`, `Entwicklungsdokumentation.pdf` | test logs of phase 1, older version of `development/DEVELOPMENT.md` | no |
| `us20x20-mixer-verlauf.bundle` | git history of the former mixer repository | no |
