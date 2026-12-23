# TASCAM US-20x20 on Linux

The TASCAM US-20x20 is a USB audio interface with a built-in DSP mixer. The manufacturer only provides a Windows driver with a Settings Panel and no longer maintains it.
This repository makes the device fully usable on Linux:

- **Audio:** two fixes to the kernel driver `snd-usb-audio`, built and loaded by script, also with Secure Boot.
- **Mixer:** a service controls the device's EQ, compressor, faders, AUX, reverb, routing and clock. It is operated through a web UI on the computer or on a tablet.

Tested with Ubuntu 26.04, kernel 7.0, device firmware 2.00.

## Layout

| Folder | Contents | Start here |
|---|---|---|
| [`driver/`](driver/) | Patches for `snd-usb-audio`, scripts to build, sign and load, tests for PipeWire and JACK | [`driver/README.md`](driver/README.md) |
| [`mixer/`](mixer/) | Service `us20x20d` (Python) and web UI, tests | [`mixer/README.md`](mixer/README.md) |
| [`development/`](development/) | Development history from the first analysis to the finished mixer, GUI mockups | [`development/README.md`](development/README.md) |
| [`background/`](background/) | Device data, evidence from the protocol analysis, analysis tools, VM setup | [`background/README.md`](background/README.md) |

## Quick start

```bash
# 1. Audio: set up the driver (once per computer, asks for sudo)
bash driver/setup.sh

# 2. Install the mixer
mixer/tools/build_deploy.sh
mixer/deploy/install.sh --system    # shows the one-time sudo commands (packages, udev rule)
mixer/deploy/install.sh             # installs the user service, asks for a PIN
```

The mixer then runs at http://localhost:8020/.

The kernel source is not in the repository. `driver/build/build.sh` fetches it from the Ubuntu package `linux-source` matching the running kernel, applies the patches and builds only the module.

## Development

- Work happens on the `develop` branch; `main` contains only accepted states.
- Every change comes with its test cases: `driver/tests/`, `mixer/tests/`.
- Mixer tests without a device: `cd mixer && python3 -m unittest discover -s tests`
- USB captures, manuals and Windows installers are not published (size, copyright). They are only needed to repeat the protocol analysis, not to use, build or test the project. [`background/ARCHIVE.md`](background/ARCHIVE.md) lists where they are needed and how to get or create them.

## Safety at the device

The mixer only sends messages documented in [`mixer/docs/USB-PROTOCOL.md`](mixer/docs/USB-PROTOCOL.md); firmware functions are never touched. Saving to the device and external clock require a confirmation. The PIN only protects against accidental access on the home network: the service does not belong on the internet.

## License

GPL-2.0, see [`LICENSE`](LICENSE). This project is not affiliated with the manufacturer.
