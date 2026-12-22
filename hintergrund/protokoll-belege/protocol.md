# TASCAM US-20x20 – USB-Protokoll des Settings Panels

Hier stehen die Ergebnisse der Mitschnitte (siehe `mitschnitt-plan.md`). Jede Zeile soll belegt sein, mit der Angabe des Mitschnitts.
Die lesbare Fassung zum Nachschlagen ist `USB-SCHNITTSTELLE.md`.

## Allgemeines

| Frage | Ergebnis | Beleg |
|---|---|---|
| Transportweg (EP0 Vendor-Control oder MIDI-SysEx?) | **EP0 Vendor-Control**. Auf MIDI (EP 0x02/0x81) kein Verkehr | init-2127 (Host, usbmon4) |
| Request zum Setzen (bmRequestType/bRequest/wValue/wIndex) | **0x40 / 0x1D / 0 / 0**, wie US-16x08. wLength variabel (2–64) | init-2127 (Host, usbmon4) |
| Meter-Abfrage | **0xC0 / 0x1E / 0 / 0, wLength 64**, wie US-16x08. Das Panel fragt im Wechsel mit `71 01` über 0x1D ab, rund 40 Mal pro Sekunde | init-2127 (Host, usbmon4) |
| Wie liest das Panel beim Start den Zustand aus? | Lese-Befehle über 0x1D (Elemente mit Typ `01`), Antworten über 0x1E. Danach schreibt das Panel den kompletten Mixer-Zustand Kanal für Kanal über 0x1D, siehe Abschnitt „Panelstart“ | init-2127, fw102/01 |
| Meldet das Gerät einen Moduswechsel? | **Ja, über Tag 0xc1** in der Antwort auf die sekündliche Statusabfrage (`c1 01`): **1 = AUDIO I/F, 2 = MIC PRE, 3 = MIXER**. Das Panel merkt den Wechsel also mit bis zu etwa 1 s Verzug. Reihenfolge der Taste: AUDIO I/F → MIXER → MIC PRE → AUDIO I/F. Beim Wechsel nach MIXER und nach AUDIO I/F schreibt das Panel das komplette Routing des neuen Modus, bei MIC PRE nichts | 10_11 (4 Durchläufe, FW 2.00) |
| Save into the unit | **global `a2 01`**, eine einzige Nachricht, keine besondere Antwort des Geräts | 95 |

## Nachrichtenaufbau

Vorläufig, abgeleitet aus dem Init-Mitschnitt `~/tascam-data/init-erstinstallation-2026-12-21-2127.pcapng` (Host, usbmon4, Adresse 3).
Inhalt: t = 0–60 s Windows-Klassentreiber, ab etwa 400 s Installation des TASCAM-Treibers V4.00 (nur Audio-Streams, kein Vendor-Verkehr), ab t = 742 s Settings Panel offen, bis 781 s.

**Die Nutzdaten sind eine Folge von Elementen `Tag, Typ, Wert`:**

| Typ | Wert |
|---|---|
| `01` | kein Wert. In OUT ist das eine Leseanfrage, z. B. `31 01 18 01 1a 01 …` |
| `02` | 1 Byte |
| `03` | 2 Byte, little endian |
| `04` | 4 Byte, little endian, z. B. `18 04 80 bb 00 00` = 48000 (Samplerate) |
| `05` | Text: Längenbyte, dann ASCII |

- **Adressierung wie beim US-16x08:** `61 02 <Block>` und `62 02 <Kanal>`, dann die Parameter-Elemente. Der Kanal läuft 0x01–0x14 (1–20).
  Bisher gesehene Blöcke: `01`–`05`, Details im Abschnitt „Panelstart“. `04` sind die Kanalzüge 1–20.
- **Parameter-IDs:** 0x81 = Fader ist **belegt** (fw102/20). 0x82 = Pan, 0x83 = Mute, 0x85 = Phase wie beim US-16x08 sind vermutet und mit den Mitschnitten 25–28 zu belegen.
- **`71 01`** steht vor fast jeder OUT-Nachricht und wird allein 1502 Mal gesendet. Vermutlich ist das die Meter- bzw. Statusabfrage, deren Antwort danach per 0x1E abgeholt wird.
- **IN-Antwort (0x1E):** beginnt immer mit `a1 03 01 00`, danach Elemente. Meter: `61 02 04 62 02 <Kanal> 72 03 <u16>`.
- **Geräteinfo** (kommt in den IN-Antworten kurz nach der ersten Leseanfrage `31 01 18 01 1a 01 1b 01 c1 01 …`, vermutlich auf `31`):
  `32 03 0x0066` (= 102), `33 03 0x0033` (= 51), `34` „US-20x20“, `35` „Nov 13 2015“, `36` „13:36:03“.
  Firmware-Version 1.02 mit Build-Datum, im Panel bestätigt.
- **Tag `12 05`:** Das Gerät liefert eigene Debug-Ausgaben als Text, z. B. `..\src\device\usbaudio.c:3205:cmd=0x8a, type=0x2, data=0x1, size=0x1` und `ERROR`-Zeilen.
  Darin stehen interne Befehlsnummern und Typen, die beim Entschlüsseln helfen können.

## Panelstart (Firmware 1.02, Mitschnitt `mitschnitte/fw102/01_start_panel_oeffnen.pcapng`)

Das Panel öffnete bei t = 0,24 s. Der Start umfasst 121 OUT-Nachrichten bis t = 3,6 s, danach folgt der Leerlauf.
Zum Vergleich der Leerlauf (`fw102/00_leerlauf.pcapng`): etwa 44/s `71 01` (Meter) und 1/s `31 01 18 01 1a 01 1b 01 71 01 c1 01` (Status, Geräteinfo, Samplerate).

1. **Globale Elemente:** `19 02 01` und `8a 02 01`. Die Debug-Ausgabe des Geräts nennt `cmd=0x8a, type=0x2, data=0x1`. Vermutlich meldet sich das Panel damit an, das ist offen.
2. **Routing schreiben** (korrigiert nach 80–83; früher hier als „Lesen“ gedeutet, weil die Elemente Typ 01 haben):
   - Ausgänge 1–20: `61=03 62=<n> 41? 61=01 62=<n> 42? 43?`, also Ausgang n ← COMPUTER n. Der Block wird zweimal begonnen
   - AUX-Sends: `61=04 62=<Kanal> 41? 61=05 62=<AUX> 42? 44=01 45=81 46?` für jeden Kanal 1–20 und AUX 1–4
   - dasselbe mit Quelle `61=02 62=01` und `45=00` für AUX 1–4, vermutlich die AUX MASTER (Startwert 0 dB), siehe 53
   - Wirklich gelesen werden nur die globalen Tags 0x18, 0x1a, 0x1b, 0x31, 0xc1. `d5?` folgt direkt auf die Reverb-Werte und ist vermutlich ebenfalls kein Lesen, siehe 61
3. **Schreiben:** Das Panel schreibt danach den kompletten Mixer-Zustand ins Gerät. Alle 20 Kanäle haben dieselben Werte.

| Block | Tag | geschriebener Wert | Vermutung (zu belegen) |
|---|---|---|---|
| 04 (Kanalzug 1–20) | 0x81 | 0 | **Fader, belegt durch 20:** 0 = 0 dB |
| 04 | 0x82, 0x83, 0x85 | 0 | Pan, Mute, Phase (wie US-16x08) |
| 04 | 0x51 | 1, 2, 3, 4 | **EQ-Band-Auswahl**, danach folgen die Werte des Bandes |
| 04 | 0x52 | 0x0c (12) | EQ-Gain, 12 = 0 dB bei ±12 dB? |
| 04 | 0x53 | 0x05 / 0x0e / 0x1b / 0x2f je Band | EQ-Frequenz (Index in eine Tabelle) |
| 04 | 0x54 | 0xff bei Band 1/4, 0x02 bei Band 2/3 | EQ-Q (0xff = Shelf ohne Q) |
| 04 | 0x55 | 0 | EQ ein/aus pro Band? |
| 04 | 0x91–0x97 | 0, 0x0a, 2, 1, 0, 1, 0 | Kompressor (an/aus, Threshold, Ratio, Attack, Release, Gain, …) |
| 05 (1–4) | 0x44 / 0x45 | 1 / 0x81, etwa 20 Mal je Bus | AUX 1–4: Sends je Quellkanal? |
| 02 (1–2) | 0x81 / 0x83 | 0x81 / 0 | Stereo Master L/R? 0x81 = −∞ (belegt in 21 für Kanal-Fader), das passt zur Werkseinstellung „Master auf −∞“ |
| global | 0x47–0x4a | 0x81, 1, 1, 0 | **geklärt:** Reverb RETURN, Reverb an, Computer Out to Stereo BUS, Mixer True Bypass (60, 60b, 84, 93). Nicht an Kanal 20 gebunden |
| global | 0xd1–0xd4 | 1, 0x5a, 0x1b, 0x14 | **geklärt:** Reverb-Typ, PRE DELAY, REVERB TIME, DIFFUSION (61, 61b–61g) |

**Folge für Linux:** Beim Öffnen überschreibt das Panel den Gerätezustand mit seinem eigenen. Ein Linux-Treiber muss deshalb nicht auf das Panel Rücksicht nehmen, und umgekehrt ist der Gerätezustand nach jedem Panelstart der des Panels.

## Firmware-Vergleich 1.02 ↔ 2.00 (Mitschnitte `fw102/01` und `fw200/01_start_panel_oeffnen.pcapng`)

- **Versionsmeldung:** Tag 0x32 = Version × 100 (1.02 → 102, 2.00 → 200 = 0x00c8). Tag 0x33 = Build-Nummer (0051 bzw. **0053**, das Panel zeigt „2.00 0053“).
  Build-Datum 1.02: „Nov 13 2015 13:36:03“, 2.00: „Aug 30 2016 08:37:07“.
- **Panelstart inhaltlich gleich:** Es gibt dieselben Lese- und Schreibelemente in derselben Reihenfolge.
  Das Panel liest jeden Kanal zweimal. In 2.00 fehlte einmal eine Leseanfrage (Kanäle 18–20 im ersten Durchgang), vermutlich wegen des Timings, nicht wegen der Firmware.
  Einziger Unterschied beim Schreiben: Fader Kanal 1 = 0xf6, weil er nach Mitschnitt 20 auf −10 dB stand. Das bestätigt: **Das Panel schreibt beim Start seinen eigenen gespeicherten Zustand.**
- **Leerlauf:** Unverändert etwa 44/s `71 01` und 1/s die Statusabfrage.
- **Ergebnis: Das Protokoll ist für beide Firmware-Versionen gleich.** Ein Linux-Treiber muss sie nicht unterscheiden.

## Parameter

| Parameter | Kanal-/Bus-Kodierung | ID | Wertebereich / Umrechnung | Beleg |
|---|---|---|---|---|
| Fader | Block `61 02 04`, Kanal `62 02 01`–`14` | **0x81**, Typ 02 | **int8, 1 Schritt = 1 dB**: 0x00 = 0 dB, 0xff = −1 dB, 0xf6 = −10 dB. **−∞ = 0x81 (−127), belegt.** **Bereich −96 … +6 dB (0xa0 … 0x06), belegt.** Unterhalb von etwa −60 dB rastet das Panel in 4-dB-Schritten (−96, −92, −88, … −60), darüber in 1-dB-Schritten. Der Schritt unter −96 ist −∞. Beim Ziehen sendet das Panel die Zwischenwerte einzeln, bei schneller Bewegung mit Lücken. Auf Firmware 1.02 und 2.00 gleich. **Kanalnummer = 1-basiert, belegt** für 1, 2 (0x02) und 20 (0x14). Doppelklick im Panel = 0 dB | fw102/20, 21, 22, 23, 24 (FW 2.00) |
| Pan | Block `61 02 04`, Kanal `62 02 01`–`14` | **0x82**, Typ 02 | **int8, belegt:** C = 0, L20 = −127 (0x81), R20 = +127 (0x7f). Das Panel hat 41 Stufen, Wert = gerundet (Stufe × 127/20): 6, 13, 19, 25, 32, 38, 44, 51, 57, … 121, 127. Links negativ, rechts positiv. Doppelklick im Panel = Mitte | 25, 25b, 26 (FW 2.00) |
| Mute | Block `61 02 04`, Kanal `62 02 01`–`14` | **0x83**, Typ 02 | **belegt:** 1 = stumm, 0 = offen | 27, 27b (FW 2.00) |
| Phase | Block `61 02 04`, Kanal `62 02 01`–`14` | **0x85**, Typ 02 | **belegt:** 1 = invertiert. 0 = normal (Startwert beim Panelstart, siehe 01) | 28c, fw200/01 (FW 2.00) |
| Solo im Modus MIXER | Block `61 02 04`, Kanal `62 02 01`–`14` | **0x84**, Typ 02 | **belegt** (Kanal 1): 1 = an, 0 = aus. Anders als im Modus AUDIO I/F geht nur diese eine Nachricht an den Solo-Kanal, die anderen Kanäle werden nicht stummgeschaltet. Beim ersten Wechsel nach MIXER sendete das Panel 0x84 = 0 an alle 20 Kanäle, bei den drei weiteren nicht mehr | 12, 12b, 10_11 (FW 2.00) |
| Internal Sample Rate (Modus MIXER) | global: `17 04 <Hz, u32 LE>` | **0x17**, Typ 04 | **belegt** für 44100 und 48000, der Status 0x18 folgt innerhalb von etwa 1 s. Das Panel bietet außerdem 88,2 / 96 / 176,4 / 192 kHz an (nicht gemessen). In AUDIO I/F ist das Feld gesperrt, dort gilt der UAC2-Request (siehe Samplerate) | 13, 13b, 10_11 (FW 2.00) |
| Solo | – | **kein eigenes Kommando** (Modus AUDIO I/F) | **belegt:** SOLO Kanal 1 an → das Panel sendet 0x83 = 1 (Mute) an die Kanäle 2–20, SOLO aus → 0x83 = 0 an dieselben Kanäle. An den Solo-Kanal selbst geht nichts. Ein Linux-Treiber muss Solo also selbst über Mute nachbilden und die vorherigen Mutes merken. Im Modus MIXER gibt es dagegen 0x84, siehe dort | 28, 28b (FW 2.00) |
| Link | Block `61 02 04`, Kanal `62 02 01`–`14` | **0x96**, Typ 02 | **belegt:** 1 = nicht verbunden, 2 = linker (ungerader) Kanal, 3 = rechter (gerader) Kanal eines Paares. Das Panel sendet dabei für beide Kanäle den ganzen Kompressorblock 0x91–0x97. Ob das Gerät 0x96 auch einzeln annimmt, ist offen. Mit gleichen Ausgangswerten beider Kanäle geprüft; ob bei verschiedenen Werten auch Fader, EQ usw. angeglichen werden, zeigte dieser Mitschnitt nicht | 29, 29b (FW 2.00) |
| EQ an/aus | Block `61 02 04`, Kanal `62 02 01`–`14`, Band `51 02 01`–`04` | **0x55**, Typ 02 | **belegt:** 1 = an, 0 = aus (Startwert). Das Panel sendet alle 4 Bänder komplett (0x51–0x55), jeweils mit demselben 0x55 | 30 (FW 2.00) |
| Abfrage zum gewählten Kanal | Block `61 02 04`, Kanal `62 02 <Kanal>` | **`b1 01`** | etwa 9-mal pro Sekunde, solange ein Kanal über seine Namenstaste ausgewählt ist. Das Gerät antwortet mit **Tag 0xb2** (Typ 03, u16) für diesen Kanal, wie beim US-16x08 (dort Kompressor-Reduktion GR). **Umrechnung belegt:** linearer Verstärkungsfaktor, Reduktion in dB = 20·log10(Wert / 32767), in Ruhe 32765 = 0 dB. Gemessen an Kanal 9 mit Threshold −32, Ratio inf:1: 17166 / 8587 / 4302 / 2156 = −5,6 / −11,6 / −17,6 / −23,6 dB bei −26 / −20 / −14 / −8 dBFS | 30, 40, 97d (FW 2.00) |
| EQ Gain/Freq/Q je Band | Block `61 02 04`, Kanal `62 02 <Kanal>`, dann immer das ganze Band: `51 02 <Band> 52 02 <Gain> 53 02 <Freq> 54 02 <Q> 55 02 <an>` | **0x51** Band, **0x52** Gain, **0x53** Frequenz, **0x54** Q | **belegt.** Band 1 = LOW, 2 = LOW MID, 3 = HIGH MID, 4 = HIGH (3 über Gain, 4 über Frequenz gemessen). Gain = dB + 12 (0 = −12 dB, 12 = 0 dB, 24 = +12 dB). Frequenz = Index 0–63 in die Tabelle unten; LOW nutzt 0–31, HIGH ab 32 (bis 59 gemessen), LOW MID 0–63. Q = Index 0–6: 0,25 / 0,5 / 1 / 2 / 4 / 8 / 16, also 2^(x−2); der Kommentar in `mixer_us16x08.c` nennt die umgekehrte Richtung. Bei LOW und HIGH immer 0xff. **Bei ausgeschaltetem EQ sendet das Panel Änderungen nicht**, sondern erst beim Einschalten alle Bänder | 31, 31b, 31c, 32b–32d, 33, 34 (FW 2.00) |
| EQ LCF (Low Cut) | wie EQ, Band 1 | **0x52** = 0xff | **belegt:** kein eigenes Tag. LCF an = Gain des Bandes LOW auf 0xff, Frequenz bleibt | 35 (FW 2.00) |
| Kompressor | Block `61 02 04`, Kanal `62 02 <Kanal>`, dann immer der ganze Block `91 … 97` | **0x91** Threshold, **0x92** Ratio, **0x93** Attack, **0x94** Release, **0x95** Gain, **0x96** Link (siehe dort), **0x97** an/aus | **belegt.** Threshold int8 in dB, −32 (0xe0) … 0. Ratio = Verhältnis × 10: 10, 11, 13, 15, 17, 20, 25, 30, 35, 40, 50, 60, 80, 160, 255 (= inf:1). Attack u8 in ms, 2 … 200. Release u8 in 10 ms, 1 … 100 (= 10 … 1000 ms). Gain u8 in dB, 0 … 20. 0x97: 1 = an, 0 = aus | 40, 41, 42, 43, 44, 45 (FW 2.00) |
| AUX 1–4 Send und Pre/Post | **eine** Nachricht: Quelle `61 02 04 62 02 <Kanal> 41 01`, Ziel `61 02 05 62 02 <AUX 1–4> 42 01`, dann `44 02 <Modus> 45 02 <Pegel> 46 01` | **0x44** Modus, **0x45** Pegel | **belegt:** Modus 1 = aus (PRE und POST unbeleuchtet), 2 = PRE, 3 = POST. Pegel int8 in dB bis +6, −∞ = 0x81. Modus und Pegel werden immer zusammen gesendet. Gemessen: Kanal 1, AUX 1 und 4 | 50, 51, 51b, 52 (FW 2.00) |
| AUX MASTER | wie AUX-Send, aber Quelle `61 02 02 62 02 01 41 01` | **0x44** = 1, **0x45** Pegel | **belegt** für AUX 2: int8 in dB (0 … −13 gemessen), 0x44 bleibt 1 | 53 (FW 2.00) |
| Reverb an/aus und RETURN | global, ohne `61/62`: `47 02 <Pegel> 48 02 <an>` | **0x47** RETURN, **0x48** an/aus | **belegt:** 0x47 int8 in dB, −∞ = 0x81; 0x48 1 = an, 0 = aus. Beide werden immer zusammen gesendet | 60, 60b (FW 2.00) |
| Reverb-Typ und -Parameter | global: `d1 02 … d2 02 … d3 02 … d4 02 … d5 01` | **0xd1** Typ, **0xd2** PRE DELAY, **0xd3** REVERB TIME, **0xd4** DIFFUSION | **belegt:** Typ 1 = HALL, 2 = ROOM, 3 = LIVE, 4 = STUDIO, 5 = PLATE. PRE DELAY u8 in ms (max. 0xfa = 250). REVERB TIME u8 in 0,1 s (max. 0x64 = 10 s). DIFFUSION u8, max. 100. Immer alle vier Werte plus `d5 01`, das vermutlich die Übernahme auslöst. Beim Typwechsel folgen 0x47/0x48. Vorgaben je Typ (ms / 0,1 s / Diffusion): HALL 90/27/20, ROOM 25/14/60, LIVE 6/26/50, STUDIO 60/4/70, PLATE 42/27/50 | 61, 61b–61g (FW 2.00) |
| Stereo Master Fader | Block `61 02 02`, `62 02 01` = L, `62 02 02` = R | **0x81**, Typ 02 | **belegt:** int8 in dB wie beim Kanalfader, bis +6 (0x06), −∞ = 0x81. Das Panel sendet L und R immer mit demselben Wert | 70 (FW 2.00) |
| Stereo Master Mute | wie Master-Fader | **0x83**, Typ 02 | **belegt:** 1 = stumm, an L und R. 0 = offen (Startwert, siehe 01) | 70b, fw200/01 (FW 2.00) |
| Output-Routing | Quelle: `61 02 <Quellblock> 62 02 <Nr> 41 01`, dann Ziel: `61 02 01 62 02 <Ausgang> 42 01 43 01`, alles in **einer** Nachricht | **0x41** (Quelle), **0x42/0x43** (Ziel), alle Typ 01 | **belegt, gleiches Schema wie `route_msg` im US-16x08.** Quellblock 0x02 = MASTER (1 = L, 2 = R), 0x05 = AUX (1–4), 0x03 = COMPUTER (1–20). Ausgang 1–10 = LINE OUT 1–10, 11/12 = COAX L/R, 13–20 = OPT 1–8. Gemessen: Ausgang 1, 10, 20; Quelle MASTER L, AUX 1, AUX 4, COMPUTER 20. Achtung: Typ 01 bedeutet hier **nicht** „lesen“ | 80, 81, 82, 83 (FW 2.00) |
| Computer Out to Stereo BUS | global, ohne `61/62` | **0x49**, Typ 02 | **belegt:** 1 = an, 0 = aus | 84, 84b (FW 2.00) |
| Mixer True Bypass | global, ohne `61/62` | **0x4a**, Typ 02 | **belegt:** 1 = an, 0 = aus (Seite INTERFACE) | 93, 93b (FW 2.00) |
| Clock-Quelle | global: `19 02 <Quelle>`, bei OPTICAL zusätzlich `87 02 <Art>` | **0x19**, **0x87** | **belegt:** 0x19: 1 = INTERNAL, 2 = WORD, 3 = COAXIAL, 4 = OPTICAL. 0x87: 0 = „TASCAM Auto Mode“ und „44.1–96 kHz“ (im Kommando kein Unterschied), 1 = „176.4/192 kHz“ | 90, 90b–90f (FW 2.00) |
| Clock-Status (nur lesen) | Antwort auf die Statusabfrage | **0x1a**, **0x1b**, **0x18** | 0x1a = aktive Quelle (wie 0x19), 0x1b: 1 = eingerastet, 0 = „Unlocked“ (Panelanzeige bei WORD ohne Signal; auch bei COAXIAL und OPTICAL ohne Signal 0), 0x18 = Samplerate in Hz (u32). Für alle vier Quellen gemessen. **Achtung:** `tascam_dekoder.py --in` verwirft die meisten Statusantworten, weil deren 64 Bytes mitten in einem Element enden; mit tshark (`usb.control.Response contains 18:04`) sind sie vollständig | 90, 90b–90f (FW 2.00) |
| Samplerate (AUDIO I/F) | **kein Vendor-Kommando**, sondern UAC2-Standard: `bmRequestType 0x21, bRequest 0x01 (CUR), wValue 0x0100, wIndex 0x0100` (Clock Source 1), 4 Byte | u32 LE in Hz | **belegt** für 44100 und 48000: Der Treiber sendet beim Start der Wiedergabe zuerst 44100, dann 48000, jeweils gefolgt von SET_INTERFACE. Das bloße Umstellen im Windows-Dialog sendet nichts. **Offen:** Trotz Windows-Format 96 kHz ging auch bei Wiedergabe nur 48000 ans Gerät, Ursache ungeklärt | 92, 92b–92d (FW 2.00) |
| Meter Kanal (nur lesen) | Antwort: Block `61 02 04`, Kanal `62 02 <Kanal>`, dann `72 03 <u16 LE>` | **0x72** | **belegt** an Kanal 9: linearer Spitzenwert, dBFS = 20·log10(Wert / 32767). Von −60 bis −6 dBFS linear, konstant 0,2 dB unter dem ausgegebenen Pegel (analoge Schleife LINE OUT 3 → LINE IN 9). Der Abgriff liegt **vor dem Fader** (Fader auf −∞ ändert nichts) und **hinter dem Kompressor**. Auch der USB-Aufnahmekanal 9 liegt hinter dem Kompressor (98c). Lage zum EQ und die Master-Meter (Block 02) sind nicht gemessen | 97, 97b–97d (FW 2.00) |
| Coax-Format | global, ohne `61/62` | **0x86**, Typ 02 | **belegt:** 1 = S/PDIF, 2 = AES/EBU | 91, 91b (FW 2.00) |
| Save into the unit | global, ohne `61/62`: `a2 01` | **0xa2**, Typ 01 | **belegt:** genau eine Nachricht ohne Wert, vorher und nachher werden keine Einstellungen übertragen. Das Gerät speichert also seinen eigenen aktuellen Zustand. Achtung: Typ 01 bedeutet hier **nicht** „lesen“. **Gespeicherte Werte überstehen Aus- und Einschalten, belegt** für Kompressor Kanal 9 (Threshold −32, inf:1) und Routing (LINE OUT 3 ← COMPUTER 1), gemessen am Ton ohne Panel und ohne Vendor-Requests: −31,85 dBFS vor und nach dem Neustart, ohne wirksamen Kompressor −12,2 dBFS. Nicht geprüft: ob das Gerät ungespeicherte Änderungen beim Ausschalten verwirft | 95, 95b, 98–98g (FW 2.00, MIXER und AUDIO I/F) |
| Panel schließen | – | **kein Kommando** | Die Abfragen enden einfach | 02 (FW 2.00) |

### EQ-Frequenztabelle (Tag 0x53, Hz)

Abgelesen aus dem Panel, je Index eine Anzeige und ein gesendeter Wert. Beleg: 32c (0–63), 31c (0–31), 34 (32–59).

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
