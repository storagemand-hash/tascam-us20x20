# Project: TASCAM US-20x20 – automatic protocol analysis in the Windows VM

Goal: for every control of the TASCAM Settings Panel, record which USB message it sends (control → request → values).
From the results, a Python prototype (pyusb) and a kernel mixer quirk modeled on `mixer_us16x08.c` will later be built under Linux.

You work through the experiments from `Z:\windows-uebergabe\phase2\capture-plan.md` **on your own**: operate the panel with pyautogui, have the host capture, decode, enter the result.

## Environment

- Windows 10 VM `win10-tascam` on an Ubuntu host. Working directory `C:\tascam`, shell PowerShell or Git Bash.
- `Z:\` is the host's Samba share (`~/tascam-data`). **Only there is anything stored safely.** The VM is occasionally reverted to a snapshot, and everything in `C:\` is lost then.
- Screen: fixed at **1600 × 900**, scaling 100 %. The panel window is about 1276 × 762. **Do not change the resolution.**
- The US-20x20 is passed through via USB. Driver and Settings Panel V4.00, firmware **2.00 (Build 0053)**. Details in `Z:\versions.txt`.
- Tools: Python 3 with pyautogui, pillow, pywinauto; Wireshark/tshark (`C:\Program Files\Wireshark\tshark.exe`); Git Bash.
- You can save screenshots with pyautogui and look at them with the Read tool. Put them in `C:\tascam\screens\`. Reference images of the panel are in `Z:\tascam-us20x20-originals\*.jpg`.

## Documents

- `Z:\ERKENNTNISSE.md`: summary of all results so far. **Read first.**
- `Z:\windows-uebergabe\phase2\protocol.md`: **results file**, every statement with evidence (capture name)
- `Z:\windows-uebergabe\phase2\capture-plan.md`: experiments, checklist, notes table
- `Z:\windows-uebergabe\CLAUDE.md`: background of the Linux work, US-16x08 as a model
- `Z:\windows-uebergabe\referenz\`: manuals (the Reference Manual describes every control) and `mixer_us16x08.c/.h`

## Tools in `Z:\windows-uebergabe\phase2\`

### Request a capture: `capture.py`

Capturing happens **on the host** (usbmon), not in the VM. A service on the host runs requests from `Z:\auftraege\`.

```powershell
cd Z:\windows-uebergabe\phase2
python capture.py start 25_ch1_pan_C_L 20     # waits until the capture is running
#   ... now perform the ONE action in the panel ...
python capture.py wait 25_ch1_pan_C_L         # waits until the end, prints the path
```

From your own script use `from capture import start, wait`.

- The file ends up in `Z:\windows-uebergabe\mitschnitte\NAME.pcapng`.
- Names may only contain `A-Z a-z 0-9 _ . + -`. An existing name is rejected.
- Windows sometimes sees new files on Z: only with a delay of a few seconds. So choose a generous duration (action + 15 s).
- If `start` reports "No answer from the host", the service on the host is not running. Then ask the user to start `bash ~/Documents/capture-service.sh` on the host.

### Decode: `tascam_decoder.py`

```powershell
python tascam_decoder.py ..\mitschnitte\NAME.pcapng          # all OUT messages except idle
python tascam_decoder.py ..\mitschnitte\NAME.pcapng --short  # per parameter (block, channel, tag) all values
python tascam_decoder.py ..\mitschnitte\NAME.pcapng --in     # additionally IN responses except meters
python tascam_decoder.py A.pcapng --diff B.pcapng            # only values that do not occur in B
```

**Self-test before the first experiment:**
`python tascam_decoder.py ..\mitschnitte\22_ch1_fader_-inf_+6dB.pcapng --short` must print the line `Block 4  Channel 1  Tag 0x81: 113 values, last 6`.
Then request a test capture (`python capture.py start test_vm 5`, `python capture.py wait test_vm`) and check that it can be decoded.

## What is already known (details in ERKENNTNISSE.md and protocol.md)

- Set: vendor request `0x40/0x1D/0/0`. Read and meters: `0xC0/0x1E/0/0`, 64 bytes.
- The payload consists of elements of tag, type and value. `61 02 <block>` and `62 02 <channel/bus>` apply to the following elements.
- **Fader confirmed:** block 04, channel 1–20, tag 0x81, int8 in dB: +6 … −96, −∞ = 0x81. Below −60 dB in a 4 dB grid.
- Suspected (block 04): 0x82 pan, 0x83 mute, 0x85 phase, 0x51–0x55 EQ (0x51 = band), 0x91–0x97 compressor; block 05 = AUX 1–4, block 02 = master?
- **Open question:** The tags 0xd1–0xd4 and 0x47–0x4a are sent at panel start directly after channel 20, without a new `61/62`. Do they belong to channel 20 or are they global (reverb, master)? Experiments 60/61/70 will clarify this.
- When opening, the panel writes its saved state completely into the device.
- The protocol is the same for firmware 1.02 and 2.00.

## Procedure per experiment

1. Take a screenshot and find the control in the panel. Note the initial value.
2. `start(NAME, DURATION)`, wait 3 s, **exactly one** change via pyautogui (click, drag, enter a value), wait 3 s, `wait(NAME)`.
3. Take a screenshot after the change and read the final value in the panel.
4. Decode (`--short`). Per parameter, capture with **at least two different target values** (for knobs minimum, center, maximum) so that value and conversion are unambiguous.
5. Enter it in `protocol.md` (table "Parameters", with evidence) and check it off in `capture-plan.md`, with a line in the notes table.
6. Reset the control to its initial value **without capturing**.

File names: `NN_area_parameter_from_to`, e.g. `25_ch1_pan_C_L`. Further captures for the same item get a suffix: `25b_…`.

**Order:** first 23–29 and 70 (channel strip and master, important for direct monitoring), then 80–83 (routing), then EQ 30–34, compressor 40–45, AUX 50–53 and reverb 60–61.

**Do not perform these yourself, ask the user instead:**
- 10/11: MODE button on the device, i.e. a physical intervention
- 90: external clock (the MODE LED then blinks)
- 91: coax format
- 92: sample rate in the Windows sound dialog (that is a Windows setting)
- 95/96: Save into the unit and loading a scene

**Beforehand:** Channel 1 is still at +6 dB. First set it to 0 dB without capturing.

## Forbidden without explicit approval by the user

- Firmware update or starting the updater, factory reset
- "Save into the unit", saving, loading or overwriting a scene
- Uninstalling or updating the driver
- **Sending own USB requests to the device.** Only capture, do not send.
- Changing Windows settings (updates, power, display, network, sound)
- Setting the clock source to an external source

If a click leads to an unexpected dialog (firmware, save, reset): **confirm nothing**, close it with Escape or "Cancel" and inform the user.
For physical interventions (device off/on, buttons, cables) ask the user and wait.

## Way of working

- The user writes German and expects answers in German.
- Report briefly in between which experiment is running. Only ask if something is blocking or is on the forbidden list.
- Always write results to `Z:\` immediately, not only at the end.
