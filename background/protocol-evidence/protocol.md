# TASCAM US-20x20 – USB protocol of the Settings Panel

This file holds the results of the captures (see `capture-plan.md`). Every line should be backed by evidence, naming the capture.
The readable reference version is `USB-PROTOCOL.md`.

## General

| Question | Result | Evidence |
|---|---|---|
| Transport (EP0 vendor control or MIDI SysEx?) | **EP0 vendor control**. No traffic on MIDI (EP 0x02/0x81) | init-2127 (host, usbmon4) |
| Request for setting (bmRequestType/bRequest/wValue/wIndex) | **0x40 / 0x1D / 0 / 0**, as on the US-16x08. wLength variable (2–64) | init-2127 (host, usbmon4) |
| Meter query | **0xC0 / 0x1E / 0 / 0, wLength 64**, as on the US-16x08. The panel polls alternately with `71 01` via 0x1D, about 40 times per second | init-2127 (host, usbmon4) |
| How does the panel read the state at startup? | Read commands via 0x1D (elements with type `01`), replies via 0x1E. Then the panel writes the complete mixer state channel by channel via 0x1D, see section "Panel startup" | init-2127, fw102/01 |
| Does the device report a mode change? | **Yes, via tag 0xc1** in the reply to the once-per-second status query (`c1 01`): **1 = AUDIO I/F, 2 = MIC PRE, 3 = MIXER**. So the panel notices the change with up to about 1 s delay. Order of the button: AUDIO I/F → MIXER → MIC PRE → AUDIO I/F. When switching to MIXER and to AUDIO I/F the panel writes the complete routing of the new mode, for MIC PRE nothing | 10_11 (4 runs, FW 2.00) |
| Save into the unit | **global `a2 01`**, one single message, no special reply from the device | 95 |

## Message structure

Preliminary, derived from the init capture `~/tascam-data/init-erstinstallation-2026-12-21-2127.pcapng` (host, usbmon4, address 3).
Content: t = 0–60 s Windows class driver, from about 400 s installation of the TASCAM driver V4.00 (audio streams only, no vendor traffic), from t = 742 s Settings Panel open, until 781 s.

**The payload is a sequence of elements `tag, type, value`:**

| Type | Value |
|---|---|
| `01` | no value. In OUT this is a read request, e.g. `31 01 18 01 1a 01 …` |
| `02` | 1 byte |
| `03` | 2 bytes, little endian |
| `04` | 4 bytes, little endian, e.g. `18 04 80 bb 00 00` = 48000 (sample rate) |
| `05` | text: length byte, then ASCII |

- **Addressing as on the US-16x08:** `61 02 <block>` and `62 02 <channel>`, then the parameter elements. The channel runs 0x01–0x14 (1–20).
  Blocks seen so far: `01`–`05`, details in section "Panel startup". `04` are channel strips 1–20.
- **Parameter IDs:** 0x81 = fader is **confirmed** (fw102/20). 0x82 = pan, 0x83 = mute, 0x85 = phase as on the US-16x08 are assumed and to be confirmed with captures 25–28.
- **`71 01`** precedes almost every OUT message and is sent on its own 1502 times. Presumably this is the meter or status query whose reply is then fetched via 0x1E.
- **IN reply (0x1E):** always starts with `a1 03 01 00`, followed by elements. Meter: `61 02 04 62 02 <channel> 72 03 <u16>`.
- **Device info** (arrives in the IN replies shortly after the first read request `31 01 18 01 1a 01 1b 01 c1 01 …`, presumably in response to `31`):
  `32 03 0x0066` (= 102), `33 03 0x0033` (= 51), `34` "US-20x20", `35` "Nov 13 2015", `36` "13:36:03".
  Firmware version 1.02 with build date, confirmed in the panel.
- **Tag `12 05`:** The device delivers its own debug output as text, e.g. `..\src\device\usbaudio.c:3205:cmd=0x8a, type=0x2, data=0x1, size=0x1` and `ERROR` lines.
  They contain internal command numbers and types that can help with decoding.

## Panel startup (firmware 1.02, capture `mitschnitte/fw102/01_start_panel_oeffnen.pcapng`)

The panel opened at t = 0.24 s. Startup comprises 121 OUT messages until t = 3.6 s, then idle follows.
For comparison, idle (`fw102/00_leerlauf.pcapng`): about 44/s `71 01` (meter) and 1/s `31 01 18 01 1a 01 1b 01 71 01 c1 01` (status, device info, sample rate).

1. **Global elements:** `19 02 01` and `8a 02 01`. The device's debug output names `cmd=0x8a, type=0x2, data=0x1`. Presumably the panel registers itself with this; open.
2. **Writing routing** (corrected after 80–83; earlier interpreted here as "reading" because the elements have type 01):
   - Outputs 1–20: `61=03 62=<n> 41? 61=01 62=<n> 42? 43?`, i.e. output n ← COMPUTER n. The block is started twice
   - AUX sends: `61=04 62=<channel> 41? 61=05 62=<AUX> 42? 44=01 45=81 46?` for each channel 1–20 and AUX 1–4
   - the same with source `61=02 62=01` and `45=00` for AUX 1–4, presumably the AUX MASTER (start value 0 dB), see 53
   - Only the global tags 0x18, 0x1a, 0x1b, 0x31, 0xc1 are really read. `d5?` follows directly after the reverb values and is presumably not a read either, see 61
3. **Writing:** The panel then writes the complete mixer state into the device. All 20 channels have the same values.

| Block | Tag | Value written | Assumption (to be confirmed) |
|---|---|---|---|
| 04 (channel strip 1–20) | 0x81 | 0 | **Fader, confirmed by 20:** 0 = 0 dB |
| 04 | 0x82, 0x83, 0x85 | 0 | Pan, mute, phase (as on the US-16x08) |
| 04 | 0x51 | 1, 2, 3, 4 | **EQ band selection**, followed by the band's values |
| 04 | 0x52 | 0x0c (12) | EQ gain, 12 = 0 dB at ±12 dB? |
| 04 | 0x53 | 0x05 / 0x0e / 0x1b / 0x2f per band | EQ frequency (index into a table) |
| 04 | 0x54 | 0xff for band 1/4, 0x02 for band 2/3 | EQ Q (0xff = shelf without Q) |
| 04 | 0x55 | 0 | EQ on/off per band? |
| 04 | 0x91–0x97 | 0, 0x0a, 2, 1, 0, 1, 0 | Compressor (on/off, threshold, ratio, attack, release, gain, …) |
| 05 (1–4) | 0x44 / 0x45 | 1 / 0x81, about 20 times per bus | AUX 1–4: sends per source channel? |
| 02 (1–2) | 0x81 / 0x83 | 0x81 / 0 | Stereo master L/R? 0x81 = −∞ (confirmed in 21 for the channel fader), which matches the factory setting "master at −∞" |
| global | 0x47–0x4a | 0x81, 1, 1, 0 | **resolved:** reverb RETURN, reverb on, Computer Out to Stereo BUS, Mixer True Bypass (60, 60b, 84, 93). Not tied to channel 20 |
| global | 0xd1–0xd4 | 1, 0x5a, 0x1b, 0x14 | **resolved:** reverb type, PRE DELAY, REVERB TIME, DIFFUSION (61, 61b–61g) |

**Consequence for Linux:** When opening, the panel overwrites the device state with its own. A Linux driver therefore does not need to take the panel into account, and conversely the device state after every panel startup is that of the panel.

## Firmware comparison 1.02 ↔ 2.00 (captures `fw102/01` and `fw200/01_start_panel_oeffnen.pcapng`)

- **Version report:** tag 0x32 = version × 100 (1.02 → 102, 2.00 → 200 = 0x00c8). Tag 0x33 = build number (0051 or **0053**; the panel shows "2.00 0053").
  Build date 1.02: "Nov 13 2015 13:36:03", 2.00: "Aug 30 2016 08:37:07".
- **Panel startup identical in content:** the same read and write elements in the same order.
  The panel reads every channel twice. In 2.00 one read request was missing once (channels 18–20 in the first pass), presumably due to timing, not the firmware.
  Only difference in writing: fader channel 1 = 0xf6, because it was at −10 dB after capture 20. This confirms: **at startup the panel writes its own stored state.**
- **Idle:** unchanged, about 44/s `71 01` and 1/s the status query.
- **Result: the protocol is the same for both firmware versions.** A Linux driver does not need to distinguish them.

## Parameters

| Parameter | Channel/bus encoding | ID | Value range / conversion | Evidence |
|---|---|---|---|---|
| Fader | Block `61 02 04`, channel `62 02 01`–`14` | **0x81**, type 02 | **int8, 1 step = 1 dB**: 0x00 = 0 dB, 0xff = −1 dB, 0xf6 = −10 dB. **−∞ = 0x81 (−127), confirmed.** **Range −96 … +6 dB (0xa0 … 0x06), confirmed.** Below about −60 dB the panel snaps in 4 dB steps (−96, −92, −88, … −60), above that in 1 dB steps. The step below −96 is −∞. When dragging, the panel sends the intermediate values individually, with gaps on fast movement. Same on firmware 1.02 and 2.00. **Channel number = 1-based, confirmed** for 1, 2 (0x02) and 20 (0x14). Double-click in the panel = 0 dB | fw102/20, 21, 22, 23, 24 (FW 2.00) |
| Pan | Block `61 02 04`, channel `62 02 01`–`14` | **0x82**, type 02 | **int8, confirmed:** C = 0, L20 = −127 (0x81), R20 = +127 (0x7f). The panel has 41 steps, value = rounded (step × 127/20): 6, 13, 19, 25, 32, 38, 44, 51, 57, … 121, 127. Left negative, right positive. Double-click in the panel = center | 25, 25b, 26 (FW 2.00) |
| Mute | Block `61 02 04`, channel `62 02 01`–`14` | **0x83**, type 02 | **confirmed:** 1 = muted, 0 = open | 27, 27b (FW 2.00) |
| Phase | Block `61 02 04`, channel `62 02 01`–`14` | **0x85**, type 02 | **confirmed:** 1 = inverted. 0 = normal (start value at panel startup, see 01) | 28c, fw200/01 (FW 2.00) |
| Solo in mode MIXER | Block `61 02 04`, channel `62 02 01`–`14` | **0x84**, type 02 | **confirmed** (channel 1): 1 = on, 0 = off. Unlike in mode AUDIO I/F only this one message goes to the solo channel; the other channels are not muted. On the first switch to MIXER the panel sent 0x84 = 0 to all 20 channels, on the three further ones not anymore | 12, 12b, 10_11 (FW 2.00) |
| Internal Sample Rate (mode MIXER) | global: `17 04 <Hz, u32 LE>` | **0x17**, type 04 | **confirmed** for 44100 and 48000; status 0x18 follows within about 1 s. The panel also offers 88.2 / 96 / 176.4 / 192 kHz (not measured). In AUDIO I/F the field is locked; there the UAC2 request applies (see sample rate) | 13, 13b, 10_11 (FW 2.00) |
| Solo | – | **no dedicated command** (mode AUDIO I/F) | **confirmed:** SOLO channel 1 on → the panel sends 0x83 = 1 (mute) to channels 2–20, SOLO off → 0x83 = 0 to the same channels. Nothing goes to the solo channel itself. So a Linux driver must emulate solo via mute itself and remember the previous mutes. In mode MIXER, by contrast, there is 0x84, see there | 28, 28b (FW 2.00) |
| Link | Block `61 02 04`, channel `62 02 01`–`14` | **0x96**, type 02 | **confirmed:** 1 = not linked, 2 = left (odd) channel, 3 = right (even) channel of a pair. The panel sends the whole compressor block 0x91–0x97 for both channels. Whether the device also accepts 0x96 alone is open. Checked with equal initial values on both channels; whether fader, EQ etc. are also aligned when values differ was not shown by this capture | 29, 29b (FW 2.00) |
| EQ on/off | Block `61 02 04`, channel `62 02 01`–`14`, band `51 02 01`–`04` | **0x55**, type 02 | **confirmed:** 1 = on, 0 = off (start value). The panel sends all 4 bands completely (0x51–0x55), each with the same 0x55 | 30 (FW 2.00) |
| Query for the selected channel | Block `61 02 04`, channel `62 02 <channel>` | **`b1 01`** | about 9 times per second while a channel is selected via its name button. The device replies with **tag 0xb2** (type 03, u16) for this channel, as on the US-16x08 (there compressor gain reduction GR). **Conversion confirmed:** linear gain factor, reduction in dB = 20·log10(value / 32767), at rest 32765 = 0 dB. Measured on channel 9 with threshold −32, ratio inf:1: 17166 / 8587 / 4302 / 2156 = −5.6 / −11.6 / −17.6 / −23.6 dB at −26 / −20 / −14 / −8 dBFS | 30, 40, 97d (FW 2.00) |
| EQ gain/freq/Q per band | Block `61 02 04`, channel `62 02 <channel>`, then always the whole band: `51 02 <band> 52 02 <gain> 53 02 <freq> 54 02 <Q> 55 02 <on>` | **0x51** band, **0x52** gain, **0x53** frequency, **0x54** Q | **confirmed.** Band 1 = LOW, 2 = LOW MID, 3 = HIGH MID, 4 = HIGH (3 measured via gain, 4 via frequency). Gain = dB + 12 (0 = −12 dB, 12 = 0 dB, 24 = +12 dB). Frequency = index 0–63 into the table below; LOW uses 0–31, HIGH from 32 (measured up to 59), LOW MID 0–63. Q = index 0–6: 0.25 / 0.5 / 1 / 2 / 4 / 8 / 16, i.e. 2^(x−2); the comment in `mixer_us16x08.c` states the opposite direction. For LOW and HIGH always 0xff. **With the EQ switched off the panel does not send changes**, only all bands when switching on | 31, 31b, 31c, 32b–32d, 33, 34 (FW 2.00) |
| EQ LCF (low cut) | like EQ, band 1 | **0x52** = 0xff | **confirmed:** no dedicated tag. LCF on = gain of band LOW set to 0xff, frequency stays | 35 (FW 2.00) |
| Compressor | Block `61 02 04`, channel `62 02 <channel>`, then always the whole block `91 … 97` | **0x91** threshold, **0x92** ratio, **0x93** attack, **0x94** release, **0x95** gain, **0x96** link (see there), **0x97** on/off | **confirmed.** Threshold int8 in dB, −32 (0xe0) … 0. Ratio = ratio × 10: 10, 11, 13, 15, 17, 20, 25, 30, 35, 40, 50, 60, 80, 160, 255 (= inf:1). Attack u8 in ms, 2 … 200. Release u8 in 10 ms, 1 … 100 (= 10 … 1000 ms). Gain u8 in dB, 0 … 20. 0x97: 1 = on, 0 = off | 40, 41, 42, 43, 44, 45 (FW 2.00) |
| AUX 1–4 send and pre/post | **one** message: source `61 02 04 62 02 <channel> 41 01`, destination `61 02 05 62 02 <AUX 1–4> 42 01`, then `44 02 <mode> 45 02 <level> 46 01` | **0x44** mode, **0x45** level | **confirmed:** mode 1 = off (PRE and POST unlit), 2 = PRE, 3 = POST. Level int8 in dB up to +6, −∞ = 0x81. Mode and level are always sent together. Measured: channel 1, AUX 1 and 4 | 50, 51, 51b, 52 (FW 2.00) |
| AUX MASTER | like AUX send, but source `61 02 02 62 02 01 41 01` | **0x44** = 1, **0x45** level | **confirmed** for AUX 2: int8 in dB (0 … −13 measured), 0x44 stays 1 | 53 (FW 2.00) |
| Reverb on/off and RETURN | global, without `61/62`: `47 02 <level> 48 02 <on>` | **0x47** RETURN, **0x48** on/off | **confirmed:** 0x47 int8 in dB, −∞ = 0x81; 0x48 1 = on, 0 = off. Both are always sent together | 60, 60b (FW 2.00) |
| Reverb type and parameters | global: `d1 02 … d2 02 … d3 02 … d4 02 … d5 01` | **0xd1** type, **0xd2** PRE DELAY, **0xd3** REVERB TIME, **0xd4** DIFFUSION | **confirmed:** type 1 = HALL, 2 = ROOM, 3 = LIVE, 4 = STUDIO, 5 = PLATE. PRE DELAY u8 in ms (max. 0xfa = 250). REVERB TIME u8 in 0.1 s (max. 0x64 = 10 s). DIFFUSION u8, max. 100. Always all four values plus `d5 01`, which presumably triggers the takeover. On a type change 0x47/0x48 follow. Defaults per type (ms / 0.1 s / diffusion): HALL 90/27/20, ROOM 25/14/60, LIVE 6/26/50, STUDIO 60/4/70, PLATE 42/27/50 | 61, 61b–61g (FW 2.00) |
| Stereo master fader | Block `61 02 02`, `62 02 01` = L, `62 02 02` = R | **0x81**, type 02 | **confirmed:** int8 in dB as for the channel fader, up to +6 (0x06), −∞ = 0x81. The panel always sends L and R with the same value | 70 (FW 2.00) |
| Stereo master mute | like master fader | **0x83**, type 02 | **confirmed:** 1 = muted, on L and R. 0 = open (start value, see 01) | 70b, fw200/01 (FW 2.00) |
| Output routing | Source: `61 02 <source block> 62 02 <no> 41 01`, then destination: `61 02 01 62 02 <output> 42 01 43 01`, all in **one** message | **0x41** (source), **0x42/0x43** (destination), all type 01 | **confirmed, same scheme as `route_msg` in the US-16x08.** Source block 0x02 = MASTER (1 = L, 2 = R), 0x05 = AUX (1–4), 0x03 = COMPUTER (1–20). Output 1–10 = LINE OUT 1–10, 11/12 = COAX L/R, 13–20 = OPT 1–8. Measured: output 1, 10, 20; source MASTER L, AUX 1, AUX 4, COMPUTER 20. Note: type 01 here does **not** mean "read" | 80, 81, 82, 83 (FW 2.00) |
| Computer Out to Stereo BUS | global, without `61/62` | **0x49**, type 02 | **confirmed:** 1 = on, 0 = off | 84, 84b (FW 2.00) |
| Mixer True Bypass | global, without `61/62` | **0x4a**, type 02 | **confirmed:** 1 = on, 0 = off (page INTERFACE) | 93, 93b (FW 2.00) |
| Clock source | global: `19 02 <source>`, for OPTICAL additionally `87 02 <kind>` | **0x19**, **0x87** | **confirmed:** 0x19: 1 = INTERNAL, 2 = WORD, 3 = COAXIAL, 4 = OPTICAL. 0x87: 0 = "TASCAM Auto Mode" and "44.1–96 kHz" (no difference in the command), 1 = "176.4/192 kHz" | 90, 90b–90f (FW 2.00) |
| Clock status (read only) | reply to the status query | **0x1a**, **0x1b**, **0x18** | 0x1a = active source (as 0x19), 0x1b: 1 = locked, 0 = "Unlocked" (panel display for WORD without signal; also 0 for COAXIAL and OPTICAL without signal), 0x18 = sample rate in Hz (u32). Measured for all four sources. **Note:** `tascam_decoder.py --in` discards most status replies because their 64 bytes end in the middle of an element; with tshark (`usb.control.Response contains 18:04`) they are complete | 90, 90b–90f (FW 2.00) |
| Sample rate (AUDIO I/F) | **no vendor command**, but UAC2 standard: `bmRequestType 0x21, bRequest 0x01 (CUR), wValue 0x0100, wIndex 0x0100` (Clock Source 1), 4 bytes | u32 LE in Hz | **confirmed** for 44100 and 48000: when playback starts, the driver first sends 44100, then 48000, each followed by SET_INTERFACE. Merely changing the setting in the Windows dialog sends nothing. **Open:** despite the Windows format 96 kHz, only 48000 went to the device even during playback; cause unknown | 92, 92b–92d (FW 2.00) |
| Channel meter (read only) | Reply: block `61 02 04`, channel `62 02 <channel>`, then `72 03 <u16 LE>` | **0x72** | **confirmed** on channel 9: linear peak value, dBFS = 20·log10(value / 32767). Linear from −60 to −6 dBFS, constantly 0.2 dB below the output level (analog loop LINE OUT 3 → LINE IN 9). The tap is **before the fader** (fader at −∞ changes nothing) and **after the compressor**. USB recording channel 9 is also after the compressor (98c). Position relative to the EQ and the master meters (block 02) not measured | 97, 97b–97d (FW 2.00) |
| Coax format | global, without `61/62` | **0x86**, type 02 | **confirmed:** 1 = S/PDIF, 2 = AES/EBU | 91, 91b (FW 2.00) |
| Save into the unit | global, without `61/62`: `a2 01` | **0xa2**, type 01 | **confirmed:** exactly one message without a value; no settings are transferred before or after. So the device stores its own current state. Note: type 01 here does **not** mean "read". **Stored values survive power off and on, confirmed** for compressor channel 9 (threshold −32, inf:1) and routing (LINE OUT 3 ← COMPUTER 1), measured on the tone without panel and without vendor requests: −31.85 dBFS before and after the restart, without an effective compressor −12.2 dBFS. Not checked: whether the device discards unsaved changes at power off | 95, 95b, 98–98g (FW 2.00, MIXER and AUDIO I/F) |
| Closing the panel | – | **no command** | The queries simply stop | 02 (FW 2.00) |

### EQ frequency table (tag 0x53, Hz)

Read off the panel, one display and one sent value per index. Evidence: 32c (0–63), 31c (0–31), 34 (32–59).

| Index | +0 | +1 | +2 | +3 | +4 | +5 | +6 | +7 |
|---|---|---|---|---|---|---|---|---|
| 0 | 32 | 40 | 50 | 60 | 70 | 80 | 90 | 100 |
| 8 | 125 | 150 | 175 | 200 | 225 | 250 | 300 | 350 |
| 16 | 400 | 450 | 500 | 600 | 700 | 800 | 850 | 900 |
| 24 | 950 | 1000 | 1100 | 1200 | 1300 | 1400 | 1500 | 1600 |
| 32 | 1700 | 1800 | 1900 | 2000 | 2200 | 2400 | 2600 | 2800 |
| 40 | 3000 | 3200 | 3400 | 3600 | 3800 | 4000 | 4500 | 5000 |
| 48 | 5500 | 6000 | 6500 | 7000 | 7500 | 8000 | 9000 | 10000 |
| 56 | 11000 | 12000 | 13000 | 14000 | 15000 | 16000 | 17000 | 18000 |
