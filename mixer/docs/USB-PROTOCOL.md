# TASCAM US-20x20: USB interface

This file describes how to control and read the mixer, routing, clock and meters of the US-20x20 over USB. It is meant for anyone who wants to write a driver or a control program.

It is based on captures of the Windows Settings Panel V4.00 with firmware 2.00 (as of 2026-12-21). Firmware 1.02 behaves the same at panel startup and for the fader. There is no official description. Anything that has not been measured is stated explicitly. The evidence for each parameter is in `protocol.md`.

**Contents**

1. [The essentials at a glance](#1-the-essentials-at-a-glance)
2. [The USB device](#2-the-usb-device)
3. [Sending and receiving messages](#3-sending-and-receiving-messages)
4. [Addressing](#4-addressing)
5. [Channel strip](#5-channel-strip)
6. [Stereo master](#6-stereo-master)
7. [AUX sends](#7-aux-sends)
8. [Reverb](#8-reverb)
9. [Output routing](#9-output-routing)
10. [Clock, sample rate and other device settings](#10-clock-sample-rate-and-other-device-settings)
11. [Save to the device](#11-save-to-the-device)
12. [Reading status and meters](#12-reading-status-and-meters)
13. [Behavior per mode](#13-behavior-per-mode)
14. [Notes for a driver](#14-notes-for-a-driver)
15. [Open questions](#15-open-questions)
16. [All tags at a glance](#16-all-tags-at-a-glance)

---

## 1. The essentials at a glance

- **Audio and MIDI** use standard USB classes (UAC2, MIDI 1.0).
- **The mixer** is controlled through vendor requests on endpoint 0: send with `0x1D`, read with `0x1E`.
- A message is a chain of small elements made of **tag, type and value**.
- **As far as is known today, mixer settings cannot be read back.** Readable are mode, clock, sample rate, firmware and meters. A program has to keep track of the mixer state itself.
- Changes take effect immediately. They become permanent with the command `a2 01`.

Example: fader of channel 20 to −10 dB.

```
61 02 04       62 02 14     81 02 f6
Channel strips Channel 20   Fader = −10
```

---

## 2. The USB device

| Property | Value |
|---|---|
| USB ID | `0644:8053` (TEAC Corp., "US-20x20") |
| USB version | 3.0, also works on USB 2.0 |
| Serial number | none ("no serial number") |

| Interface | Task | Endpoints |
|---|---|---|
| 0 | Audio control: Clock Source 1 and terminals, no mixer or volume units | EP 0 |
| 1 | Capture | `0x83` IN, isochronous |
| 2 | Playback | `0x07` OUT, isochronous; `0x85` IN, feedback |
| 3 | Audio control for MIDI | – |
| 4 | MIDI | `0x02` OUT, `0x81` IN |

**Audio formats** (capture and playback identical, 24 bit in 3 bytes):

| Altsetting | Channels | Note |
|---|---|---|
| 0 | – | stream off |
| 1 | 20 | only useful up to 96 kHz, the packet size is not enough for more |
| 2 | 12 | the Windows driver used this format in the measurements |

There is no separate vendor interface. The mixer commands go directly to the device through endpoint 0.

---

## 3. Sending and receiving messages

### Requests

| | Send | Read |
|---|---|---|
| `bmRequestType` | `0x40` | `0xC0` |
| `bRequest` | `0x1D` | `0x1E` |
| `wValue`, `wIndex` | 0, 0 | 0, 0 |
| Length | as long as the message, the panel sends at most 64 bytes | 64 bytes |

Reading takes two steps: first a query is sent with `0x1D`, then the reply is fetched with `0x1E`.

### Message structure

Each element starts with one byte **tag** (what) and one byte **type** (how long the value is).

| Type | Value | Example |
|---|---|---|
| `01` | none | `71 01` |
| `02` | 1 byte | `83 02 01` |
| `03` | 2 bytes, little endian | `72 03 41 01` = 321 |
| `04` | 4 bytes, little endian | `17 04 80 bb 00 00` = 48000 |
| `05` | Text: 1 byte length, then ASCII | `34 05 08 …` = "US-20x20" |

Multiple elements simply follow one another. There is no checksum or end marker.

> **Caution with type `01`:** it does not always mean "read". For routing (`41`, `42`, `43`) and for saving (`a2`) it triggers an action.

### Value formats

| Name | Meaning |
|---|---|
| **dB** | 1 signed byte, 1 step = 1 dB. `00` = 0 dB, `f6` = −10 dB, `06` = +6 dB. **`81` = −∞** |
| **u8** | 1 unsigned byte |
| **on/off** | `01` = on, `00` = off |

All examples below are bytes from real captures. Only the meter query `71 01` is omitted, which the panel puts in front of almost every message.

---

## 4. Addressing

Most commands start with an address made of **block** (`61`) and **number** (`62`). Numbers count from 1.

| Block | Meaning | Numbers |
|---|---|---|
| `01` | Outputs | 1–20 |
| `02` | Stereo master | 1 = L, 2 = R |
| `03` | Signals from the computer | 1–20 |
| `04` | Channel strips (inputs) | 1–20 |
| `05` | AUX buses | 1–4 |

| Channel strip | Input | Output with the same number |
|---|---|---|
| 1–2 | MIC/INST 1–2 | LINE OUT 1–2 |
| 3–8 | MIC/LINE 3–8 | LINE OUT 3–8 |
| 9–10 | LINE IN 9–10 | LINE OUT 9–10 |
| 11–12 | COAX L/R | COAX L/R |
| 13–20 | OPTICAL 1–8 | OPTICAL 1–8 |

**Global settings** such as reverb or clock have no address; their tag stands alone.

---

## 5. Channel strip

All commands start with `61 02 04 62 02 <channel>`.

### 5.1 Fader, pan, switches

| Parameter | Tag | Values | Initial value |
|---|---|---|---|
| Fader | `81` | dB, −96 … +6, `81` = −∞ | 0 dB |
| Pan | `82` | signed: −127 = hard left, 0 = center, +127 = hard right | 0 |
| Mute | `83` | on/off | off |
| Solo, only in the MIXER mode | `84` | on/off | off |
| Polarity | `85` | 1 = inverted, 0 = normal | 0 |

"Initial value" here and below is the value the panel wrote in the first capture.

- The panel knows 41 pan steps (L20 … C … R20) and sends step × 127 / 20, rounded.
- **Solo in AUDIO I/F** has no command. There the panel mutes all other channels (see section 14).

```
61 02 04 62 02 14 81 02 f6      Channel 20: fader −10 dB
61 02 04 62 02 01 82 02 81      Channel 1:  pan hard left
61 02 04 62 02 01 83 02 01      Channel 1:  mute on
61 02 04 62 02 01 84 02 01      Channel 1:  solo on (MIXER)
61 02 04 62 02 01 85 02 01      Channel 1:  polarity inverted
```

### 5.2 Equalizer

The EQ has four bands. The panel always sends **a whole band at once**:

`51 02 <band> 52 02 <gain> 53 02 <frequency> 54 02 <Q> 55 02 <on/off>`

| Parameter | Tag | Values |
|---|---|---|
| Band | `51` | 1 = LOW, 2 = LOW MID, 3 = HIGH MID, 4 = HIGH |
| Gain | `52` | dB + 12: `00` = −12 dB, `0c` = 0 dB, `18` = +12 dB |
| Frequency | `53` | index into the table below |
| Q | `54` | 0–6 = 0.25 / 0.5 / 1 / 2 / 4 / 8 / 16. Always `ff` for LOW and HIGH |
| EQ on/off | `55` | on/off, the same in all four bands |

| Band | Frequency index | Initial values |
|---|---|---|
| LOW | 0–31 (32 Hz – 1.6 kHz) | 0 dB, index 5 (80 Hz) |
| LOW MID | 0–63 (32 Hz – 18 kHz) | 0 dB, index 14 (300 Hz), Q 1 |
| HIGH MID | like LOW MID, not measured separately | 0 dB, index 27 (1.2 kHz), Q 1 |
| HIGH | from 32 (1.7 kHz), measured up to 59 (14 kHz) | 0 dB, index 47 (5 kHz) |

- **Low Cut (LCF)** has no tag of its own. It is on when the gain in the LOW band is `ff`.
- **Switching the EQ on:** the panel sends all four bands with `55 02 01`. While the EQ is off, it does not send changes at all.

```
61 02 04 62 02 01 51 02 02 52 02 0c 53 02 3f 54 02 02 55 02 01      Channel 1: LOW MID, 0 dB, 18 kHz, Q 1, EQ on
61 02 04 62 02 01 51 02 01 52 02 ff 53 02 05 54 02 ff 55 02 01      Channel 1: Low Cut on, 80 Hz
```

**Frequency table in Hz** (index = row + column)

| | +0 | +1 | +2 | +3 | +4 | +5 | +6 | +7 |
|---|---|---|---|---|---|---|---|---|
| **0** | 32 | 40 | 50 | 60 | 70 | 80 | 90 | 100 |
| **8** | 125 | 150 | 175 | 200 | 225 | 250 | 300 | 350 |
| **16** | 400 | 450 | 500 | 600 | 700 | 800 | 850 | 900 |
| **24** | 950 | 1000 | 1100 | 1200 | 1300 | 1400 | 1500 | 1600 |
| **32** | 1700 | 1800 | 1900 | 2000 | 2200 | 2400 | 2600 | 2800 |
| **40** | 3000 | 3200 | 3400 | 3600 | 3800 | 4000 | 4500 | 5000 |
| **48** | 5500 | 6000 | 6500 | 7000 | 7500 | 8000 | 9000 | 10000 |
| **56** | 11000 | 12000 | 13000 | 14000 | 15000 | 16000 | 17000 | 18000 |

### 5.3 Compressor and link

Here too the panel always sends the **whole block** `91` to `97`.

| Parameter | Tag | Values | Initial value |
|---|---|---|---|
| Threshold | `91` | dB, −32 (`e0`) … 0 | 0 dB |
| Ratio | `92` | ratio × 10, only the steps below | 1.0:1 |
| Attack | `93` | u8 in ms, 2 … 200 | 2 ms |
| Release | `94` | u8 in 10 ms, 1 … 100 (10 … 1000 ms) | 10 ms |
| Gain | `95` | u8 in dB, 0 … 20 | 0 dB |
| Link | `96` | 1 = not linked, 2 = left channel, 3 = right channel | 1 |
| Compressor on/off | `97` | on/off | off |

| Ratio | 1.0 | 1.1 | 1.3 | 1.5 | 1.7 | 2 | 2.5 | 3 | 3.5 | 4 | 5 | 6 | 8 | 16 | inf |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Byte (decimal) | 10 | 11 | 13 | 15 | 17 | 20 | 25 | 30 | 35 | 40 | 50 | 60 | 80 | 160 | 255 |

**Link** connects an odd channel with the following even one, e.g. 1 and 2. For this, the panel sends both compressor blocks in one message, the odd one with `96 02 02`, the even one with `96 02 03`.

```
61 02 04 62 02 01 91 02 00 92 02 0a 93 02 02 94 02 01 95 02 00 96 02 01 97 02 01      Channel 1: compressor on, initial values
```

---

## 6. Stereo master

Address: `61 02 02 62 02 01` for left, `62 02 02` for right. The panel always sets both sides to the same value.

| Parameter | Tag | Values | Initial value |
|---|---|---|---|
| Fader | `81` | dB up to +6, `81` = −∞ | −∞ |
| Mute | `83` | on/off | off |

```
61 02 02 62 02 01 81 02 06 61 02 02 62 02 02 81 02 06      Master to +6 dB
61 02 02 62 02 01 83 02 01 61 02 02 62 02 02 83 02 01      Master muted
```

---

## 7. AUX sends

An AUX command names first the source, then the target bus, then the setting, all in **one** message:

`<source> 41 01   61 02 05 62 02 <AUX 1–4> 42 01   44 02 <tap> 45 02 <level> 46 01`

| Purpose | Source | Tap `44` | Level `45` | Initial value |
|---|---|---|---|---|
| **AUX send** of a channel | `61 02 04 62 02 <channel>` | 1 = off, 2 = PRE, 3 = POST | dB up to +6, `81` = −∞ | off, −∞ |
| **AUX MASTER** of a bus | `61 02 02 62 02 01` | always 1 | dB | 0 dB |

Tap and level are always sent together. AUX 1 also feeds the reverb.

```
61 02 04 62 02 01 41 01 61 02 05 62 02 01 42 01 44 02 02 45 02 81 46 01      Channel 1 → AUX 1: PRE, −∞
61 02 04 62 02 01 41 01 61 02 05 62 02 01 42 01 44 02 01 45 02 06 46 01      Channel 1 → AUX 1: tap off, level +6 dB
61 02 02 62 02 01 41 01 61 02 05 62 02 02 42 01 44 02 01 45 02 f3 46 01      AUX MASTER 2: −13 dB
```

---

## 8. Reverb

Global settings without an address, in two groups. The panel sends each group completely.

**Sound:** `d1 02 <type> d2 02 <pre delay> d3 02 <time> d4 02 <diffusion> d5 01`

| Parameter | Tag | Values |
|---|---|---|
| Type | `d1` | 1 = HALL, 2 = ROOM, 3 = LIVE, 4 = STUDIO, 5 = PLATE |
| Pre Delay | `d2` | u8 in ms, up to 250 |
| Reverb Time | `d3` | u8 in 0.1 s, up to 100 (10 s) |
| Diffusion | `d4` | u8, up to 100 |
| Terminator | `d5` | no value, always at the end. Presumably the device applies the values with it |

**Return:** `47 02 <level> 48 02 <on/off>`

| Parameter | Tag | Values | Initial value |
|---|---|---|---|
| RETURN | `47` | dB, `81` = −∞ | −∞ |
| Reverb on/off | `48` | on/off | on |

When changing the type, the panel also sets the matching defaults:

| Type | Pre Delay | Time | Diffusion |
|---|---|---|---|
| HALL | 90 ms | 2.7 s | 20 |
| ROOM | 25 ms | 1.4 s | 60 |
| LIVE | 6 ms | 2.6 s | 50 |
| STUDIO | 60 ms | 0.4 s | 70 |
| PLATE | 42 ms | 2.7 s | 50 |

```
d1 02 02 d2 02 19 d3 02 0e d4 02 3c d5 01 47 02 81 48 02 01      ROOM with defaults, RETURN −∞, reverb on
47 02 ec 48 02 01                                                RETURN −20 dB, reverb on
```

---

## 9. Output routing

Each output gets exactly one source. Source and target are in **one** message:

`61 02 <source block> 62 02 <no.> 41 01   61 02 01 62 02 <output> 42 01 43 01`

| Source | Block | Numbers |
|---|---|---|
| Stereo master | `02` | 1 = L, 2 = R |
| Computer | `03` | 1–20 |
| AUX bus | `05` | 1–4 |

| Output | Jack |
|---|---|
| 1–10 | LINE OUT 1–10 (1/2 also PHONES) |
| 11, 12 | COAX L, R |
| 13–20 | OPTICAL 1–8 |

```
61 02 02 62 02 01 41 01 61 02 01 62 02 01 42 01 43 01      LINE OUT 1  ← Master L
61 02 05 62 02 01 41 01 61 02 01 62 02 01 42 01 43 01      LINE OUT 1  ← AUX 1
61 02 03 62 02 14 41 01 61 02 01 62 02 0a 42 01 43 01      LINE OUT 10 ← Computer 20
61 02 05 62 02 04 41 01 61 02 01 62 02 14 42 01 43 01      OPTICAL 8   ← AUX 4
```

**Default routing of the panel**

| Mode | Assignment |
|---|---|
| AUDIO I/F | output n ← computer n |
| MIXER | LINE OUT 1/2 and COAX L/R ← master L/R, all others in turn ← AUX 1–4 |

**Computer Out to Stereo BUS** (`49`, on/off, global) additionally mixes the computer signals onto the stereo master: odd channels left, even right. Initial value: on.

```
49 02 00      Computer Out to Stereo BUS off
```

---

## 10. Clock, sample rate and other device settings

All settings are global, i.e. without an address.

| Parameter | Tag | Type | Values |
|---|---|---|---|
| Clock source | `19` | `02` | 1 = INTERNAL, 2 = WORD, 3 = COAXIAL, 4 = OPTICAL |
| Range for OPTICAL | `87` | `02` | 0 = Auto or 44.1–96 kHz, 1 = 176.4/192 kHz |
| Internal Sample Rate, MIXER only | `17` | `04` | rate in Hz |
| Digital format at the COAX output | `86` | `02` | 1 = S/PDIF, 2 = AES/EBU |
| Mixer True Bypass | `4a` | `02` | on/off |

```
19 02 02                     Clock WORD
19 02 04 87 02 00            Clock OPTICAL, Auto or 44.1–96 kHz
17 04 80 bb 00 00            Internal Sample Rate 48 kHz
86 02 02                     COAX output AES/EBU
4a 02 01                     Mixer True Bypass on
```

If an external source has no signal, the device reports "not locked" (section 12).

### Sample rate in AUDIO I/F

Here `17` does not apply but the standard UAC2 request to Clock Source 1:

| `bmRequestType` | `bRequest` | `wValue` | `wIndex` | Data |
|---|---|---|---|---|
| `0x21` | `0x01` (CUR) | `0x0100` | `0x0100` | rate in Hz, 4 bytes, little endian |

The Windows driver sends it when playback starts. The Linux driver `snd-usb-audio` already supports this request.

---

## 11. Save to the device

```
a2 01      Save into the unit
```

With this, the device stores its **current** state. No settings are sent along, and no special reply comes back.

This has been verified for compressor and routing: both were still active after power-cycling, without any command from the computer. The previously saved state is overwritten without asking; the safety prompt only comes from the panel.

---

## 12. Reading status and meters

### Procedure

1. Send the query with `0x1D`.
2. Fetch the reply with `0x1E`, 64 bytes.

Every reply starts with `a1 03 01 00`, followed by elements as in section 3. Three things matter when parsing:

- The unused remainder is filled with zeros.
- Replies can **end in the middle of an element**. Everything before it is valid.
- If there is nothing new, only the header and zeros come back.

| Query | Purpose | How often the panel queries |
|---|---|---|
| `71 01` | Meters | about 40 times per second |
| `31 01 18 01 1a 01 1b 01 71 01 c1 01` | Status | once per second |
| `61 02 04 62 02 <channel> b1 01` | Compressor gain reduction of a channel | about 9 times per second |

### Status

| Tag | Type | Meaning |
|---|---|---|
| `c1` | `02` | Mode: 1 = AUDIO I/F, 2 = MIC PRE, 3 = MIXER |
| `18` | `04` | current sample rate in Hz |
| `1a` | `02` | active clock source, values as for `19` |
| `1b` | `02` | Clock: 1 = locked, 0 = not locked |
| `32` | `03` | firmware version × 100 (200 = 2.00) |
| `33` | `03` | build number (53 = "0053") |
| `34` | `05` | device name |
| `35`, `36` | `05` | date and time of the firmware build |
| `12` | `05` | firmware debug text, can be ignored |

`32` to `36` arrive after the first query with `31 01`.

Excerpt of a reply: 48 kHz, source INTERNAL, locked, AUDIO I/F.

```
18 04 80 bb 00 00 1a 02 01 1b 02 01 c1 02 01
```

### Meters and compressor gain reduction

| Tag | Type | Meaning |
|---|---|---|
| `72` | `03` | peak level of the preceding channel (block `04`) or master (block `02`) |
| `b2` | `03` | compressor gain factor for the queried channel |

Both values are **linear**, 32767 corresponds to 0 dB:

> **dB = 20 · log10(value / 32767)**

| Value | 32767 | 16092 | 8046 | 3204 | 321 | 32 |
|---|---|---|---|---|---|---|
| dB | 0 | −6.2 | −12.2 | −20.2 | −40.2 | −60.2 |

- A reply contains only some channels. The device delivers them in turn over several replies.
- The channel meter measures **after EQ and compressor, before fader and mute**.
- At rest, `b2` is 32765, i.e. 0 dB. A value of 8587 means 11.6 dB gain reduction.

Reply with the meters of channels 1 to 4, followed by zeros:

```
a1 03 01 00 61 02 04 62 02 01 72 03 05 00 61 02 04 62 02 02 72 03 00 00 61 02 04 62 02 03 72 03 00 00 61 02 04 62 02 04 72 03 00 00
```

---

## 13. Behavior per mode

The mode can only be changed with the MODE button on the device; no USB command for it is known. Order: AUDIO I/F → MIXER → MIC PRE → AUDIO I/F.

| | AUDIO I/F | MIXER | MIC PRE |
|---|---|---|---|
| Value in `c1` | 1 | 3 | 2 |
| Audio over USB | yes | no | no |
| Setting the sample rate | UAC2 request | tag `17` | not examined |
| Solo | emulate through mute | tag `84` | not examined |
| When switching to it, the panel writes | its computer routing | its mixer routing | nothing |

When power-cycling, the mode was retained in both attempts.

---

## 14. Notes for a driver

- **Keep the state yourself.** The mixer state cannot be read. That is why the panel writes its own state completely to the device at startup. A driver can do the same, but then overwrites the state loaded in the device.
- **Send blocks completely.** The panel always sends EQ band, compressor, AUX send and reverb as a whole. Whether the device also accepts individual values has not been tested.
- **Emulate solo in AUDIO I/F.** Mute all other channels and remember their previous mute states to restore them afterwards.
- **Monitor the mode.** The change is only reported when queried. Afterwards, resend the matching routing.
- **Capture comes after the compressor.** Its setting therefore also ends up in the USB capture (measured on channel 9).
- **Capture needs playback.** The device only delivers capture data while playback is also running. Details and kernel patches: `driver/docs/DRIVER.md`.
- **Save only on request.** Do not send `a2 01` after every change, because it overwrites the saved state.
- **Related device.** The US-16x08 uses the same requests and the same message format. `sound/usb/mixer_us16x08.c` in the Linux kernel is therefore a good template.

**At panel startup** the panel also sends `8a 02 01`. Its purpose is unclear; presumably it registers itself with it. Whether the device accepts commands without this message too has to be shown by the first Linux test.

---

## 15. Open questions

| Question | Status |
|---|---|
| Do the commands work from a program of our own? | **Yes**, verified on Linux with pyusb on 2026-12-22 (see section 17) |
| What does `8a 02 01` stand for? | unknown. **Not needed:** the device accepts queries and commands without this message too |
| Can mixer values be read back after all? | The panel never tries |
| Meter of the stereo master | Same conversion as the channels, measured in AUDIO I/F |
| Is the channel meter before or after the EQ? | **after the EQ** (HIGH MID +12 dB at 1 kHz raises the channel meter by 12 dB) |
| Does the device discard unsaved changes at power-off? | **Yes**. After power-cycling, the saved state applies again (section 17) |
| Internal Sample Rate above 48 kHz | The panel offers up to 192 kHz; 44.1 and 48 kHz have been measured |
| Loading a scene in the panel | not captured |
| 96 kHz on Windows | The driver still sent 48 kHz, cause unknown |

---

## 16. All tags at a glance

| Tag | Type | Meaning | Scope | Section |
|---|---|---|---|---|
| `12` | `05` | debug text (reply) | global | 12 |
| `17` | `04` | Internal Sample Rate | global | 10 |
| `18` | `01` / `04` | sample rate: query / reply | global | 12 |
| `19` | `02` | clock source | global | 10 |
| `1a` | `01` / `02` | active clock source: query / reply | global | 12 |
| `1b` | `01` / `02` | clock locked: query / reply | global | 12 |
| `31` | `01` | query device info | global | 12 |
| `32`–`36` | `03`, `05` | version, build, name, date, time (reply) | global | 12 |
| `41` | `01` | set source | routing, AUX | 7, 9 |
| `42` | `01` | set target | routing, AUX | 7, 9 |
| `43` | `01` | terminator of the routing message | routing | 9 |
| `44` | `02` | AUX tap | AUX | 7 |
| `45` | `02` | AUX level | AUX | 7 |
| `46` | `01` | terminator of the AUX message | AUX | 7 |
| `47` | `02` | Reverb RETURN | global | 8 |
| `48` | `02` | reverb on/off | global | 8 |
| `49` | `02` | Computer Out to Stereo BUS | global | 9 |
| `4a` | `02` | Mixer True Bypass | global | 10 |
| `51`–`55` | `02` | EQ: band, gain, frequency, Q, on/off | channel | 5.2 |
| `61` | `02` | block | address | 4 |
| `62` | `02` | number | address | 4 |
| `71` | `01` | query meters | global | 12 |
| `72` | `03` | meter value (reply) | channel, master | 12 |
| `81` | `02` | fader | channel, master | 5.1, 6 |
| `82` | `02` | pan | channel | 5.1 |
| `83` | `02` | mute | channel, master | 5.1, 6 |
| `84` | `02` | solo, MIXER only | channel | 5.1 |
| `85` | `02` | polarity | channel | 5.1 |
| `86` | `02` | COAX output format | global | 10 |
| `87` | `02` | range for clock OPTICAL | global | 10 |
| `8a` | `02` | unknown, only at panel startup | global | 14 |
| `91`–`95` | `02` | compressor: threshold, ratio, attack, release, gain | channel | 5.3 |
| `96` | `02` | link | channel | 5.3 |
| `97` | `02` | compressor on/off | channel | 5.3 |
| `a1` | `03` | header of every reply | – | 12 |
| `a2` | `01` | Save into the unit | global | 11 |
| `b1` | `01` | query compressor gain reduction | channel | 12 |
| `b2` | `03` | compressor gain reduction (reply) | channel | 12 |
| `c1` | `01` / `02` | mode: query / reply | global | 12 |
| `d1`–`d4` | `02` | reverb: type, pre delay, time, diffusion | global | 8 |
| `d5` | `01` | terminator of the reverb message | global | 8 |

---

## 17. Measurements on Linux (2026-12-22)

**Setup:**
- Mode AUDIO I/F, 48 kHz, firmware 2.00.
- Cable LINE OUT 3 → LINE IN 9.
- Test tone 1 kHz at −12 dBFS through ALSA on computer 3.
- Sent with `us20x20/transport.py`, measured through the meters of channel 9 and master L/R.
- Procedure: `tools/probe_all.py`. In the last run, 53 of 54 steps matched the expectation. The exception was a wrong expectation: direct signal and reverb partly cancel each other at 1 kHz. The expectation has since been corrected.

**Replies:**
- Replies come from a **queue**. A read returns the oldest replies, often still those to an earlier query.
- An element that no longer fits into the 64 bytes arrives complete in the next read.
- After a terminator `00 00` there can be leftovers of older replies. They are not valid.
- One query `71 01` returns a full cycle of 20 channels and master L/R in two replies.
- `8a 02 01` is not needed.

**Channel strip:**

| Parameter | Result |
|---|---|
| Channel 9 at fader 0 dB and pan C | Master −15.2 dB per side: the pan center lowers by 3 dB |
| Fader −10 dB | Master −10 dB, channel meter unchanged (the meter is before the fader) |
| Pan L20 / R20 | full side −12.2 dB, opposite side −76 dB at L20, −53 dB at R20 |
| Mute | Master −∞, **the PRE AUX sends are muted too** |
| Polarity | The peak level stays unchanged |
| EQ HIGH MID or LOW MID +12 dB at 1 kHz, Q 1 | +12.0 dB; −12 dB gives −12.0 dB |
| EQ HIGH +12 dB at 1.7 kHz (shelf) | +6.8 dB at 1 kHz |
| Low Cut at 1.6 kHz | −8.8 dB at 1 kHz |
| EQ off (`55 02 00`) | The band values have no effect |
| Compressor gain +6, ratio 1:1 | +6.0 dB |
| Compressor −20 dB, 4:1 | −17.9 dB (calculated −18 dB) |

**Master:** fader −10 dB gives −10 dB. Mute sets both sides to −∞.

**Computer Out to Stereo BUS:** computer 3 arrives at −12.0 dB on master L only, i.e. odd channels go left.

**AUX and reverb:**
- **AUX 1 → reverb → RETURN → master** works. AUX send, AUX MASTER and RETURN each act accurately to the dB.
- With RETURN off (`48 02 00`) the master stays silent.
- With STUDIO, the reverb on the left is about 10 dB higher than on the right.
- POST depends on the fader: at fader −∞ nothing arrives.
- AUX 2–4 do not feed the reverb.
- The AUX outputs 2–4 have not been measured. An output assigned to an AUX bus would create a feedback loop with the cable.

**Routing:** LINE OUT 3 ← computer 4 silences channel 9, ← computer 3 restores it.

**Mixer True Bypass on:**
- The compressor of channel 9 (−32 dB, ∞:1) no longer had an effect; channel 9 showed −12.2 dB.
- The master still showed −15.2 dB.
- When switched off, the compressor took effect again.

**Sent without measurement:** COAX format and clock INTERNAL. The device stayed locked.

**Unsaved changes are lost at power-off.**
- Compressor of channel 9 set to −32 dB and ∞:1 without sending `a2 01`: channel 9 showed −31.9 dB.
- After power-cycling, without any command: −12.2 dB again.
- So the device loads the saved state at startup. An app has to write its state again after every power-on or save it deliberately.
