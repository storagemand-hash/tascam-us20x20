# US-20x20 Mixer – Development Documentation

As of 2026-12-22. The path from the first test under Linux to the finished mixer.

## Overview

Since 2026-12-22 the TASCAM US-20x20 can be mixed entirely under Linux: a service on the computer controls the device's DSP mixer, and it is operated through a web UI on the computer or on a tablet.

TASCAM supplies only a Windows driver with a Settings Panel and no longer maintains it. Audio did work under Linux, but the internal mixer with EQ, compressor, faders, AUX, reverb and routing was not reachable.

| Phase | Contents | Period | Result |
| --- | --- | --- | --- |
| 1 | Make audio under Linux reliable | 2026-12-18 – 2026-12-20 | two kernel fixes in `snd-usb-audio`, folder `driver/` |
| 2a | Decode the USB protocol of the Settings Panel | 2026-12-21 | 92 captures, protocol description `mixer/docs/USB-PROTOCOL.md` |
| 2b | Build the mixer program | 2026-12-22 | service `us20x20d` with web UI, folder `mixer/` |
| 3 | Mixer control in the kernel | open | outlook |

Evidence, analysis tools and device data are in `background/`.

## Starting point and phase 1: audio

Phase 1 made audio under Linux reliable with two fixes to the kernel driver `snd-usb-audio`; the mixer remained unreachable at that point.

The inventory on 2026-12-18 showed a class-compliant device with USB Audio Class 2.0. Linux binds it with the standard driver, but `amixer` finds not a single control. There is no separate vendor interface, so the DSP is controlled via control transfers on endpoint 0.

Two faults in audio operation had to be fixed:

- **Sample rate:** With 20 channels the device sounds distorted from 176.4 kHz upward. The fix limits 20 channels to at most 96 kHz; above that the driver uses the 12-channel setting.
- **Capture only:** A recording without simultaneous playback aborts with "Input/output error", because the device only starts its clock together with playback. The fix keeps the playback endpoint running with silence during every recording.

MIDI was tested afterwards, on 2026-12-23: it works without a patch. The only limit is that the device drops data when more than about 7 kB is waiting to be sent (`driver/docs/DRIVER.md`, section 5.5).

The result is the folder `driver/`: it builds the patched driver, signs it for Secure Boot and loads it via two launchers in the "TASCAM US-20x20" menu.

Already at this stage the sister device US-16x08 served as the model for the mixer. The kernel has a mixer driver for it (`mixer_us16x08.c`).

## Phase 2a: decoding the protocol

On 2026-12-21, phase 2a derived the complete control protocol of the Settings Panel from 92 USB captures, without sending a single command to the device itself.

**Environment:**

- Windows 10 VM `win10-tascam` under QEMU/libvirt with the TASCAM driver and Settings Panel V4.00
- the device in the VM via USB passthrough
- storage on the host as a Samba share, drive Z: in the VM
- capture on the host with `dumpcap` on `usbmon4`, analysis with `tshark` and a custom decoder (`background/tools/tascam_decoder.py`)

**Method:** Exactly one action in the panel per capture, with a known before and after value, for example fader channel 1 from 0 to −10 dB. The firmware was updated from 1.02 to 2.00 along the way; the protocol stayed the same.

**Result:** As with the US-16x08, the panel talks via vendor control transfers on endpoint 0. Setting uses request `0x1D`, reading uses `0x1E`, always 64 bytes. Each message consists of elements of the form type, length, value. A parameter is addressed by block and channel: `61 02 <block> 62 02 <channel> <parameter> 02 <value>`, with the blocks output, master, computer, channel and AUX.

The authoritative description of all parameters with value ranges and example bytes is `mixer/docs/USB-PROTOCOL.md`. Two findings shaped the later architecture:

- **Readable values:** The device reports status (mode, rate, clock, firmware) and meter levels, but **no mixer values**. The program therefore has to keep track of the mixer state itself.
- **Writing at startup:** When opened, the panel writes its complete state to the device.

## Web UI design

The web UI follows a custom design in the style of an analog console. Variant B with 3D knobs and a red master fader was accepted. The existing `tascam-gtk` of the US-16x08 served only as a counterexample.

**Pages:**

- **Analog 1–10 and Digital 11–20:** ten channel strips each, the master on the right
- **Outputs:** the source for each of the 20 outputs
- **Device:** status, clock, digital format, scenes, saving, access

**Channel strip from top to bottom**, as on an analog console:

1. Compressor with RATIO and GAIN, plus the gain reduction display
2. EQ with four gain knobs
3. AUX 1–4 with tap OFF, PRE or POST
4. Pan
5. Fader with S, M and Ø as small square buttons next to it
6. Channel number and editable name

**Flyouts:** Rarely used controls sit behind a narrow flyout tab on the right edge. For the compressor these are THR, ATT and REL, for the EQ frequency, Q and LOW CUT. Only one flyout is open at a time; a tap on a channel number closes all of them.

**Changes after the first review:**

- The row of channel numbers at the top was dropped; the number sits at the bottom by the fader.
- dB values below the faders were dropped.
- Mute buttons that are off are gray instead of dark red.

The drafts are HTML files in `development/mockups/`; the accepted ones are the files with `2` in the name.

## Architecture

The mixer consists of a service `us20x20d`, which is the only program that talks to the device, and a web UI that any browser on the home network can load.

```
 Browser on computer ─┐      ┌─ Service us20x20d (Python) ─────────────────────┐
                      │      │  Hub: WebSocket and HTTP                        │
 Tablet on Wi-Fi ─────┼──────┼─ Sign-in with PIN, changes to all               │
   WebSocket,         │      │        ↕                                        │
   port 8020          ┘      │  State and storage                              │
                             │  Mixer state, scenes, PIN in ~/.config          │
                             │        ↕                                        │
                             │  USB thread (pyusb)                             │      US-20x20
                             │  sends commands, reads meters 36 times/s ←──────┼───→  DSP mixer
                             └─────────────────────────────────────────────────┘  Vendor control on EP0
```

Because the device does not report its mixer values, the state in the service is the only source for the mixer state. Every change goes to the device and, as a message, to all connected browsers, so computer and tablet stay in sync.

- **Service:** Python with asyncio, pyusb in its own thread, and websockets. Fast fader movements are batched; meter values go to each browser 20 times per second.
- **Web UI:** plain HTML, CSS and JavaScript without a build step, scaled to a stage of 1280 × 900 points.
- **Messages:** JSON over WebSocket, for example `{"t":"set","p":"ch.9.fader","v":-10}`. Each value has a path such as `ch.<n>.comp.ratio` or `route.audio.3`.
- **Access:** sign-in with PIN; afterwards the browser keeps a token for 180 days. After 5 failed attempts the service locks out the address for 60 s.
- **Startup behavior:** selectable between "Leave device unchanged" and "Write service state to device".
- **Mode:** If it changes via the MODE button, the service sends the matching routing.

## Phase 2b: implementation in 14 steps

Phase 2b ran on 2026-12-22 in steps 0 to 13. Each step ended with tests, an acceptance check at the device, and a commit.

The order went from safest to riskiest: first code without the device, then read-only, then a single command, and only after that everything.

| Step | Contents |
| --- | --- |
| 13 | Wrap-up: user service, launcher, `install.sh`, QR code, soak test, README; afterwards deploy folder and icon |
| – | Channel groups (see separate section) |
| 12 | Service with the real device, ping/pong latency measurement |
| 11 | Outputs and Device pages; startup behavior, change PIN, connected devices |
| 10 | Channel strip, master, both mixer pages |
| 9 | Controls: knob, fader, pan, buttons, meter, flyout |
| 8 | Web UI skeleton: scaling, pages, sign-in |
| 7 | Service `us20x20d` with WebSocket and PIN |
| 6 | State, files, scenes |
| 5 | All parameters via the command line, verified with a test tone |
| 4 | First command: compressor channel 9 |
| 3 | Reading meters |
| 2 | USB access, read-only: status query |
| 1 | Protocol library without the device |
| 0 | Packages, udev rule, repository, device back from the VM |

At the start a GTK application was planned. The wish to operate the mixer from a tablet as well led, before step 1, to the split into service and web UI.

## Findings at the device

On the real device, 53 of 54 parameter tests were confirmed; the one deviation was due to a wrong expectation, not the device.

Measurements used a test tone through a cable loop from LINE OUT 3 to LINE IN 9 (`tools/probe_all.py`). The tool sends one parameter at a time and reads back the meter of channel 9 and of the master.

**Device responses:**

- Responses come from a queue and lag behind. An element cut off at 64 bytes arrives complete on the next read.
- A meter query returns all 20 channels and master L/R in two reads, about 36 rounds per second.
- The device answers the compressor gain reduction only for the last request of a round, and reliably only as a separate message. The service therefore queries, every second round, one channel with the compressor switched on, in rotation.

**Mixer:**

- The channel meter is taken after EQ and compressor, but before the fader.
- Mute also mutes the PRE AUX sends.
- Pan at center attenuates by 3 dB.
- EQ ±12 dB and compressor gain are exact.
- Only AUX 1 feeds the reverb.
- Computer channels on the stereo bus: odd left, even right.

**Saving:**

- Unsaved changes are lost at power-off; the device then loads the saved state.
- A state only becomes permanent with "Save to device".

## Channel groups

Neighboring channels can be linked into groups; this replaces the compressor's LINK button and was added after step 12 was completed.

The device only knows a compressor link for fixed pairs 1+2, 3+4 and so on. What was wanted instead was the ability to link any neighbors, with shared faders.

**Rules:**

- A round button between two name fields links (green +) or unlinks (red −). Several links form a group, for example 3–5. Channels 10 and 11 are on different pages and cannot be linked.
- **Coupled:** all compressor values, S and M. For pairs 1+2, 3+4 … the service additionally switches on the real compressor link in the device.
- **Individual:** Ø, EQ, AUX and pan. Ø is deliberately left free, because pairs such as snare top and bottom need different polarity.
- **Faders** move together in dB. If one hits +6 dB at the top, the group stops. If one slides below −∞, the service remembers the offset.
- **Adjusting individually:** hold the fader cap for 0.5 s (it turns yellow), Alt key with the mouse, or trim mode via the ⇅ button between the channel numbers.

**Iterations after feedback:**

1. A merged name field was covered by the −. Now each channel keeps its own field; a bridge connects them visually.
2. The ⇅ button could not be clicked because the neighboring field caught the click. It now sits between the numbers.
3. A long press on the tablet triggered the context menu. That is now disabled.
4. A flyout covered half of the link button. Now only the flyout itself comes to the front.
5. Bridge with a 1-pixel gap and shadow seam, yellow bar in trim mode, clipped circle: fixed.

In the state, a group is the path `link.<n>` (channel n with n+1).

## Tests and acceptance

All 51 automated tests pass without the device, and the test list of step 13 passed completely on the real device.

The automated tests (`python3 -m unittest discover -s tests`) check the protocol, poller, command line, state with groups, and the service with a fake device. The service tests cover, among other things, two clients, PIN, lockout, scenes, external clock and HTTP.

| Test | Result |
| --- | --- |
| All parameters with test tone | 53 of 54, the deviation was a wrong expectation |
| Unplugging and replugging | connection comes back on its own after about 2 s |
| Changing mode with the MODE button | AUDIO I/F, MIXER, MIC PRE detected, routing sent |
| Computer and tablet at the same time | faders follow, meters on both |
| Latency on Wi-Fi | tablet about 11 ms round trip, on the computer 0.6 ms |
| Restart of service and browser | state and sign-in are retained |
| Scenes on the real device | save, load, delete work |
| Soak test 30 min, 2 clients | CPU 7.9 % of one core, memory constant at 68 MB, 19.6 meter messages/s per client, 13,500 changes, 0 errors |

The web UI could not be viewed automatically during development, because Firefox as a Snap did not run headless in the sandbox. Every view was therefore checked by hand on the computer and on the tablet.

## Installation and operation

The mixer runs as the user service `us20x20d` and starts on port 8020 with every login.

**Installing and updating:**

1. `mixer/tools/build_deploy.sh` creates the folder `deploy/` with the service, web UI, service and launcher files, icon, udev rule and `install.sh`. The folder is not in git.
2. `mixer/deploy/install.sh` copies the program to `~/.local/share/us20x20-mixer`, sets up the service and launcher, and asks for the PIN the first time.

This way the service runs independently of the development folder. A new version is installed with the same two commands.

| Location | Contents |
| --- | --- |
| `~/.local/share/us20x20-mixer` | installed program, version in `VERSION` |
| `~/.config/us20x20` | mixer state, scenes, settings, PIN hash, sign-ins |
| `~/.config/systemd/user/us20x20d.service` | service |
| Menu "TASCAM US-20x20" | launcher "US-20x20 Mixer", next to the driver launchers |

**Usage:** on the computer http://localhost:8020/, on the tablet the address or the QR code on the Device page.

- **Log:** `journalctl --user -u us20x20d -f`
- **Releasing the device:** For the command line or the panel in the VM, first run `systemctl --user stop us20x20d`; otherwise the USB device is busy.

## Rules during development

The device is no longer manufactured and is hard to replace; therefore fixed rules applied, some of which the program enforces itself.

| Rule | Implementation |
| --- | --- |
| Send only documented commands, no unknown tags, no firmware functions | every message is fully checked before sending (`transport.check`) |
| "Save to device" only with consent | service requires `confirm:true`, web UI asks |
| External clock only with consent, then back to INTERNAL | service requires `confirm:true`; when writing everything, only INTERNAL is sent |
| Panel in the VM and own program never on the device at the same time | reassign the device via `virsh` or stop the service before every switch |
| Before sound tests, LINE OUT 1–2 and PHONES turned down | turned down by hand before every test |
| Avoid feedback through the cable LINE OUT 3 → LINE IN 9 | output 3 stays on computer 3, also in the MIXER assignment |
| The PIN only protects against accidental access | service only on the home network, never on the internet; lockout after 5 failed attempts |
| Always record progress | commit after each accepted step, state in the implementation plan |

The first command sent by the project itself, in step 4, was deliberately harmless: compressor on channel 9 on and off again, with a person at the device.

## Open items and outlook

The mixer is usable day to day; what remains open are only checks for which sources were missing, and the kernel variant as phase 3.

- [ ] Check the meters of the digital inputs (COAX, OPTICAL); no digital source was available.
- [ ] Measure the shared regulation with the compressor link; this needs two inputs with different levels.
- [ ] Verify solo and the internal sample rate in MIXER mode at the device.

**Phase 3:** A second backend `backend_alsa.py` could address the controls via ALSA controls of a kernel mixer driver, following the model of `mixer_us16x08.c`. The web UI and the WebSocket protocol would remain unchanged.
