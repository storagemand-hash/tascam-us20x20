# Capture plan, phase 2

The goal is to find, for every parameter of the Settings Panel, the USB message that sets it.

## Ground rules

- Only **one** change per capture: wait 3 s, change, wait 3 s, stop the capture.
- If possible, capture each change twice, with two different target values. This shows which bytes carry the value.
- File name: `NN_area_parameter_from_to.pcapng`, e.g. `21_ch1_fader_0dB_-10dB.pcapng`. Everything goes to `mitschnitte/`.
- MODE button on **AUDIO I/F**, sample rate 48 kHz. Do not run playback in the DAW/Windows, otherwise the capture becomes huge.
  The analysis filters out audio data anyway.
- Value ranges: for fader, pan, EQ and compressor capture the minimum, a middle value and the maximum each; make several captures for this.
- Enter what is displayed at the device (value in the panel) in the table below.

## Order

| No. | Area | Action | Done |
|---|---|---|---|
| 00 | Idle | Panel open, do nothing for 10 s. This is the baseline; it shows e.g. the polling of the meters. | ☑ |
| 01 | Start | Start the capture, **then** open the Settings Panel, wait 10 s. Shows how the panel reads the device state. | ☑ |
| 02 | Start | Close the panel. | ☑ |
| 10 | Mode | MODE button at the device: AUDIO I/F → MIXER (panel open). Does the device report the mode? | ☑ |
| 11 | Mode | MIXER → AUDIO I/F | ☑ |
| 12 | Mode | In mode MIXER: SOLO channel 1 on / off (added later) | ☑ |
| 13 | Mode | In mode MIXER: Internal Sample Rate 44.1 → 48 → 44.1 kHz (added later) | ☑ |
| 20 | Channel 1 | Fader 0 dB → −10 dB | ☑ |
| 21 | Channel 1 | Fader −10 dB → −∞ | ☑ |
| 22 | Channel 1 | Fader −∞ → +6 dB | ☑ |
| 23 | Channel 2 | Fader 0 dB → −10 dB (find the channel number in the packet) | ☑ |
| 24 | Channel 20 | Change fader (highest channel) | ☑ |
| 25 | Channel 1 | Pan C → fully L | ☑ |
| 26 | Channel 1 | Pan C → fully R | ☑ |
| 27 | Channel 1 | MUTE on / off (2 captures) | ☑ |
| 28 | Channel 1 | SOLO on / off | ☑ |
| 29 | Channel 1+2 | LINK on / off | ☑ |
| 30 | Channel 1 EQ | EQ on / off | ☑ |
| 31–34 | Channel 1 EQ | LOW: gain, freq; LOW MID: gain, freq, Q; HIGH MID: gain, freq, Q; HIGH: gain, freq. One capture each. (Skipped: gain for 2 and 4, freq/Q for 3, same tags) | ☑ |
| 40 | Channel 1 comp | COMP on / off | ☑ |
| 41–45 | Channel 1 comp | Threshold, ratio, attack, release, gain. One capture each. | ☑ |
| 50 | AUX | Channel 1, change AUX 1 send | ☑ |
| 51 | AUX | Channel 1, AUX 1 PRE on, then POST on | ☑ |
| 52 | AUX | Channel 1, change AUX 4 send | ☑ |
| 53 | AUX | Change AUX MASTER 2 | ☑ |
| 60 | Reverb | REVERB button channel 1 on / off, RETURN knob, AUX MASTER 1/REVERB | ☑ (AUX MASTER 1 as 53) |
| 61 | Reverb | Change reverb type, one capture per reverb parameter | ☑ |
| 70 | Master | Change STEREO MASTER fader | ☑ |
| 80 | Routing | OUTPUT SETTING: LINE OUT 1 from COMPUTER 1 → MASTER L | ☑ |
| 81 | Routing | LINE OUT 1 → AUX 1 | ☑ |
| 82 | Routing | LINE OUT 10 → COMPUTER 20 | ☑ |
| 83 | Routing | Change OPT 8 (last output) | ☑ |
| 84 | Routing | "Computer Out to Stereo BUS" off / on (added later) | ☑ |
| 90 | Interface | Sample Clock Source INTERNAL → WORD → INTERNAL. The MODE LED blinks without word clock; set it back afterwards! | ☑ |
| 91 | Interface | Coaxial Format S/PDIF → AES/EBU → back | ☑ |
| 92 | Interface | Sample rate in the Windows sound dialog 48 → 96 kHz (for comparison with UAC2 standard requests) | ☑ (96 kHz did not reach the device, see notes) |
| 93 | Interface | Mixer True Bypass on / off (added later) | ☑ |
| 95 | Memory | SceneMemory → Save into the unit | ☑ |
| 96 | Memory | Load scene | ☐ |
| 97 | Meter | Loopback LINE OUT 3 → LINE IN 9, 1 kHz tone: level ladder, fader, compressor gain reduction (added later) | ☑ |
| 98 | Memory | Save into the unit, device off/on, check stored values on the tone (added later) | ☑ |

For the later Linux goal, numbers 20–29, 70 and 80–83 (direct monitoring and routing) matter most. The rest is a bonus.

## Notes per capture

| File | Value before | Value after | Observations |
|---|---|---|---|
| fw102/00_leerlauf | – | – | FW 1.02, 15 s, host usbmon4 |
| fw102/01_start_panel_oeffnen | panel closed | panel open | FW 1.02 |
| fw102/20_ch1_fader_0dB_-10dB | 0 dB | −10 dB | FW 1.02: 0x81 int8 dB |
| fw200/01_start_panel_oeffnen | panel closed | panel open | FW 2.00, also contains idle |
| 21_ch1_fader_-10dB_-inf | −10 dB | −∞ | FW 2.00: −∞ = 0x81 |
| 22_ch1_fader_-inf_+6dB | −∞ | +6 dB | 113 values, up and down several times: range −96…+6, below −60 in 4 dB steps |
| 23_ch2_fader_0dB_-10dB | 0 dB | −10 dB | Channel 2 = `62 02 02`, values −1 … −10 |
| 24_ch20_fader_0dB_-10dB | 0 dB | −10 dB | Channel 20 = `62 02 14`, values −1 … −10 |
| 25_ch1_pan_C_L | C | L20 | 0x82: 0 → −127 |
| 26_ch1_pan_C_R | C | R20 | 0x82: 0 → +127 |
| 25b_ch1_pan_C_Lmitte | C | about L9 | 0x82: all individual steps −6 … −57 |
| 27_ch1_mute_aus_an | off | on | 0x83 = 1 |
| 27b_ch1_mute_an_aus | on | off | 0x83 = 0 |
| 28_ch1_solo_aus_an | off | on | no solo command, 0x83 = 1 to channels 2–20 |
| 28b_ch1_solo_an_aus | on | off | 0x83 = 0 to channels 2–20 |
| 29_ch1+2_link_aus_an | off | on | 0x96 = 2 (channel 1) and 3 (channel 2), with the whole compressor block |
| 29b_ch1+2_link_an_aus | on | off | 0x96 = 1 for both |
| 28c_ch1_phase_aus_an | off | on | in addition to the plan: 0x85 = 1 |
| 70_master_fader_-inf_+6dB | −∞ | +6 dB | Block 2, channel 1+2, 0x81 |
| 70b_master_mute_aus_an | off | on | in addition to the plan: block 2, channel 1+2, 0x83 = 1 |
| 80_lineout1_COMPUTER1_MASTERL | COMPUTER 1 | MASTER L | `61=2 62=1 41? 61=1 62=1 42? 43?` |
| 81_lineout1_COMPUTER1_AUX1 | COMPUTER 1 | AUX 1 | Source `61=5 62=1` |
| 82_lineout10_COMPUTER10_COMPUTER20 | COMPUTER 10 | COMPUTER 20 | Source `61=3 62=20`, destination 10 |
| 83_opt8_COMPUTER20_AUX4 | COMPUTER 20 | AUX 4 | Source `61=5 62=4`, destination 20 |
| 84_computer_to_stereo_an_aus | on | off | global 0x49 = 0 |
| 84b_computer_to_stereo_aus_an | off | on | global 0x49 = 1 |
| 50_ch1_aux1_-inf_max | −∞ | +6 dB | Source `61=4 62=1`, destination `61=5 62=1`, 0x45 = dB |
| 51_ch1_aux1_pre_an | off | PRE | 0x44 = 2, level 0x45 is sent along |
| 51b_ch1_aux1_pre_post | PRE | POST | 0x44 = 3 |
| 52_ch1_aux4_-inf_mitte | −∞ | −32 dB | Destination `61=5 62=4` |
| 53_auxmaster2_0dB_tiefer | 0 dB | −13 dB | Source `61=2 62=1`, destination `61=5 62=2`. Double-click does not reset rotary knobs |
| 60_reverb_an_aus | on | off | global 0x48 = 0, 0x47 (−∞) is sent along |
| 60b_reverb_return_-inf_hoch | −∞ | −20 dB | global 0x47 = dB, 0x48 (reverb on) is sent along |
| 61_reverb_typ_HALL_ROOM | HALL | ROOM | 0xd1 = 2, plus the type's default values in 0xd2–0xd4 |
| 61b_reverb_predelay_90_max | 90 ms | 250 ms | 0xd2 = ms, unsigned (0xfa = 250) |
| 61c_reverb_time_2.7_max | 2.7 s | 10 s | 0xd3 = tenths of a second (100). PRE DELAY was still at 250 ms |
| 61d_reverb_diffusion_20_max | 20 | 100 | 0xd4 = display value. REVERB TIME was at 2.6 s |
| 61e_reverb_typ_HALL_LIVE | HALL | LIVE | 0xd1 = 3 |
| 61f_reverb_typ_LIVE_STUDIO | LIVE | STUDIO | 0xd1 = 4 |
| 61g_reverb_typ_STUDIO_PLATE | STUDIO | PLATE | 0xd1 = 5 |
| 30_ch1_eq_aus_an | off | on | 0x55 = 1 for all 4 bands |
| 40_ch1_comp_aus_an | off | on | 0x97 = 1, whole block 0x91–0x97 |
| 31_ch1_eq_low_gain_rampe | −12 dB | −7 dB | **EQ off: the panel sends nothing**, only the display changes |
| 32b_ch1_eq_lowmid_freq_rampe | 32 Hz | 1.9 kHz | likewise, EQ off: nothing sent |
| 31b_ch1_eq_low_gain_rampe | −12 dB | +12 dB | EQ on: 0x52 = dB + 12, band 0x51 = 1 |
| 32c_ch1_eq_lowmid_freq_rampe | 32 Hz | 18 kHz | EQ on: 0x53 = index 0–63, table in protocol.md |
| 32d_ch1_eq_lowmid_q_rampe | minimum | maximum | EQ on: 0x54 = index 0–6 |
| 31c_ch1_eq_low_freq_rampe | 32 Hz | 1.6 kHz | Band 1: 0x53 = 0–31 |
| 34_ch1_eq_high_freq_rampe | 1.7 kHz | 14 kHz | Band 4: 0x53 = 32–59 (ramp ended before the end stop) |
| 33_ch1_eq_highmid_gain_rampe | −12 dB | +12 dB | Band 3: 0x52 = dB + 12 |
| 35_ch1_eq_lcf_aus_an | off | on | Band 1: 0x52 = 0xff |
| 41_ch1_comp_threshold_rampe | −32 dB | 0 dB | 0x91 = dB |
| 42_ch1_comp_ratio_rampe | 1.0:1 | inf:1 | 0x92 = ratio × 10, inf = 255 |
| 43_ch1_comp_attack_rampe | 2 ms | 200 ms | 0x93 = ms |
| 44_ch1_comp_release_rampe | 10 ms | 1000 ms | 0x94 = ms / 10 |
| 45_ch1_comp_gain_rampe | 0 dB | 20 dB | 0x95 = dB |
| 91_coax_SPDIF_AESEBU | S/PDIF | AES/EBU | global 0x86 = 2 |
| 91b_coax_AESEBU_SPDIF | AES/EBU | S/PDIF | global 0x86 = 1 |
| 93_mixer_bypass_aus_an | off | on | global 0x4a = 1 |
| 93b_mixer_bypass_an_aus | on | off | global 0x4a = 0 |
| 10_11_mode_taste | AUDIO I/F | AUDIO I/F | 300 s, 4 runs MIXER → MIC PRE → AUDIO I/F (t = 60–104 s). 0xc1 = mode |
| 90_clock_INTERNAL_WORD | INTERNAL | WORD | 0x19 = 2, status 0x1a = 2, 0x1b = 0 (Unlocked) |
| 90b_clock_WORD_INTERNAL | WORD | INTERNAL | 0x19 = 1 |
| 90c_clock_INTERNAL_COAXIAL | INTERNAL | COAXIAL | 0x19 = 3 |
| 90d_clock_COAXIAL_OPTauto | COAXIAL | OPTICAL Auto | 0x19 = 4, 0x87 = 0 |
| 90e_clock_INTERNAL_OPT44-96 | INTERNAL | OPTICAL 44.1–96 | 0x19 = 4, 0x87 = 0 |
| 90f_clock_OPT44-96_OPT176-192 | OPTICAL 44.1–96 | OPTICAL 176.4/192 | 0x19 = 4, 0x87 = 1 |
| 92_samplerate_48_96 | 48 kHz | 96 kHz | Windows dialog only, without sound: nothing on USB |
| 92b_samplerate_96_48 | 96 kHz | 48 kHz | as 92, without sound |
| 92c_wiedergabe_96kHz | – | – | silent playback with Windows format 96 kHz: UAC2 SET_CUR 44100, then 48000 |
| 92d_wiedergabe_48kHz | – | – | silent playback at 48 kHz: same picture |
| 12_mixer_solo_ch1_an | off | on | Block 04, channel 1, 0x84 = 1 |
| 12b_mixer_solo_ch1_aus | on | off | 0x84 = 0 |
| 13_mixer_rate_44_48 | 44.1 kHz | 48 kHz | global 0x17 = 48000 (u32) |
| 13b_mixer_rate_48_44 | 48 kHz | 44.1 kHz | global 0x17 = 44100 |
| 02_panel_schliessen | panel open | panel closed | no closing command, the queries simply stop (mode MIXER) |
| 02b_panel_oeffnen_MIXER | panel closed | panel open | Panel startup in mode MIXER: additionally 0x17, 0x84, 0x86 |
| 95_save_into_unit | – | saved | global a2 01, nothing else |
| 95b_neustart_panel_oeffnen | device restarted, panel closed | panel open | First status reply (0.113 s): 0xc1 = 3, 0x18 = 44100, 0x1a = 1. Panel writes 0x17 only at 0.236 s |
| 97_loopback_test_-40dBFS | – | – | Channel 9: 0x72 = 321 |
| 97b_meter_leiter_-60_-6dBFS | – | – | 6 dB steps: 32, 64, 127, 254, 508, 1013, 2022, 4031, 8046, 16092 |
| 97c_meter_ch9_fader_0_-inf_0 | 0 dB | 0 dB | Tone −20 dBFS: meter stays 3204, even with fader −∞ |
| 97d_komp_ch9_gr | – | – | Threshold −32, inf:1: 0xb2 = 17166, 8587, 4302, 2156 |
| 98_vor_neustart_ton-12 | – | – | Compressor accidentally without effect (threshold 0, 1:1): recording −12.2 dBFS |
| 98b_save_komp_ch9 | – | saved | State of 98 saved (operating error) |
| 98c_vor_neustart_ton-12_komp | – | – | Threshold −32, inf:1: recording −31.85 dBFS |
| 98d_save_komp_ch9_richtig | – | saved | a2 01 |
| 98e_nach_neustart_ton-12 | – | – | after off/on, panel closed: recording −31.85 dBFS |
| 98g_save_zurueckgestellt | – | saved | initial state, mode AUDIO I/F |
| | | | |
