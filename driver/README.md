# TASCAM US-20x20 on Linux – set up and use the driver

This folder contains everything needed to run the TASCAM US-20x20 reliably on an Ubuntu machine, also with Secure Boot active.
For this, the Linux audio driver `snd-usb-audio` is built with two fixes and loaded before use:

- **20 channels only up to 96 kHz:** Above that the driver automatically uses 12 channels, because the device cannot handle more at these rates.
- **Capture without simultaneous playback:** Without this fix, a capture on its own aborts with "Input/output error".
- In addition there is a general fix so that playback and capture with different channel counts can run together.

Detailed description, background and measurement results: `docs/DRIVER.md`.

## First setup (once per machine)

As a normal user, not with sudo:

```bash
bash setup.sh
```

The script installs missing packages (asks first), sets up the signing key if Secure Boot is active, creates the application menu entries, builds the driver and loads it.
It can be run as often as you like; it skips steps that are already done.

**With Secure Boot** the script stops once and asks for a reboot:

1. Reboot. A blue screen "MOK management" appears and waits only briefly, so press a key right away.
2. There choose **Enroll MOK → Continue → Yes →** the one-time password you just set **→ Reboot**.
3. Then run `bash setup.sh` once more.

## Before each use

The driver is not installed permanently and must be loaded after every reboot.

- Application menu: **"US-20x20: Load driver"** (group "TASCAM US-20x20"), or
- `bash load-driver.sh`

After a kernel update the script rebuilds the driver automatically (1–2 minutes).
To go back to the Ubuntu driver use "US-20x20: Unload driver" or `bash unload-driver.sh`, or reboot.

There is only one `snd-usb-audio`. If another self-built driver is loaded, e.g. the one for the Eleven Rack, the US-20x20 runs without its fixes again.

## At the device

- The MODE button must be set to **AUDIO I/F**. In MIC PRE and MIXER the device does not exchange audio with the computer. This is by design.
- Under PipeWire choose the profile **"Pro Audio"**, otherwise there are only 12 instead of 20 channels:
  `pactl set-card-profile alsa_card.usb-TASCAM_US-20x20_no_serial_number-00 pro-audio`

## Contents

| File | Purpose |
|---|---|
| `setup.sh` | set up everything (see above) |
| `load-driver.sh` | load the driver, build it first if needed (`-f` force reload, `-b` force rebuild) |
| `unload-driver.sh` | back to the Ubuntu driver |
| `build/build.sh` | build and sign (called automatically) |
| `build/setup-mok.sh` | create and enroll the Secure Boot key |
| `build/patches/` | the driver patches, authoritative version |
| `desktop/` | create (`install.sh`, run by `setup.sh`) or remove (`remove.sh`) the application menu entries |
| `icons/` | icons for the application menu |
| `tests/` | `pw-test.sh` (PipeWire), `jack-test.sh` (JACK) and `midi-test.sh` (MIDI), sections 5.3–5.5 in `docs/DRIVER.md` |
| `docs/DRIVER.md` | detailed guide, background, measurement results, patch contents |
| `logs/` | created when running: logs of all scripts, look there when there are problems |

If the folder is moved, run `bash desktop/install.sh` in the new location so that the application menu entries are correct again.
