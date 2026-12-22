# TASCAM US-20x20 – expected behavior according to the manufacturer

Sources:

- Reference Manual (English, Rev. C): https://www.teac.com/downloads/products/tascam/us-20x20/E_US-20x20_RM_vC.pdf
  (Rev. B: `…/E_US-20x20_RM_vB.pdf`, Japanese: `…/J_US-20x20_RM_vB.pdf`)
- Owner's Manual (multilingual): https://www.deep-sound.ru/upload/iblock/b2e/us_20x20_om_multi.pdf
- Review by Sound On Sound (08/2016): https://www.soundonsound.com/reviews/tascam-us20x20
- Product page: https://www.tascam.com/us/product/us-20x20 (the device is discontinued according to tascam.jp)

Page numbers refer to the Reference Manual (RM). Anything missing here is not in the manual.

## General

- "Supports USB Audio Class 2.0" (RM p. 3). The device is class compliant; iOS is supported as well.
- The Settings Panel software exists only for Windows and Mac. It is the only intended way to control the mixer, routing and clock source.
- Device memory: with "SceneMemory → Save into the unit" the settings of the Settings Panel are stored in the device (RM p. 25/27). In addition, the panel has 10 scene memories.
  **For Linux this means:** the device works with the settings last saved under Windows/Mac.
- PHONES 1 and PHONES 2 always output the same signal as LINE OUT 1 and LINE OUT 2 (RM p. 23, OM p. 6).
- Volumes: the "LINE OUT 1–2" knob controls only LINE OUT 1–2; the PHONES 1/2 knobs control the headphones.
  From the factory, LINE OUT 1–2 is at minimum.

## Modes (MODE button, RM ch. 7, p. 28 f.)

Switching is done with the MODE button on the front. The LED shows the active mode. When switching, the device does **not** re-enumerate on USB (measured).

### MIC PRE – standalone microphone preamp

The routing is fixed and works without a computer:

| Input | Output |
|---|---|
| MIC/INST IN1 … MIC/LINE IN8 | LINE OUT 1 … 8 (so PHONES = IN1/IN2 as well) |
| IN1–8 (44.1/48 kHz), IN1–4 (88.2/96 kHz), IN1–2 (176.4/192 kHz) | OPTICAL OUT |
| IN1–2 | COAXIAL OUT, LINE OUT 9–10 |

- Levels are set with the gain knobs.
- The MIXER and OUTPUT SETTING pages are locked.
- With the AUTO POWER SAVE switch the device goes into standby after 30 min without a signal above −60 dBFS.
- **Measured on 2026-12-19:** the USB streams keep running, but recording is 0 everywhere and playback is inaudible. The microphone can be heard at PHONES. This is **expected behavior**.

### AUDIO I/F – audio interface

- The sample rate is set by the computer or the DAW (default 44.1 kHz). "Internal Sample Rate" cannot be set in this mode.
- **Factory setting of the output routing** (RM p. 23):

| Output | Source (USB playback channel) |
|---|---|
| LINE OUT 1–10 | COMPUTER 1–10 |
| COAX L/R | COMPUTER 11–12 |
| OPT 1–8 (ADAT) | COMPUTER 13–20 |

  In the Settings Panel, each output can instead be assigned MASTER L/R or AUX 1–4 from the DSP mixer.
- The DSP mixer (4-band EQ and compressor per channel, reverb, AUX 1–4) is "usable in interface and mixer modes" and serves low-latency monitoring.
  From the factory, all channel faders and the STEREO MASTER are at −∞. **So without the panel there is no direct monitoring.** Monitoring of the inputs has to go through the computer.
- The USB input channels are not listed as a table in the manual. Presumably they mirror the outputs:
  1–8 = MIC IN1–8, 9–10 = LINE IN 9–10 (rear), 11–12 = COAXIAL, 13–20 = OPTICAL.
  This matches the measurement: channel 1 carries the microphone, 2–10 are analog noise, 11–20 are exactly 0 (nothing connected digitally).

### MIXER – standalone digital mixer

- The only outputs are MASTER L/R, AUX 1–4 and SOLO L/R, but **no COMPUTER bus** (RM p. 22).
  Factory setting: LINE OUT 1/2 = MASTER L/R, LINE OUT 3–6 and 7–10 = AUX 1–4, COAX = MASTER, OPT 1–4 = AUX 1–4.
- The sample rate is set via the operating system or the DAW (default 44.1 kHz). "Internal Sample Rate" can be set in the panel.
- The manual does not say whether the computer receives inputs or can feed playback in this mode.
  **Measured on 2026-12-19:** the USB streams run, but recording is 0 everywhere and playback is not audible. The microphone is present at PHONES via the mixer.
  So USB audio is silent in both directions in this mode. This is **expected behavior**.

## Channels per sample rate

- ADAT (OPTICAL) carries 8 channels at 44.1/48 kHz, 4 at 88.2/96 kHz (SMUX2) and 2 at 176.4/192 kHz (SMUX4) (OM p. 6).
- At 176.4/192 kHz, "Digital Input (176.4k/192k)" in the panel selects between COAXIAL and OPTICAL 1/2 (RM p. 22).
  This gives **12 channels = 8 mic + 2 line + 2 digital**. This matches altset 2 with 12 channels.
- At 88.2/96 kHz, effectively 16 of the 20 USB channels are used (according to dealer information). ADAT channels 5–8 are dropped due to SMUX2; the USB channel count stays 20.
- The DSP mixer's compressor is not available at 176.4/192 kHz (RM p. 16).

## Clock

- Possible sources: INTERNAL, COAXIAL, OPTICAL (TASCAM Auto / 44.1–96 kHz / 176.4–192 kHz) and WORD (RM p. 21).
- If an external source is set but no signal is present, the panel shows "Unlock" and the **MODE LED blinks**.
- **Without the panel (emergency):** switch the device on while holding the MODE button. Then use the MODE button, guided by signal LEDs 1–8, to select the clock source, rate and the direction (AD/DA) of the mic pre mode, and confirm with a long press (RM p. 29).
  This way the clock can be set back to INTERNAL under Linux, too.

## Other findings from tests and reviews

- Sound On Sound (2016) measured stable operation under USB 2 on a Mac with buffer 64, and 2.6 ms of additional, unreported converter latency.
  Criticism there: the reverb algorithms are noisy, the monitoring routing is inflexible.
- For 192 kHz with 20 channels the device's packet size is not sufficient: 1024 bytes per 125 µs, 1440 would be needed. This is documented in the project's own patch 0001 and matches the manufacturer's figure of 12 channels at 192 kHz.
