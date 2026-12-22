# Mitschnitt-Plan Phase 2

Ziel ist es, für jeden Parameter des Settings Panels die USB-Nachricht zu finden, die ihn setzt.

## Grundregeln

- Pro Mitschnitt nur **eine** Änderung: 3 s warten, Änderung, 3 s warten, Mitschnitt stoppen.
- Wenn möglich, jede Änderung zweimal mitschneiden, mit zwei verschiedenen Zielwerten. So erkennt man, welche Bytes den Wert tragen.
- Dateiname: `NN_bereich_parameter_von_nach.pcapng`, z. B. `21_ch1_fader_0dB_-10dB.pcapng`. Alles nach `mitschnitte/`.
- Mode-Taste auf **AUDIO I/F**, Samplerate 48 kHz. Im DAW/Windows keine Wiedergabe laufen lassen, sonst wird der Mitschnitt riesig.
  Die Auswertung blendet Audiodaten ohnehin aus.
- Wertebereiche: Für Fader, Pan, EQ und Kompressor jeweils Minimum, einen Mittelwert und Maximum mitschneiden, dafür mehrere Mitschnitte machen.
- Was am Gerät angezeigt wird (Wert im Panel), in die Tabelle unten eintragen.

## Reihenfolge

| Nr. | Bereich | Aktion | Erledigt |
|---|---|---|---|
| 00 | Leerlauf | Panel offen, 10 s nichts tun. Das ist die Basis, sie zeigt z. B. das Abfragen der Meter. | ☑ |
| 01 | Start | Mitschnitt starten, **dann** Settings Panel öffnen, 10 s warten. Zeigt, wie das Panel den Gerätezustand ausliest. | ☑ |
| 02 | Start | Panel schließen. | ☑ |
| 10 | Modus | MODE-Taste am Gerät: AUDIO I/F → MIXER (Panel offen). Meldet das Gerät den Modus? | ☑ |
| 11 | Modus | MIXER → AUDIO I/F | ☑ |
| 12 | Modus | Im Modus MIXER: SOLO Kanal 1 an / aus (nachträglich ergänzt) | ☑ |
| 13 | Modus | Im Modus MIXER: Internal Sample Rate 44,1 → 48 → 44,1 kHz (nachträglich ergänzt) | ☑ |
| 20 | Kanal 1 | Fader 0 dB → −10 dB | ☑ |
| 21 | Kanal 1 | Fader −10 dB → −∞ | ☑ |
| 22 | Kanal 1 | Fader −∞ → +6 dB | ☑ |
| 23 | Kanal 2 | Fader 0 dB → −10 dB (Kanalnummer im Paket finden) | ☑ |
| 24 | Kanal 20 | Fader ändern (höchster Kanal) | ☑ |
| 25 | Kanal 1 | Pan C → L ganz | ☑ |
| 26 | Kanal 1 | Pan C → R ganz | ☑ |
| 27 | Kanal 1 | MUTE an / aus (2 Mitschnitte) | ☑ |
| 28 | Kanal 1 | SOLO an / aus | ☑ |
| 29 | Kanal 1+2 | LINK an / aus | ☑ |
| 30 | Kanal 1 EQ | EQ an / aus | ☑ |
| 31–34 | Kanal 1 EQ | LOW: Gain, Freq; LOW MID: Gain, Freq, Q; HIGH MID: Gain, Freq, Q; HIGH: Gain, Freq. Je ein Mitschnitt. (Ausgelassen: Gain bei 2 und 4, Freq/Q bei 3, gleiche Tags) | ☑ |
| 40 | Kanal 1 Comp | COMP an / aus | ☑ |
| 41–45 | Kanal 1 Comp | Threshold, Ratio, Attack, Release, Gain. Je ein Mitschnitt. | ☑ |
| 50 | AUX | Kanal 1, AUX 1 Send ändern | ☑ |
| 51 | AUX | Kanal 1, AUX 1 PRE an, dann POST an | ☑ |
| 52 | AUX | Kanal 1, AUX 4 Send ändern | ☑ |
| 53 | AUX | AUX MASTER 2 ändern | ☑ |
| 60 | Reverb | REVERB-Taste Kanal 1 an / aus, RETURN-Knopf, AUX MASTER 1/REVERB | ☑ (AUX MASTER 1 wie 53) |
| 61 | Reverb | Reverb-Typ wechseln, je Reverb-Parameter ein Mitschnitt | ☑ |
| 70 | Master | STEREO MASTER Fader ändern | ☑ |
| 80 | Routing | OUTPUT SETTING: LINE OUT 1 von COMPUTER 1 → MASTER L | ☑ |
| 81 | Routing | LINE OUT 1 → AUX 1 | ☑ |
| 82 | Routing | LINE OUT 10 → COMPUTER 20 | ☑ |
| 83 | Routing | OPT 8 ändern (letzter Ausgang) | ☑ |
| 84 | Routing | „Computer Out to Stereo BUS“ aus / an (nachträglich ergänzt) | ☑ |
| 90 | Interface | Sample Clock Source INTERNAL → WORD → INTERNAL. Die MODE-LED blinkt ohne Word Clock, danach zurückstellen! | ☑ |
| 91 | Interface | Coaxial Format S/PDIF → AES/EBU → zurück | ☑ |
| 92 | Interface | Samplerate im Windows-Sound-Dialog 48 → 96 kHz (zum Vergleich mit UAC2-Standard-Requests) | ☑ (96 kHz kam am Gerät nicht an, siehe Notizen) |
| 93 | Interface | Mixer True Bypass an / aus (nachträglich ergänzt) | ☑ |
| 95 | Speicher | SceneMemory → Save into the unit | ☑ |
| 96 | Speicher | Scene laden | ☐ |
| 97 | Meter | Loopback LINE OUT 3 → LINE IN 9, 1-kHz-Ton: Pegelleiter, Fader, Kompressor-Reduktion (nachträglich ergänzt) | ☑ |
| 98 | Speicher | Save into the unit, Gerät aus/ein, gespeicherte Werte am Ton prüfen (nachträglich ergänzt) | ☑ |

Für das spätere Linux-Ziel sind die Nummern 20–29, 70 und 80–83 (Direct Monitoring und Routing) am wichtigsten. Die übrigen sind ein Bonus.

## Notizen je Mitschnitt

| Datei | Wert vorher | Wert nachher | Auffälligkeiten |
|---|---|---|---|
| fw102/00_leerlauf | – | – | FW 1.02, 15 s, Host-usbmon4 |
| fw102/01_start_panel_oeffnen | Panel zu | Panel offen | FW 1.02 |
| fw102/20_ch1_fader_0dB_-10dB | 0 dB | −10 dB | FW 1.02: 0x81 int8 dB |
| fw200/01_start_panel_oeffnen | Panel zu | Panel offen | FW 2.00, enthält auch Leerlauf |
| 21_ch1_fader_-10dB_-inf | −10 dB | −∞ | FW 2.00: −∞ = 0x81 |
| 22_ch1_fader_-inf_+6dB | −∞ | +6 dB | 113 Werte, mehrfach auf und ab: Bereich −96…+6, unter −60 in 4-dB-Schritten |
| 23_ch2_fader_0dB_-10dB | 0 dB | −10 dB | Kanal 2 = `62 02 02`, Werte −1 … −10 |
| 24_ch20_fader_0dB_-10dB | 0 dB | −10 dB | Kanal 20 = `62 02 14`, Werte −1 … −10 |
| 25_ch1_pan_C_L | C | L20 | 0x82: 0 → −127 |
| 26_ch1_pan_C_R | C | R20 | 0x82: 0 → +127 |
| 25b_ch1_pan_C_Lmitte | C | etwa L9 | 0x82: alle Einzelstufen −6 … −57 |
| 27_ch1_mute_aus_an | aus | an | 0x83 = 1 |
| 27b_ch1_mute_an_aus | an | aus | 0x83 = 0 |
| 28_ch1_solo_aus_an | aus | an | kein Solo-Kommando, 0x83 = 1 an Kanal 2–20 |
| 28b_ch1_solo_an_aus | an | aus | 0x83 = 0 an Kanal 2–20 |
| 29_ch1+2_link_aus_an | aus | an | 0x96 = 2 (Kanal 1) und 3 (Kanal 2), mit ganzem Kompressorblock |
| 29b_ch1+2_link_an_aus | an | aus | 0x96 = 1 für beide |
| 28c_ch1_phase_aus_an | aus | an | zusätzlich zum Plan: 0x85 = 1 |
| 70_master_fader_-inf_+6dB | −∞ | +6 dB | Block 2, Kanal 1+2, 0x81 |
| 70b_master_mute_aus_an | aus | an | zusätzlich zum Plan: Block 2, Kanal 1+2, 0x83 = 1 |
| 80_lineout1_COMPUTER1_MASTERL | COMPUTER 1 | MASTER L | `61=2 62=1 41? 61=1 62=1 42? 43?` |
| 81_lineout1_COMPUTER1_AUX1 | COMPUTER 1 | AUX 1 | Quelle `61=5 62=1` |
| 82_lineout10_COMPUTER10_COMPUTER20 | COMPUTER 10 | COMPUTER 20 | Quelle `61=3 62=20`, Ziel 10 |
| 83_opt8_COMPUTER20_AUX4 | COMPUTER 20 | AUX 4 | Quelle `61=5 62=4`, Ziel 20 |
| 84_computer_to_stereo_an_aus | an | aus | global 0x49 = 0 |
| 84b_computer_to_stereo_aus_an | aus | an | global 0x49 = 1 |
| 50_ch1_aux1_-inf_max | −∞ | +6 dB | Quelle `61=4 62=1`, Ziel `61=5 62=1`, 0x45 = dB |
| 51_ch1_aux1_pre_an | aus | PRE | 0x44 = 2, Pegel 0x45 wird mitgesendet |
| 51b_ch1_aux1_pre_post | PRE | POST | 0x44 = 3 |
| 52_ch1_aux4_-inf_mitte | −∞ | −32 dB | Ziel `61=5 62=4` |
| 53_auxmaster2_0dB_tiefer | 0 dB | −13 dB | Quelle `61=2 62=1`, Ziel `61=5 62=2`. Doppelklick setzt Drehregler nicht zurück |
| 60_reverb_an_aus | an | aus | global 0x48 = 0, 0x47 (−∞) wird mitgesendet |
| 60b_reverb_return_-inf_hoch | −∞ | −20 dB | global 0x47 = dB, 0x48 (Reverb an) wird mitgesendet |
| 61_reverb_typ_HALL_ROOM | HALL | ROOM | 0xd1 = 2, dazu die Vorgabewerte des Typs in 0xd2–0xd4 |
| 61b_reverb_predelay_90_max | 90 ms | 250 ms | 0xd2 = ms, ohne Vorzeichen (0xfa = 250) |
| 61c_reverb_time_2.7_max | 2,7 s | 10 s | 0xd3 = Zehntelsekunden (100). PRE DELAY stand dabei noch auf 250 ms |
| 61d_reverb_diffusion_20_max | 20 | 100 | 0xd4 = Anzeigewert. REVERB TIME stand dabei auf 2,6 s |
| 61e_reverb_typ_HALL_LIVE | HALL | LIVE | 0xd1 = 3 |
| 61f_reverb_typ_LIVE_STUDIO | LIVE | STUDIO | 0xd1 = 4 |
| 61g_reverb_typ_STUDIO_PLATE | STUDIO | PLATE | 0xd1 = 5 |
| 30_ch1_eq_aus_an | aus | an | 0x55 = 1 für alle 4 Bänder |
| 40_ch1_comp_aus_an | aus | an | 0x97 = 1, ganzer Block 0x91–0x97 |
| 31_ch1_eq_low_gain_rampe | −12 dB | −7 dB | **EQ aus: das Panel sendet nichts**, nur die Anzeige ändert sich |
| 32b_ch1_eq_lowmid_freq_rampe | 32 Hz | 1,9 kHz | ebenso, EQ aus: nichts gesendet |
| 31b_ch1_eq_low_gain_rampe | −12 dB | +12 dB | EQ an: 0x52 = dB + 12, Band 0x51 = 1 |
| 32c_ch1_eq_lowmid_freq_rampe | 32 Hz | 18 kHz | EQ an: 0x53 = Index 0–63, Tabelle in protocol.md |
| 32d_ch1_eq_lowmid_q_rampe | Minimum | Maximum | EQ an: 0x54 = Index 0–6 |
| 31c_ch1_eq_low_freq_rampe | 32 Hz | 1,6 kHz | Band 1: 0x53 = 0–31 |
| 34_ch1_eq_high_freq_rampe | 1,7 kHz | 14 kHz | Band 4: 0x53 = 32–59 (Rampe endete vor dem Anschlag) |
| 33_ch1_eq_highmid_gain_rampe | −12 dB | +12 dB | Band 3: 0x52 = dB + 12 |
| 35_ch1_eq_lcf_aus_an | aus | an | Band 1: 0x52 = 0xff |
| 41_ch1_comp_threshold_rampe | −32 dB | 0 dB | 0x91 = dB |
| 42_ch1_comp_ratio_rampe | 1.0:1 | inf:1 | 0x92 = Verhältnis × 10, inf = 255 |
| 43_ch1_comp_attack_rampe | 2 ms | 200 ms | 0x93 = ms |
| 44_ch1_comp_release_rampe | 10 ms | 1000 ms | 0x94 = ms / 10 |
| 45_ch1_comp_gain_rampe | 0 dB | 20 dB | 0x95 = dB |
| 91_coax_SPDIF_AESEBU | S/PDIF | AES/EBU | global 0x86 = 2 |
| 91b_coax_AESEBU_SPDIF | AES/EBU | S/PDIF | global 0x86 = 1 |
| 93_mixer_bypass_aus_an | aus | an | global 0x4a = 1 |
| 93b_mixer_bypass_an_aus | an | aus | global 0x4a = 0 |
| 10_11_mode_taste | AUDIO I/F | AUDIO I/F | 300 s, 4 Durchläufe MIXER → MIC PRE → AUDIO I/F (t = 60–104 s). 0xc1 = Modus |
| 90_clock_INTERNAL_WORD | INTERNAL | WORD | 0x19 = 2, Status 0x1a = 2, 0x1b = 0 (Unlocked) |
| 90b_clock_WORD_INTERNAL | WORD | INTERNAL | 0x19 = 1 |
| 90c_clock_INTERNAL_COAXIAL | INTERNAL | COAXIAL | 0x19 = 3 |
| 90d_clock_COAXIAL_OPTauto | COAXIAL | OPTICAL Auto | 0x19 = 4, 0x87 = 0 |
| 90e_clock_INTERNAL_OPT44-96 | INTERNAL | OPTICAL 44.1–96 | 0x19 = 4, 0x87 = 0 |
| 90f_clock_OPT44-96_OPT176-192 | OPTICAL 44.1–96 | OPTICAL 176.4/192 | 0x19 = 4, 0x87 = 1 |
| 92_samplerate_48_96 | 48 kHz | 96 kHz | nur Windows-Dialog, ohne Ton: nichts am USB |
| 92b_samplerate_96_48 | 96 kHz | 48 kHz | wie 92, ohne Ton |
| 92c_wiedergabe_96kHz | – | – | stumme Wiedergabe bei Windows-Format 96 kHz: UAC2 SET_CUR 44100, dann 48000 |
| 92d_wiedergabe_48kHz | – | – | stumme Wiedergabe bei 48 kHz: gleiches Bild |
| 12_mixer_solo_ch1_an | aus | an | Block 04, Kanal 1, 0x84 = 1 |
| 12b_mixer_solo_ch1_aus | an | aus | 0x84 = 0 |
| 13_mixer_rate_44_48 | 44,1 kHz | 48 kHz | global 0x17 = 48000 (u32) |
| 13b_mixer_rate_48_44 | 48 kHz | 44,1 kHz | global 0x17 = 44100 |
| 02_panel_schliessen | Panel offen | Panel zu | kein Abschlusskommando, die Abfragen enden einfach (Modus MIXER) |
| 02b_panel_oeffnen_MIXER | Panel zu | Panel offen | Panelstart im Modus MIXER: zusätzlich 0x17, 0x84, 0x86 |
| 95_save_into_unit | – | gespeichert | global a2 01, sonst nichts |
| 95b_neustart_panel_oeffnen | Gerät neu gestartet, Panel zu | Panel offen | Erste Statusantwort (0,113 s): 0xc1 = 3, 0x18 = 44100, 0x1a = 1. Panel schreibt 0x17 erst bei 0,236 s |
| 97_loopback_test_-40dBFS | – | – | Kanal 9: 0x72 = 321 |
| 97b_meter_leiter_-60_-6dBFS | – | – | 6-dB-Stufen: 32, 64, 127, 254, 508, 1013, 2022, 4031, 8046, 16092 |
| 97c_meter_ch9_fader_0_-inf_0 | 0 dB | 0 dB | Ton −20 dBFS: Meter bleibt 3204, auch bei Fader −∞ |
| 97d_komp_ch9_gr | – | – | Threshold −32, inf:1: 0xb2 = 17166, 8587, 4302, 2156 |
| 98_vor_neustart_ton-12 | – | – | Kompressor versehentlich ohne Wirkung (Threshold 0, 1:1): Aufnahme −12,2 dBFS |
| 98b_save_komp_ch9 | – | gespeichert | Stand von 98 gespeichert (Bedienfehler) |
| 98c_vor_neustart_ton-12_komp | – | – | Threshold −32, inf:1: Aufnahme −31,85 dBFS |
| 98d_save_komp_ch9_richtig | – | gespeichert | a2 01 |
| 98e_nach_neustart_ton-12 | – | – | nach Aus/Ein, Panel zu: Aufnahme −31,85 dBFS |
| 98g_save_zurueckgestellt | – | gespeichert | Ausgangszustand, Modus AUDIO I/F |
| | | | |
