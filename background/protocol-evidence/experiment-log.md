# Running log of the panel experiments

Appended automatically by `panel.py` after each capture: action and decoded OUT values (output of `tascam_decoder.py --short`).
The analysis is in `protocol.md`.

The code blocks are the verbatim output of the decoder at the time, which printed German labels: `Kanal` = channel, `N Werte, zuletzt X` = N values, last X, `-- N Nachrichten, die letzten:` = N messages, the last ones, `(keine Werte)` = (no values).

## 23_ch2_fader_0dB_-10dB (2026-12-21 22:29:26)

Channel 2, drag fader from 0 dB to -10 dB

```
Block 4  Kanal 2  Tag 0x81: 10 Werte, zuletzt -10  | [-1, -2, -3, -4, -5, -6, -7, -8, -9, -10]
```

## 24_ch20_fader_0dB_-10dB (2026-12-21 22:29:43)

Channel 20, drag fader from 0 dB to -10 dB

```
Block 4  Kanal 20  Tag 0x81: 10 Werte, zuletzt -10  | [-1, -2, -3, -4, -5, -6, -7, -8, -9, -10]
```

## 25_ch1_pan_C_L (2026-12-21 22:30:15)

Channel 1, pan from C fully left (L20)

```
Block 4  Kanal 1  Tag 0x82: 12 Werte, zuletzt -127  | [-13, -19, -32, -44, -57, -70, -76, -89, -102, -108, -121, -127]
```

## 26_ch1_pan_C_R (2026-12-21 22:30:32)

Channel 1, pan from C fully right (R20)

```
Block 4  Kanal 1  Tag 0x82: 12 Werte, zuletzt 127  | [13, 19, 32, 44, 57, 70, 76, 89, 102, 108, 121, 127]
```

## 25b_ch1_pan_C_Lmitte (2026-12-21 22:30:50)

Channel 1, pan from C about halfway left

```
Block 4  Kanal 1  Tag 0x82: 9 Werte, zuletzt -57  | [-6, -13, -19, -25, -32, -38, -44, -51, -57]
```

## 27_ch1_mute_aus_an (2026-12-21 22:31:27)

Channel 1, switch MUTE on

```
Block 4  Kanal 1  Tag 0x83: 1 Werte, zuletzt 1  | [1]
```

## 27b_ch1_mute_an_aus (2026-12-21 22:31:41)

Channel 1, switch MUTE off

```
Block 4  Kanal 1  Tag 0x83: 1 Werte, zuletzt 0  | [0]
```

## 28_ch1_solo_aus_an (2026-12-21 22:32:03)

Channel 1, switch SOLO on

```
Block 4  Kanal 2  Tag 0x83: 1 Werte, zuletzt 1  | [1]
Block 4  Kanal 3  Tag 0x83: 1 Werte, zuletzt 1  | [1]
Block 4  Kanal 4  Tag 0x83: 1 Werte, zuletzt 1  | [1]
Block 4  Kanal 5  Tag 0x83: 1 Werte, zuletzt 1  | [1]
Block 4  Kanal 6  Tag 0x83: 1 Werte, zuletzt 1  | [1]
Block 4  Kanal 7  Tag 0x83: 1 Werte, zuletzt 1  | [1]
Block 4  Kanal 8  Tag 0x83: 1 Werte, zuletzt 1  | [1]
Block 4  Kanal 9  Tag 0x83: 1 Werte, zuletzt 1  | [1]
Block 4  Kanal 10  Tag 0x83: 1 Werte, zuletzt 1  | [1]
Block 4  Kanal 11  Tag 0x83: 1 Werte, zuletzt 1  | [1]
Block 4  Kanal 12  Tag 0x83: 1 Werte, zuletzt 1  | [1]
Block 4  Kanal 13  Tag 0x83: 1 Werte, zuletzt 1  | [1]
Block 4  Kanal 14  Tag 0x83: 1 Werte, zuletzt 1  | [1]
Block 4  Kanal 15  Tag 0x83: 1 Werte, zuletzt 1  | [1]
Block 4  Kanal 16  Tag 0x83: 1 Werte, zuletzt 1  | [1]
Block 4  Kanal 17  Tag 0x83: 1 Werte, zuletzt 1  | [1]
Block 4  Kanal 18  Tag 0x83: 1 Werte, zuletzt 1  | [1]
Block 4  Kanal 19  Tag 0x83: 1 Werte, zuletzt 1  | [1]
Block 4  Kanal 20  Tag 0x83: 1 Werte, zuletzt 1  | [1]
```

## 28b_ch1_solo_an_aus (2026-12-21 22:32:18)

Channel 1, switch SOLO off

```
Block 4  Kanal 2  Tag 0x83: 1 Werte, zuletzt 0  | [0]
Block 4  Kanal 3  Tag 0x83: 1 Werte, zuletzt 0  | [0]
Block 4  Kanal 4  Tag 0x83: 1 Werte, zuletzt 0  | [0]
Block 4  Kanal 5  Tag 0x83: 1 Werte, zuletzt 0  | [0]
Block 4  Kanal 6  Tag 0x83: 1 Werte, zuletzt 0  | [0]
Block 4  Kanal 7  Tag 0x83: 1 Werte, zuletzt 0  | [0]
Block 4  Kanal 8  Tag 0x83: 1 Werte, zuletzt 0  | [0]
Block 4  Kanal 9  Tag 0x83: 1 Werte, zuletzt 0  | [0]
Block 4  Kanal 10  Tag 0x83: 1 Werte, zuletzt 0  | [0]
Block 4  Kanal 11  Tag 0x83: 1 Werte, zuletzt 0  | [0]
Block 4  Kanal 12  Tag 0x83: 1 Werte, zuletzt 0  | [0]
Block 4  Kanal 13  Tag 0x83: 1 Werte, zuletzt 0  | [0]
Block 4  Kanal 14  Tag 0x83: 1 Werte, zuletzt 0  | [0]
Block 4  Kanal 15  Tag 0x83: 1 Werte, zuletzt 0  | [0]
Block 4  Kanal 16  Tag 0x83: 1 Werte, zuletzt 0  | [0]
Block 4  Kanal 17  Tag 0x83: 1 Werte, zuletzt 0  | [0]
Block 4  Kanal 18  Tag 0x83: 1 Werte, zuletzt 0  | [0]
Block 4  Kanal 19  Tag 0x83: 1 Werte, zuletzt 0  | [0]
Block 4  Kanal 20  Tag 0x83: 1 Werte, zuletzt 0  | [0]
```

## 29_ch1+2_link_aus_an (2026-12-21 22:32:43)

Channel 1+2, switch LINK on (both channels equal beforehand)

```
Block 4  Kanal 1  Tag 0x91: 1 Werte, zuletzt 0  | [0]
Block 4  Kanal 1  Tag 0x92: 1 Werte, zuletzt 10  | [10]
Block 4  Kanal 1  Tag 0x93: 1 Werte, zuletzt 2  | [2]
Block 4  Kanal 1  Tag 0x94: 1 Werte, zuletzt 1  | [1]
Block 4  Kanal 1  Tag 0x95: 1 Werte, zuletzt 0  | [0]
Block 4  Kanal 1  Tag 0x96: 1 Werte, zuletzt 2  | [2]
Block 4  Kanal 1  Tag 0x97: 1 Werte, zuletzt 0  | [0]
Block 4  Kanal 2  Tag 0x91: 1 Werte, zuletzt 0  | [0]
Block 4  Kanal 2  Tag 0x92: 1 Werte, zuletzt 10  | [10]
Block 4  Kanal 2  Tag 0x93: 1 Werte, zuletzt 2  | [2]
Block 4  Kanal 2  Tag 0x94: 1 Werte, zuletzt 1  | [1]
Block 4  Kanal 2  Tag 0x95: 1 Werte, zuletzt 0  | [0]
Block 4  Kanal 2  Tag 0x96: 1 Werte, zuletzt 3  | [3]
Block 4  Kanal 2  Tag 0x97: 1 Werte, zuletzt 0  | [0]
```

## 29b_ch1+2_link_an_aus (2026-12-21 22:32:58)

Channel 1+2, switch LINK off

```
Block 4  Kanal 1  Tag 0x91: 1 Werte, zuletzt 0  | [0]
Block 4  Kanal 1  Tag 0x92: 1 Werte, zuletzt 10  | [10]
Block 4  Kanal 1  Tag 0x93: 1 Werte, zuletzt 2  | [2]
Block 4  Kanal 1  Tag 0x94: 1 Werte, zuletzt 1  | [1]
Block 4  Kanal 1  Tag 0x95: 1 Werte, zuletzt 0  | [0]
Block 4  Kanal 1  Tag 0x96: 1 Werte, zuletzt 1  | [1]
Block 4  Kanal 1  Tag 0x97: 1 Werte, zuletzt 0  | [0]
Block 4  Kanal 2  Tag 0x91: 1 Werte, zuletzt 0  | [0]
Block 4  Kanal 2  Tag 0x92: 1 Werte, zuletzt 10  | [10]
Block 4  Kanal 2  Tag 0x93: 1 Werte, zuletzt 2  | [2]
Block 4  Kanal 2  Tag 0x94: 1 Werte, zuletzt 1  | [1]
Block 4  Kanal 2  Tag 0x95: 1 Werte, zuletzt 0  | [0]
Block 4  Kanal 2  Tag 0x96: 1 Werte, zuletzt 1  | [1]
Block 4  Kanal 2  Tag 0x97: 1 Werte, zuletzt 0  | [0]
```

## 28c_ch1_phase_aus_an (2026-12-21 22:33:27)

Channel 1, switch PHASE on

```
Block 4  Kanal 1  Tag 0x85: 1 Werte, zuletzt 1  | [1]
```

## 70_master_fader_-inf_+6dB (2026-12-21 22:33:56)

STEREO MASTER, fader from -inf all the way up (+6 dB)

```
Block 2  Kanal 1  Tag 0x81: 19 Werte, zuletzt 6  | [-84, -60, -53, -46, -40, -34, -28, -25, -22, -18, -14, -11, -8, -5, -2, 0, 2, 5, 6]
Block 2  Kanal 2  Tag 0x81: 19 Werte, zuletzt 6  | [-84, -60, -53, -46, -40, -34, -28, -25, -22, -18, -14, -11, -8, -5, -2, 0, 2, 5, 6]
```

## 70b_master_mute_aus_an (2026-12-21 22:34:12)

STEREO MASTER, switch MUTE on

```
Block 2  Kanal 1  Tag 0x83: 1 Werte, zuletzt 1  | [1]
Block 2  Kanal 2  Tag 0x83: 1 Werte, zuletzt 1  | [1]
```

## 80_lineout1_COMPUTER1_MASTERL (2026-12-21 22:34:58)

OUTPUT SETTING: LINE OUT 1 from COMPUTER 1 to MASTER L

```
OUT    8.539  61=0x02(2) 62=0x01(1) 41? 61=0x01(1) 62=0x01(1) 42? 43?
```

## 81_lineout1_COMPUTER1_AUX1 (2026-12-21 22:35:15)

OUTPUT SETTING: LINE OUT 1 from COMPUTER 1 to AUX 1

```
OUT    8.433  61=0x05(5) 62=0x01(1) 41? 61=0x01(1) 62=0x01(1) 42? 43?
```

## 82_lineout10_COMPUTER10_COMPUTER20 (2026-12-21 22:35:47)

OUTPUT SETTING: LINE OUT 10 from COMPUTER 10 to COMPUTER 20

```
OUT    9.143  61=0x03(3) 62=0x14(20) 41? 61=0x01(1) 62=0x0a(10) 42? 43?
```

## 83_opt8_COMPUTER20_AUX4 (2026-12-21 22:36:04)

OUTPUT SETTING: OPT 8 from COMPUTER 20 to AUX 4

```
OUT    8.450  61=0x05(5) 62=0x04(4) 41? 61=0x01(1) 62=0x14(20) 42? 43?
```

## 84_computer_to_stereo_an_aus (2026-12-21 22:36:43)

OUTPUT SETTING: clear the Computer Out to Stereo BUS checkbox

```
Block None  Kanal None  Tag 0x49: 1 Werte, zuletzt 0  | [0]
```

## 84b_computer_to_stereo_aus_an (2026-12-21 22:37:03)

OUTPUT SETTING: set the Computer Out to Stereo BUS checkbox

```
Block None  Kanal None  Tag 0x49: 1 Werte, zuletzt 1  | [1]
```

## 50_ch1_aux1_-inf_max (2026-12-21 22:37:51)

Channel 1, AUX 1 send from -inf to the upper end stop

```
Block 5  Kanal 1  Tag 0x44: 13 Werte, zuletzt 1  | [1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1]
Block 5  Kanal 1  Tag 0x45: 13 Werte, zuletzt 6  | [-78, -56, -41, -32, -25, -20, -15, -9, -4, -1, 2, 4, 6]
-- 13 Nachrichten, die letzten:
OUT    8.999  61=0x04(4) 62=0x01(1) 41? 61=0x05(5) 62=0x01(1) 42? 44=0x01(1) 45=0x02(2) 46?
OUT    9.032  61=0x04(4) 62=0x01(1) 41? 61=0x05(5) 62=0x01(1) 42? 44=0x01(1) 45=0x04(4) 46?
OUT    9.088  61=0x04(4) 62=0x01(1) 41? 61=0x05(5) 62=0x01(1) 42? 44=0x01(1) 45=0x06(6) 46?
```

## 51_ch1_aux1_pre_an (2026-12-21 22:38:12)

Channel 1, switch AUX 1 PRE on (PRE and POST off beforehand)

```
Block 5  Kanal 1  Tag 0x44: 1 Werte, zuletzt 2  | [2]
Block 5  Kanal 1  Tag 0x45: 1 Werte, zuletzt -127  | [-127]
-- 1 Nachrichten, die letzten:
OUT    7.753  61=0x04(4) 62=0x01(1) 41? 61=0x05(5) 62=0x01(1) 42? 44=0x02(2) 45=0x81(-127) 46?
```

## 51b_ch1_aux1_pre_post (2026-12-21 22:38:40)

Channel 1, AUX 1 from PRE to POST

```
Block 5  Kanal 1  Tag 0x44: 1 Werte, zuletzt 3  | [3]
Block 5  Kanal 1  Tag 0x45: 1 Werte, zuletzt -127  | [-127]
-- 1 Nachrichten, die letzten:
OUT    7.727  61=0x04(4) 62=0x01(1) 41? 61=0x05(5) 62=0x01(1) 42? 44=0x03(3) 45=0x81(-127) 46?
```

## 52_ch1_aux4_-inf_mitte (2026-12-21 22:38:57)

Channel 1, AUX 4 send from -inf to a middle value

```
Block 5  Kanal 4  Tag 0x44: 20 Werte, zuletzt 1  | [1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1]
Block 5  Kanal 4  Tag 0x45: 20 Werte, zuletzt -32  | [-96, -91, -87, -82, -78, -74, -69, -65, -60, -56, -52, -47, -44, -42, -41, -39, -37, -36, -34, -32]
-- 20 Nachrichten, die letzten:
OUT    8.926  61=0x04(4) 62=0x01(1) 41? 61=0x05(5) 62=0x04(4) 42? 44=0x01(1) 45=0xdc(-36) 46?
OUT    8.981  61=0x04(4) 62=0x01(1) 41? 61=0x05(5) 62=0x04(4) 42? 44=0x01(1) 45=0xde(-34) 46?
OUT    9.025  61=0x04(4) 62=0x01(1) 41? 61=0x05(5) 62=0x04(4) 42? 44=0x01(1) 45=0xe0(-32) 46?
```

## 53_auxmaster2_0dB_tiefer (2026-12-21 22:39:25)

AUX MASTER 2 from 0 dB downward

```
Block 5  Kanal 2  Tag 0x44: 13 Werte, zuletzt 1  | [1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1]
Block 5  Kanal 2  Tag 0x45: 13 Werte, zuletzt -13  | [-1, -2, -3, -4, -5, -6, -7, -8, -9, -10, -11, -12, -13]
-- 13 Nachrichten, die letzten:
OUT    9.010  61=0x02(2) 62=0x01(1) 41? 61=0x05(5) 62=0x02(2) 42? 44=0x01(1) 45=0xf5(-11) 46?
OUT    9.054  61=0x02(2) 62=0x01(1) 41? 61=0x05(5) 62=0x02(2) 42? 44=0x01(1) 45=0xf4(-12) 46?
OUT    9.189  61=0x02(2) 62=0x01(1) 41? 61=0x05(5) 62=0x02(2) 42? 44=0x01(1) 45=0xf3(-13) 46?
```

## 60_reverb_an_aus (2026-12-21 22:39:46)

Switch REVERB button (global, master section) off

```
Block None  Kanal None  Tag 0x47: 1 Werte, zuletzt -127  | [-127]
Block None  Kanal None  Tag 0x48: 1 Werte, zuletzt 0  | [0]
-- 1 Nachrichten, die letzten:
OUT    7.668  47=0x81(-127) 48=0x00(0)
```

## 60b_reverb_return_-inf_hoch (2026-12-21 22:40:31)

Reverb RETURN from -inf upward

```
Block None  Kanal None  Tag 0x47: 20 Werte, zuletzt -20  | [-93, -87, -80, -74, -67, -60, -54, -47, -43, -41, -38, -36, -33, -31, -28, -26, -25, -23, -22, -20]
Block None  Kanal None  Tag 0x48: 20 Werte, zuletzt 1  | [1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1]
-- 20 Nachrichten, die letzten:
OUT    9.351  47=0xe9(-23) 48=0x01(1)
OUT    9.373  47=0xea(-22) 48=0x01(1)
OUT    9.419  47=0xec(-20) 48=0x01(1)
```

## 61_reverb_typ_HALL_ROOM (2026-12-21 22:40:53)

Reverb type from HALL to ROOM

```
Block None  Kanal None  Tag 0xd1: 1 Werte, zuletzt 2  | [2]
Block None  Kanal None  Tag 0xd2: 1 Werte, zuletzt 25  | [25]
Block None  Kanal None  Tag 0xd3: 1 Werte, zuletzt 14  | [14]
Block None  Kanal None  Tag 0xd4: 1 Werte, zuletzt 60  | [60]
Block None  Kanal None  Tag 0x47: 1 Werte, zuletzt -127  | [-127]
Block None  Kanal None  Tag 0x48: 1 Werte, zuletzt 1  | [1]
-- 1 Nachrichten, die letzten:
OUT    7.746  d1=0x02(2) d2=0x19(25) d3=0x0e(14) d4=0x3c(60) d5? 47=0x81(-127) 48=0x01(1)
```

## 61b_reverb_predelay_90_max (2026-12-21 22:41:20)

Reverb HALL, PRE DELAY from 90 ms to the upper end stop

```
Block None  Kanal None  Tag 0xd1: 20 Werte, zuletzt 1  | [1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1]
Block None  Kanal None  Tag 0xd2: 20 Werte, zuletzt -6  | [99, 108, 117, 126, -121, -112, -103, -94, -85, -76, -67, -58, -49, -40, -31, -22, -13, -6, -6, -6]
Block None  Kanal None  Tag 0xd3: 20 Werte, zuletzt 27  | [27, 27, 27, 27, 27, 27, 27, 27, 27, 27, 27, 27, 27, 27, 27, 27, 27, 27, 27, 27]
Block None  Kanal None  Tag 0xd4: 20 Werte, zuletzt 20  | [20, 20, 20, 20, 20, 20, 20, 20, 20, 20, 20, 20, 20, 20, 20, 20, 20, 20, 20, 20]
-- 20 Nachrichten, die letzten:
OUT    9.150  d1=0x01(1) d2=0xfa(-6) d3=0x1b(27) d4=0x14(20) d5?
OUT    9.195  d1=0x01(1) d2=0xfa(-6) d3=0x1b(27) d4=0x14(20) d5?
OUT    9.289  d1=0x01(1) d2=0xfa(-6) d3=0x1b(27) d4=0x14(20) d5?
```

## 61c_reverb_time_2.7_max (2026-12-21 22:41:38)

Reverb HALL, REVERB TIME from 2.7 s to the upper end stop

```
Block None  Kanal None  Tag 0xd1: 20 Werte, zuletzt 1  | [1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1]
Block None  Kanal None  Tag 0xd2: 20 Werte, zuletzt -6  | [-6, -6, -6, -6, -6, -6, -6, -6, -6, -6, -6, -6, -6, -6, -6, -6, -6, -6, -6, -6]
Block None  Kanal None  Tag 0xd3: 20 Werte, zuletzt 100  | [36, 45, 54, 63, 72, 81, 90, 99, 100, 100, 100, 100, 100, 100, 100, 100, 100, 100, 100, 100]
Block None  Kanal None  Tag 0xd4: 20 Werte, zuletzt 20  | [20, 20, 20, 20, 20, 20, 20, 20, 20, 20, 20, 20, 20, 20, 20, 20, 20, 20, 20, 20]
-- 20 Nachrichten, die letzten:
OUT    9.042  d1=0x01(1) d2=0xfa(-6) d3=0x64(100) d4=0x14(20) d5?
OUT    9.097  d1=0x01(1) d2=0xfa(-6) d3=0x64(100) d4=0x14(20) d5?
OUT    9.174  d1=0x01(1) d2=0xfa(-6) d3=0x64(100) d4=0x14(20) d5?
```

## 61d_reverb_diffusion_20_max (2026-12-21 22:42:14)

Reverb HALL, DIFFUSION from 20 to the upper end stop

```
Block None  Kanal None  Tag 0xd1: 20 Werte, zuletzt 1  | [1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1]
Block None  Kanal None  Tag 0xd2: 20 Werte, zuletzt 90  | [90, 90, 90, 90, 90, 90, 90, 90, 90, 90, 90, 90, 90, 90, 90, 90, 90, 90, 90, 90]
Block None  Kanal None  Tag 0xd3: 20 Werte, zuletzt 26  | [26, 26, 26, 26, 26, 26, 26, 26, 26, 26, 26, 26, 26, 26, 26, 26, 26, 26, 26, 26]
Block None  Kanal None  Tag 0xd4: 20 Werte, zuletzt 100  | [26, 32, 38, 44, 50, 56, 62, 68, 74, 80, 86, 92, 98, 100, 100, 100, 100, 100, 100, 100]
-- 20 Nachrichten, die letzten:
OUT    9.167  d1=0x01(1) d2=0x5a(90) d3=0x1a(26) d4=0x64(100) d5?
OUT    9.189  d1=0x01(1) d2=0x5a(90) d3=0x1a(26) d4=0x64(100) d5?
OUT    9.211  d1=0x01(1) d2=0x5a(90) d3=0x1a(26) d4=0x64(100) d5?
```

## 61e_reverb_typ_HALL_LIVE (2026-12-21 22:42:37)

Reverb type from HALL to LIVE

```
Block None  Kanal None  Tag 0xd1: 1 Werte, zuletzt 3  | [3]
Block None  Kanal None  Tag 0xd2: 1 Werte, zuletzt 6  | [6]
Block None  Kanal None  Tag 0xd3: 1 Werte, zuletzt 26  | [26]
Block None  Kanal None  Tag 0xd4: 1 Werte, zuletzt 50  | [50]
Block None  Kanal None  Tag 0x47: 1 Werte, zuletzt -127  | [-127]
Block None  Kanal None  Tag 0x48: 1 Werte, zuletzt 1  | [1]
-- 1 Nachrichten, die letzten:
OUT    8.121  d1=0x03(3) d2=0x06(6) d3=0x1a(26) d4=0x32(50) d5? 47=0x81(-127) 48=0x01(1)
```

## 61f_reverb_typ_LIVE_STUDIO (2026-12-21 22:43:05)

Reverb type from LIVE to STUDIO

```
Block None  Kanal None  Tag 0xd1: 1 Werte, zuletzt 4  | [4]
Block None  Kanal None  Tag 0xd2: 1 Werte, zuletzt 60  | [60]
Block None  Kanal None  Tag 0xd3: 1 Werte, zuletzt 4  | [4]
Block None  Kanal None  Tag 0xd4: 1 Werte, zuletzt 70  | [70]
Block None  Kanal None  Tag 0x47: 1 Werte, zuletzt -127  | [-127]
Block None  Kanal None  Tag 0x48: 1 Werte, zuletzt 1  | [1]
-- 1 Nachrichten, die letzten:
OUT    7.817  d1=0x04(4) d2=0x3c(60) d3=0x04(4) d4=0x46(70) d5? 47=0x81(-127) 48=0x01(1)
```

## 61g_reverb_typ_STUDIO_PLATE (2026-12-21 22:43:25)

Reverb type from STUDIO to PLATE

```
Block None  Kanal None  Tag 0xd1: 1 Werte, zuletzt 5  | [5]
Block None  Kanal None  Tag 0xd2: 1 Werte, zuletzt 42  | [42]
Block None  Kanal None  Tag 0xd3: 1 Werte, zuletzt 27  | [27]
Block None  Kanal None  Tag 0xd4: 1 Werte, zuletzt 50  | [50]
Block None  Kanal None  Tag 0x47: 1 Werte, zuletzt -127  | [-127]
Block None  Kanal None  Tag 0x48: 1 Werte, zuletzt 1  | [1]
-- 1 Nachrichten, die letzten:
OUT    7.936  d1=0x05(5) d2=0x2a(42) d3=0x1b(27) d4=0x32(50) d5? 47=0x81(-127) 48=0x01(1)
```

## 30_ch1_eq_aus_an (2026-12-21 22:44:01)

Channel 1 (selected), switch EQ on

```
Block 4  Kanal 1  Tag 0x51: 4 Werte, zuletzt 4  | [1, 2, 3, 4]
Block 4  Kanal 1  Tag 0x52: 4 Werte, zuletzt 12  | [12, 12, 12, 12]
Block 4  Kanal 1  Tag 0x53: 4 Werte, zuletzt 47  | [5, 14, 27, 47]
Block 4  Kanal 1  Tag 0x54: 4 Werte, zuletzt -1  | [-1, 2, 2, -1]
Block 4  Kanal 1  Tag 0x55: 4 Werte, zuletzt 1  | [1, 1, 1, 1]
-- 128 Nachrichten, die letzten:
OUT   13.809  61=0x04(4) 62=0x01(1) b1?
OUT   13.933  61=0x04(4) 62=0x01(1) b1?
OUT   14.021  61=0x04(4) 62=0x01(1) b1?
```

## 40_ch1_comp_aus_an (2026-12-21 22:44:21)

Channel 1 (selected), switch COMP on

```
Block 4  Kanal 1  Tag 0x91: 1 Werte, zuletzt 0  | [0]
Block 4  Kanal 1  Tag 0x92: 1 Werte, zuletzt 10  | [10]
Block 4  Kanal 1  Tag 0x93: 1 Werte, zuletzt 2  | [2]
Block 4  Kanal 1  Tag 0x94: 1 Werte, zuletzt 1  | [1]
Block 4  Kanal 1  Tag 0x95: 1 Werte, zuletzt 0  | [0]
Block 4  Kanal 1  Tag 0x96: 1 Werte, zuletzt 1  | [1]
Block 4  Kanal 1  Tag 0x97: 1 Werte, zuletzt 1  | [1]
-- 128 Nachrichten, die letzten:
OUT   13.758  61=0x04(4) 62=0x01(1) b1?
OUT   13.869  61=0x04(4) 62=0x01(1) b1?
OUT   13.981  61=0x04(4) 62=0x01(1) b1?
```

## 31_ch1_eq_low_gain_rampe (2026-12-21 22:45:17)

Channel 1, EQ LOW GAIN from minimum to maximum

```
(keine Werte)
-- 0 Nachrichten, die letzten:
```

LOW_GAIN: 6 distinct displays (first = minimum, before the first send), 0 values sent: []

## 32b_ch1_eq_lowmid_freq_rampe (2026-12-21 22:45:45)

Channel 1, EQ LOW MID FREQ from minimum to maximum

```
(keine Werte)
-- 0 Nachrichten, die letzten:
```

LOWMID_FREQ: 35 distinct displays (first = minimum, before the first send), 0 values sent: []

## 31b_ch1_eq_low_gain_rampe (2026-12-21 22:46:48)

Channel 1, EQ on, LOW GAIN from minimum to maximum

```
Block 4  Kanal 1  Tag 0x51: 24 Werte, zuletzt 1  | [1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1]
Block 4  Kanal 1  Tag 0x52: 24 Werte, zuletzt 24  | [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24]
Block 4  Kanal 1  Tag 0x53: 24 Werte, zuletzt 5  | [5, 5, 5, 5, 5, 5, 5, 5, 5, 5, 5, 5, 5, 5, 5, 5, 5, 5, 5, 5, 5, 5, 5, 5]
Block 4  Kanal 1  Tag 0x54: 24 Werte, zuletzt -1  | [-1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1]
Block 4  Kanal 1  Tag 0x55: 24 Werte, zuletzt 1  | [1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1]
-- 24 Nachrichten, die letzten:
OUT   15.525  61=0x04(4) 62=0x01(1) 51=0x01(1) 52=0x16(22) 53=0x05(5) 54=0xff(-1) 55=0x01(1)
OUT   15.728  61=0x04(4) 62=0x01(1) 51=0x01(1) 52=0x17(23) 53=0x05(5) 54=0xff(-1) 55=0x01(1)
OUT   16.173  61=0x04(4) 62=0x01(1) 51=0x01(1) 52=0x18(24) 53=0x05(5) 54=0xff(-1) 55=0x01(1)
```

LOW_GAIN: 25 distinct displays (first = minimum, before the first send), 24 values sent: [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24]

## 32c_ch1_eq_lowmid_freq_rampe (2026-12-21 22:47:27)

Channel 1, EQ on, LOW MID FREQ from minimum to maximum

```
Block 4  Kanal 1  Tag 0x51: 63 Werte, zuletzt 2  | [2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2]
Block 4  Kanal 1  Tag 0x52: 63 Werte, zuletzt 12  | [12, 12, 12, 12, 12, 12, 12, 12, 12, 12, 12, 12, 12, 12, 12, 12, 12, 12, 12, 12, 12, 12, 12, 12, 12, 12, 12, 12, 12, 12, 12, 12, 12, 12, 12, 12, 12, 12, 12, 12]
Block 4  Kanal 1  Tag 0x53: 63 Werte, zuletzt 63  | [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27, 28, 29, 30, 31, 32, 33, 34, 35, 36, 37, 38, 39, 40]
Block 4  Kanal 1  Tag 0x54: 63 Werte, zuletzt 2  | [2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2]
Block 4  Kanal 1  Tag 0x55: 63 Werte, zuletzt 1  | [1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1]
-- 63 Nachrichten, die letzten:
OUT   15.569  61=0x04(4) 62=0x01(1) 51=0x02(2) 52=0x0c(12) 53=0x3d(61) 54=0x02(2) 55=0x01(1)
OUT   15.690  61=0x04(4) 62=0x01(1) 51=0x02(2) 52=0x0c(12) 53=0x3e(62) 54=0x02(2) 55=0x01(1)
OUT   15.823  61=0x04(4) 62=0x01(1) 51=0x02(2) 52=0x0c(12) 53=0x3f(63) 54=0x02(2) 55=0x01(1)
```

LOWMID_FREQ: 64 distinct displays (first = minimum, before the first send), 63 values sent: [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27, 28, 29, 30, 31, 32, 33, 34, 35, 36, 37, 38, 39, 40, 41, 42, 43, 44, 45, 46, 47, 48, 49, 50, 51, 52, 53, 54, 55, 56, 57, 58, 59, 60, 61, 62, 63]

## 32d_ch1_eq_lowmid_q_rampe (2026-12-21 22:47:52)

Channel 1, EQ on, LOW MID Q from minimum to maximum

```
Block 4  Kanal 1  Tag 0x51: 6 Werte, zuletzt 2  | [2, 2, 2, 2, 2, 2]
Block 4  Kanal 1  Tag 0x52: 6 Werte, zuletzt 12  | [12, 12, 12, 12, 12, 12]
Block 4  Kanal 1  Tag 0x53: 6 Werte, zuletzt 14  | [14, 14, 14, 14, 14, 14]
Block 4  Kanal 1  Tag 0x54: 6 Werte, zuletzt 6  | [1, 2, 3, 4, 5, 6]
Block 4  Kanal 1  Tag 0x55: 6 Werte, zuletzt 1  | [1, 1, 1, 1, 1, 1]
-- 6 Nachrichten, die letzten:
OUT   10.316  61=0x04(4) 62=0x01(1) b1? 61=0x04(4) 62=0x01(1) 51=0x02(2) 52=0x0c(12) 53=0x0e(14) 54=0x04(4) 55=0x01(1)
OUT   10.940  61=0x04(4) 62=0x01(1) 51=0x02(2) 52=0x0c(12) 53=0x0e(14) 54=0x05(5) 55=0x01(1)
OUT   11.476  61=0x04(4) 62=0x01(1) 51=0x02(2) 52=0x0c(12) 53=0x0e(14) 54=0x06(6) 55=0x01(1)
```

LOWMID_Q: 7 distinct displays (first = minimum, before the first send), 6 values sent: [1, 2, 3, 4, 5, 6]

## 31c_ch1_eq_low_freq_rampe (2026-12-21 22:48:29)

Channel 1, EQ on, LOW FREQ from minimum to maximum

```
Block 4  Kanal 1  Tag 0x51: 31 Werte, zuletzt 1  | [1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1]
Block 4  Kanal 1  Tag 0x52: 31 Werte, zuletzt 12  | [12, 12, 12, 12, 12, 12, 12, 12, 12, 12, 12, 12, 12, 12, 12, 12, 12, 12, 12, 12, 12, 12, 12, 12, 12, 12, 12, 12, 12, 12, 12]
Block 4  Kanal 1  Tag 0x53: 31 Werte, zuletzt 31  | [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27, 28, 29, 30, 31]
Block 4  Kanal 1  Tag 0x54: 31 Werte, zuletzt -1  | [-1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1]
Block 4  Kanal 1  Tag 0x55: 31 Werte, zuletzt 1  | [1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1]
-- 31 Nachrichten, die letzten:
OUT   14.998  61=0x04(4) 62=0x01(1) 51=0x01(1) 52=0x0c(12) 53=0x1d(29) 54=0xff(-1) 55=0x01(1)
OUT   15.245  61=0x04(4) 62=0x01(1) 51=0x01(1) 52=0x0c(12) 53=0x1e(30) 54=0xff(-1) 55=0x01(1)
OUT   15.510  61=0x04(4) 62=0x01(1) 51=0x01(1) 52=0x0c(12) 53=0x1f(31) 54=0xff(-1) 55=0x01(1)
```

LOW_FREQ: 32 distinct displays (first = minimum, before the first send), 31 values sent: [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27, 28, 29, 30, 31]

## 34_ch1_eq_high_freq_rampe (2026-12-21 22:48:55)

Channel 1, EQ on, HIGH FREQ from minimum to maximum

```
Block 4  Kanal 1  Tag 0x51: 27 Werte, zuletzt 4  | [4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4]
Block 4  Kanal 1  Tag 0x52: 27 Werte, zuletzt 12  | [12, 12, 12, 12, 12, 12, 12, 12, 12, 12, 12, 12, 12, 12, 12, 12, 12, 12, 12, 12, 12, 12, 12, 12, 12, 12, 12]
Block 4  Kanal 1  Tag 0x53: 27 Werte, zuletzt 59  | [33, 34, 35, 36, 37, 38, 39, 40, 41, 42, 43, 44, 45, 46, 47, 48, 49, 50, 51, 52, 53, 54, 55, 56, 57, 58, 59]
Block 4  Kanal 1  Tag 0x54: 27 Werte, zuletzt -1  | [-1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1]
Block 4  Kanal 1  Tag 0x55: 27 Werte, zuletzt 1  | [1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1]
-- 27 Nachrichten, die letzten:
OUT   14.562  61=0x04(4) 62=0x01(1) 51=0x04(4) 52=0x0c(12) 53=0x39(57) 54=0xff(-1) 55=0x01(1)
OUT   14.807  61=0x04(4) 62=0x01(1) 51=0x04(4) 52=0x0c(12) 53=0x3a(58) 54=0xff(-1) 55=0x01(1)
OUT   15.083  61=0x04(4) 62=0x01(1) 51=0x04(4) 52=0x0c(12) 53=0x3b(59) 54=0xff(-1) 55=0x01(1)
```

HIGH_FREQ: 28 distinct displays (first = minimum, before the first send), 27 values sent: [33, 34, 35, 36, 37, 38, 39, 40, 41, 42, 43, 44, 45, 46, 47, 48, 49, 50, 51, 52, 53, 54, 55, 56, 57, 58, 59]

## 33_ch1_eq_highmid_gain_rampe (2026-12-21 22:49:31)

Channel 1, EQ on, HIGH MID GAIN from minimum to maximum

```
Block 4  Kanal 1  Tag 0x51: 24 Werte, zuletzt 3  | [3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3]
Block 4  Kanal 1  Tag 0x52: 24 Werte, zuletzt 24  | [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24]
Block 4  Kanal 1  Tag 0x53: 24 Werte, zuletzt 27  | [27, 27, 27, 27, 27, 27, 27, 27, 27, 27, 27, 27, 27, 27, 27, 27, 27, 27, 27, 27, 27, 27, 27, 27]
Block 4  Kanal 1  Tag 0x54: 24 Werte, zuletzt 2  | [2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2]
Block 4  Kanal 1  Tag 0x55: 24 Werte, zuletzt 1  | [1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1]
-- 24 Nachrichten, die letzten:
OUT   11.635  61=0x04(4) 62=0x01(1) 51=0x03(3) 52=0x16(22) 53=0x1b(27) 54=0x02(2) 55=0x01(1)
OUT   11.768  61=0x04(4) 62=0x01(1) 51=0x03(3) 52=0x17(23) 53=0x1b(27) 54=0x02(2) 55=0x01(1)
OUT   12.004  61=0x04(4) 62=0x01(1) b1? 61=0x04(4) 62=0x01(1) 51=0x03(3) 52=0x18(24) 53=0x1b(27) 54=0x02(2) 55=0x01(1)
```

HIGHMID_GAIN: 25 distinct displays (first = minimum, before the first send), 24 values sent: [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24]

## 35_ch1_eq_lcf_aus_an (2026-12-21 22:49:57)

Channel 1, EQ on, switch LCF (low cut) on

```
Block 4  Kanal 1  Tag 0x51: 1 Werte, zuletzt 1  | [1]
Block 4  Kanal 1  Tag 0x52: 1 Werte, zuletzt -1  | [-1]
Block 4  Kanal 1  Tag 0x53: 1 Werte, zuletzt 5  | [5]
Block 4  Kanal 1  Tag 0x54: 1 Werte, zuletzt -1  | [-1]
Block 4  Kanal 1  Tag 0x55: 1 Werte, zuletzt 1  | [1]
-- 1 Nachrichten, die letzten:
OUT    7.847  61=0x04(4) 62=0x01(1) 51=0x01(1) 52=0xff(-1) 53=0x05(5) 54=0xff(-1) 55=0x01(1)
```

## 41_ch1_comp_threshold_rampe (2026-12-21 22:50:42)

Channel 1, COMP on, THRESHOLD from minimum to maximum

```
Block 4  Kanal 1  Tag 0x91: 32 Werte, zuletzt 0  | [-31, -30, -29, -28, -27, -26, -25, -24, -23, -22, -21, -20, -19, -18, -17, -16, -15, -14, -13, -12, -11, -10, -9, -8, -7, -6, -5, -4, -3, -2, -1, 0]
Block 4  Kanal 1  Tag 0x92: 32 Werte, zuletzt 10  | [10, 10, 10, 10, 10, 10, 10, 10, 10, 10, 10, 10, 10, 10, 10, 10, 10, 10, 10, 10, 10, 10, 10, 10, 10, 10, 10, 10, 10, 10, 10, 10]
Block 4  Kanal 1  Tag 0x93: 32 Werte, zuletzt 2  | [2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2]
Block 4  Kanal 1  Tag 0x94: 32 Werte, zuletzt 1  | [1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1]
Block 4  Kanal 1  Tag 0x95: 32 Werte, zuletzt 0  | [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0]
Block 4  Kanal 1  Tag 0x96: 32 Werte, zuletzt 1  | [1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1]
Block 4  Kanal 1  Tag 0x97: 32 Werte, zuletzt 1  | [1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1]
-- 32 Nachrichten, die letzten:
OUT   15.357  61=0x04(4) 62=0x01(1) 91=0xfe(-2) 92=0x0a(10) 93=0x02(2) 94=0x01(1) 95=0x00(0) 96=0x01(1) 97=0x01(1)
OUT   15.668  61=0x04(4) 62=0x01(1) 91=0xff(-1) 92=0x0a(10) 93=0x02(2) 94=0x01(1) 95=0x00(0) 96=0x01(1) 97=0x01(1)
OUT   15.933  61=0x04(4) 62=0x01(1) b1? 61=0x04(4) 62=0x01(1) 91=0x00(0) 92=0x0a(10) 93=0x02(2) 94=0x01(1) 95=0x00(0) 96=0x01(1) 97=0x01(1)
```

THRESHOLD: 33 distinct displays (first = minimum, before the first send), 32 values sent: [225, 226, 227, 228, 229, 230, 231, 232, 233, 234, 235, 236, 237, 238, 239, 240, 241, 242, 243, 244, 245, 246, 247, 248, 249, 250, 251, 252, 253, 254, 255, 0]

## 42_ch1_comp_ratio_rampe (2026-12-21 22:51:13)

Channel 1, COMP on, RATIO from minimum to maximum

```
Block 4  Kanal 1  Tag 0x91: 14 Werte, zuletzt 0  | [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0]
Block 4  Kanal 1  Tag 0x92: 14 Werte, zuletzt -1  | [11, 13, 15, 17, 20, 25, 30, 35, 40, 50, 60, 80, -96, -1]
Block 4  Kanal 1  Tag 0x93: 14 Werte, zuletzt 2  | [2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2]
Block 4  Kanal 1  Tag 0x94: 14 Werte, zuletzt 1  | [1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1]
Block 4  Kanal 1  Tag 0x95: 14 Werte, zuletzt 0  | [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0]
Block 4  Kanal 1  Tag 0x96: 14 Werte, zuletzt 1  | [1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1]
Block 4  Kanal 1  Tag 0x97: 14 Werte, zuletzt 1  | [1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1]
-- 14 Nachrichten, die letzten:
OUT   10.416  61=0x04(4) 62=0x01(1) 91=0x00(0) 92=0x50(80) 93=0x02(2) 94=0x01(1) 95=0x00(0) 96=0x01(1) 97=0x01(1)
OUT   10.703  61=0x04(4) 62=0x01(1) b1? 61=0x04(4) 62=0x01(1) 91=0x00(0) 92=0xa0(-96) 93=0x02(2) 94=0x01(1) 95=0x00(0) 96=0x01(1) 97=0x01(1)
OUT   10.835  61=0x04(4) 62=0x01(1) b1? 61=0x04(4) 62=0x01(1) 91=0x00(0) 92=0xff(-1) 93=0x02(2) 94=0x01(1) 95=0x00(0) 96=0x01(1) 97=0x01(1)
```

RATIO: 15 distinct displays (first = minimum, before the first send), 14 values sent: [11, 13, 15, 17, 20, 25, 30, 35, 40, 50, 60, 80, 160, 255]

## 45_ch1_comp_gain_rampe (2026-12-21 22:51:53)

Channel 1, COMP on, GAIN from minimum to maximum

```
Block 4  Kanal 1  Tag 0x91: 20 Werte, zuletzt 0  | [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0]
Block 4  Kanal 1  Tag 0x92: 20 Werte, zuletzt 10  | [10, 10, 10, 10, 10, 10, 10, 10, 10, 10, 10, 10, 10, 10, 10, 10, 10, 10, 10, 10]
Block 4  Kanal 1  Tag 0x93: 20 Werte, zuletzt 2  | [2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2]
Block 4  Kanal 1  Tag 0x94: 20 Werte, zuletzt 1  | [1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1]
Block 4  Kanal 1  Tag 0x95: 20 Werte, zuletzt 20  | [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20]
Block 4  Kanal 1  Tag 0x96: 20 Werte, zuletzt 1  | [1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1]
Block 4  Kanal 1  Tag 0x97: 20 Werte, zuletzt 1  | [1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1]
-- 20 Nachrichten, die letzten:
OUT   11.487  61=0x04(4) 62=0x01(1) 91=0x00(0) 92=0x0a(10) 93=0x02(2) 94=0x01(1) 95=0x12(18) 96=0x01(1) 97=0x01(1)
OUT   11.686  61=0x04(4) 62=0x01(1) b1? 61=0x04(4) 62=0x01(1) 91=0x00(0) 92=0x0a(10) 93=0x02(2) 94=0x01(1) 95=0x13(19) 96=0x01(1) 97=0x01(1)
OUT   11.829  61=0x04(4) 62=0x01(1) 91=0x00(0) 92=0x0a(10) 93=0x02(2) 94=0x01(1) 95=0x14(20) 96=0x01(1) 97=0x01(1)
```

CGAIN: 21 distinct displays (first = minimum, before the first send), 20 values sent: [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20]

## 44_ch1_comp_release_rampe (2026-12-21 22:52:23)

Channel 1, COMP on, RELEASE from minimum to maximum

```
Block 4  Kanal 1  Tag 0x91: 50 Werte, zuletzt 0  | [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0]
Block 4  Kanal 1  Tag 0x92: 50 Werte, zuletzt 10  | [10, 10, 10, 10, 10, 10, 10, 10, 10, 10, 10, 10, 10, 10, 10, 10, 10, 10, 10, 10, 10, 10, 10, 10, 10, 10, 10, 10, 10, 10, 10, 10, 10, 10, 10, 10, 10, 10, 10, 10]
Block 4  Kanal 1  Tag 0x93: 50 Werte, zuletzt 2  | [2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2]
Block 4  Kanal 1  Tag 0x94: 50 Werte, zuletzt 100  | [3, 5, 7, 9, 11, 13, 15, 17, 19, 21, 23, 25, 27, 29, 31, 33, 35, 37, 39, 41, 43, 45, 47, 49, 51, 53, 55, 57, 59, 61, 63, 65, 67, 69, 71, 73, 75, 77, 79, 81]
Block 4  Kanal 1  Tag 0x95: 50 Werte, zuletzt 0  | [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0]
Block 4  Kanal 1  Tag 0x96: 50 Werte, zuletzt 1  | [1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1]
Block 4  Kanal 1  Tag 0x97: 50 Werte, zuletzt 1  | [1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1]
-- 50 Nachrichten, die letzten:
OUT   14.132  61=0x04(4) 62=0x01(1) b1? 61=0x04(4) 62=0x01(1) 91=0x00(0) 92=0x0a(10) 93=0x02(2) 94=0x61(97) 95=0x00(0) 96=0x01(1) 97=0x01(1)
OUT   14.243  61=0x04(4) 62=0x01(1) 91=0x00(0) 92=0x0a(10) 93=0x02(2) 94=0x63(99) 95=0x00(0) 96=0x01(1) 97=0x01(1)
OUT   14.375  61=0x04(4) 62=0x01(1) 91=0x00(0) 92=0x0a(10) 93=0x02(2) 94=0x64(100) 95=0x00(0) 96=0x01(1) 97=0x01(1)
```

RELEASE: 51 distinct displays (first = minimum, before the first send), 50 values sent: [3, 5, 7, 9, 11, 13, 15, 17, 19, 21, 23, 25, 27, 29, 31, 33, 35, 37, 39, 41, 43, 45, 47, 49, 51, 53, 55, 57, 59, 61, 63, 65, 67, 69, 71, 73, 75, 77, 79, 81, 83, 85, 87, 89, 91, 93, 95, 97, 99, 100]

## 43_ch1_comp_attack_rampe (2026-12-21 22:52:55)

Channel 1, COMP on, ATTACK from minimum to maximum

```
Block 4  Kanal 1  Tag 0x91: 25 Werte, zuletzt 0  | [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0]
Block 4  Kanal 1  Tag 0x92: 25 Werte, zuletzt 10  | [10, 10, 10, 10, 10, 10, 10, 10, 10, 10, 10, 10, 10, 10, 10, 10, 10, 10, 10, 10, 10, 10, 10, 10, 10]
Block 4  Kanal 1  Tag 0x93: 25 Werte, zuletzt -56  | [10, 18, 26, 34, 42, 50, 58, 66, 74, 82, 90, 98, 106, 114, 122, -126, -118, -110, -102, -94, -86, -78, -70, -62, -56]
Block 4  Kanal 1  Tag 0x94: 25 Werte, zuletzt 1  | [1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1]
Block 4  Kanal 1  Tag 0x95: 25 Werte, zuletzt 0  | [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0]
Block 4  Kanal 1  Tag 0x96: 25 Werte, zuletzt 1  | [1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1]
Block 4  Kanal 1  Tag 0x97: 25 Werte, zuletzt 1  | [1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1]
-- 25 Nachrichten, die letzten:
OUT   11.142  61=0x04(4) 62=0x01(1) 91=0x00(0) 92=0x0a(10) 93=0xba(-70) 94=0x01(1) 95=0x00(0) 96=0x01(1) 97=0x01(1)
OUT   11.278  61=0x04(4) 62=0x01(1) 91=0x00(0) 92=0x0a(10) 93=0xc2(-62) 94=0x01(1) 95=0x00(0) 96=0x01(1) 97=0x01(1)
OUT   11.446  61=0x04(4) 62=0x01(1) b1? 61=0x04(4) 62=0x01(1) 91=0x00(0) 92=0x0a(10) 93=0xc8(-56) 94=0x01(1) 95=0x00(0) 96=0x01(1) 97=0x01(1)
```

ATTACK: 26 distinct displays (first = minimum, before the first send), 25 values sent: [10, 18, 26, 34, 42, 50, 58, 66, 74, 82, 90, 98, 106, 114, 122, 130, 138, 146, 154, 162, 170, 178, 186, 194, 200]

## 91_coax_SPDIF_AESEBU (2026-12-21 22:56:23)

INTERFACE: Coaxial Digital Output Format from S/PDIF to AES/EBU

```
Block None  Kanal None  Tag 0x86: 1 Werte, zuletzt 2  | [2]
-- 1 Nachrichten, die letzten:
OUT    8.662  86=0x02(2)
```

## 91b_coax_AESEBU_SPDIF (2026-12-21 22:56:38)

INTERFACE: Coaxial Digital Output Format from AES/EBU to S/PDIF

```
Block None  Kanal None  Tag 0x86: 1 Werte, zuletzt 1  | [1]
-- 1 Nachrichten, die letzten:
OUT    8.650  86=0x01(1)
```

## 93_mixer_bypass_aus_an (2026-12-21 22:57:07)

INTERFACE: switch Mixer True Bypass on

```
Block None  Kanal None  Tag 0x4a: 1 Werte, zuletzt 1  | [1]
-- 1 Nachrichten, die letzten:
OUT    7.912  4a=0x01(1)
```

## 93b_mixer_bypass_an_aus (2026-12-21 22:57:27)

INTERFACE: switch Mixer True Bypass off

```
Block None  Kanal None  Tag 0x4a: 1 Werte, zuletzt 0  | [0]
-- 1 Nachrichten, die letzten:
OUT    7.782  4a=0x00(0)
```

## 90_clock_INTERNAL_WORD (2026-12-21 23:03:58)

INTERFACE: Sample Clock Source from INTERNAL to WORD (no word clock signal connected)

```
Block None  Kanal None  Tag 0x19: 1 Werte, zuletzt 2  | [2]
-- 1 Nachrichten, die letzten:
OUT    8.710  19=0x02(2)
```

## 90b_clock_WORD_INTERNAL (2026-12-21 23:04:14)

INTERFACE: Sample Clock Source from WORD to INTERNAL

```
Block None  Kanal None  Tag 0x19: 1 Werte, zuletzt 1  | [1]
-- 1 Nachrichten, die letzten:
OUT    8.625  19=0x01(1)
```

## 90c_clock_INTERNAL_COAXIAL (2026-12-21 23:04:42)

INTERFACE: Sample Clock Source from INTERNAL to COAXIAL (no signal)

```
Block None  Kanal None  Tag 0x19: 1 Werte, zuletzt 3  | [3]
-- 1 Nachrichten, die letzten:
OUT    8.801  19=0x03(3)
```

## 90d_clock_COAXIAL_OPTauto (2026-12-21 23:04:58)

INTERFACE: Sample Clock Source from COAXIAL to OPTICAL (TASCAM Auto Mode), no signal

```
Block None  Kanal None  Tag 0x19: 1 Werte, zuletzt 4  | [4]
Block None  Kanal None  Tag 0x87: 1 Werte, zuletzt 0  | [0]
-- 1 Nachrichten, die letzten:
OUT    8.835  19=0x04(4) 87=0x00(0)
```

## 90e_clock_INTERNAL_OPT44-96 (2026-12-21 23:05:32)

INTERFACE: Sample Clock Source from INTERNAL to OPTICAL (44.1/48/88.2/96 kHz), no signal

```
Block None  Kanal None  Tag 0x19: 1 Werte, zuletzt 4  | [4]
Block None  Kanal None  Tag 0x87: 1 Werte, zuletzt 0  | [0]
-- 1 Nachrichten, die letzten:
OUT    8.779  19=0x04(4) 87=0x00(0)
```

## 90f_clock_OPT44-96_OPT176-192 (2026-12-21 23:05:47)

INTERFACE: Sample Clock Source from OPTICAL (44.1-96) to OPTICAL (176.4/192 kHz), no signal

```
Block None  Kanal None  Tag 0x19: 1 Werte, zuletzt 4  | [4]
Block None  Kanal None  Tag 0x87: 1 Werte, zuletzt 1  | [1]
-- 1 Nachrichten, die letzten:
OUT    9.003  19=0x04(4) 87=0x01(1)
```

## 10_11_mode_taste (300 s, MODE button at the device, added later)

- Status 0xc1: 1 → 3 (64.7 s) → 2 (68.6 s) → 1 (71.6 s) → 3 (75.7 s) → 2 (78.8 s) → 1 (80.7 s) → 3 (88.7 s) → 2 (92.7 s) → 1 (95.7 s) → 3 (98.7 s) → 2 (100.8 s) → 1 (103.8 s), then unchanged 1.
- Routing messages on every change to 3 and to 1, none on the change to 2.
- 0x17 and 0x84 only on the first change to 3 (64 s).

## 92, 92b, 92c, 92d (sample rate in the Windows sound dialog, added later)

- 92 (48 → 96 kHz) and 92b (back), without sound: only 0x1D/0x1E, no standard requests, no audio.
- 92c, silent playback, Windows format 96 kHz: 0x21/0x01, wValue 0x0100, wIndex 0x0100, data `44ac0000` (44100), then `80bb0000` (48000), each followed by SET_INTERFACE. Status 0x18 constantly 48000.
- 92d, silent playback, 48 kHz: same sequence.
- Final state: 24 bit, 48000 Hz, clock INTERNAL.

## 12_mixer_solo_ch1_an (2026-12-21 23:15:59)

Mode DIGITAL MIXER: SOLO channel 1 on

```
Block 4  Kanal 1  Tag 0x84: 1 Werte, zuletzt 1  | [1]
-- 1 Nachrichten, die letzten:
OUT    8.213  61=0x04(4) 62=0x01(1) 84=0x01(1)
```

## 12b_mixer_solo_ch1_aus (2026-12-21 23:16:19)

Mode DIGITAL MIXER: SOLO channel 1 off

```
Block 4  Kanal 1  Tag 0x84: 1 Werte, zuletzt 0  | [0]
-- 1 Nachrichten, die letzten:
OUT    7.947  61=0x04(4) 62=0x01(1) 84=0x00(0)
```

## 13_mixer_rate_44_48 (2026-12-21 23:16:45)

Mode DIGITAL MIXER: Internal Sample Rate 44.1 to 48 kHz

```
Block None  Kanal None  Tag 0x17: 1 Werte, zuletzt 47744  | [47744]
-- 1 Nachrichten, die letzten:
OUT    8.603  17=0xbb80
```

## 13b_mixer_rate_48_44 (2026-12-21 23:17:06)

Mode DIGITAL MIXER: Internal Sample Rate 48 to 44.1 kHz

```
Block 4  Kanal 2  Tag 0x17: 1 Werte, zuletzt 43844  | [43844]
-- 1 Nachrichten, die letzten:
OUT    8.476  61=0x04(4) 62=0x02(2) b1? 17=0xac44
```

## 02_panel_schliessen, 02b_panel_oeffnen_MIXER (2026-12-21, mode DIGITAL MIXER)

- Closing via the X: no confirmation prompt, no dedicated command. Last message 71 01, after that no more vendor requests.
- The panel stores its state in `%APPDATA%\TASCAM\US-20x20_Setting.ini`.
- Opening in mode MIXER: compared with fw200/01 additionally 0x17 = 44100, 0x86 = 1 and 0x84 = 0 for channels 1–20.
- Changed values not from the experiments (made before 23:15): AUX MASTER 1 = −22, RETURN = −18, compressor channel 1 (off) = threshold −11, ratio 3, attack 80 ms, release 140 ms, gain 8.

## 95_save_into_unit (2026-12-21, 23:20)

- Dialog "Save mixer settings? Current Mixer Configuration and levels will be saved into the unit." confirmed with OK, no further message afterwards.
- The host reported 3609 packets; the file became visible on Z: only after more than a minute (delay of the share).
- Only message besides the ongoing queries: `71 01 a2 01` at 9.622 s.

## 95b_neustart_panel_oeffnen (2026-12-21, 23:29)

- Sequence: saved (95), panel closed, device off/on, passed through to the VM again on the host, panel opened with capture running.
- First status reply at 0.113 s: mode 3 (MIXER), 44100 Hz, clock INTERNAL, locked. The panel writes 0x17 = 44100 only at 0.236 s.
- The very first message of the panel already contains write commands (0x19, 0x86, 0x8a) and the COMPUTER routing. After the first status reply it writes the MIXER routing.
- After the device has been switched off, the USB passthrough must be set again on the host (`virsh attach-device`).

## 97, 97b, 97c, 97d (meter and compressor gain reduction, loopback, 2026-12-21)

- Setup: 1 kHz sine from Windows (left channel, volume 100 % = 0 dB), LINE OUT 3 temporarily on COMPUTER 1, TRS cable to LINE IN 9, mode AUDIO I/F.
- 97b, steps −60 … −6 dBFS: 32, 64, 127, 254, 507.5, 1013, 2022, 4031, 8046, 16092 (each −0.2 dB from the target). Occasional higher peaks occur, presumably dropouts of the VM playback.
- About 1 s of sound is missing at the start of playback.
- 97d: 0xb2 see protocol.md; the meter stays constant at about 840 (−31.8 dBFS).
- Reset: LINE OUT 3 to COMPUTER 3, compressor and fader of channel 9 to initial values.

## 98–98g (Save into the unit survives the restart, 2026-12-21)

- 1 kHz tone at −12 dBFS, LINE OUT 3 (← COMPUTER 1) to LINE IN 9. Measured in the recording stream EP 0x83 of the host capture, channel 9 (12 channels, S24_3LE).
- Without an effective compressor −12.2 dBFS, with threshold −32 and inf:1 −31.85 dBFS.
- After saving, off/on and with the panel closed: −31.85 dBFS, no vendor requests in the capture.
- Afterwards reset and saved in mode AUDIO I/F (98g). The earlier saved state (95) was made in mode MIXER.
