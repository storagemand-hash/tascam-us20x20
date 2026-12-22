# TASCAM US-20x20: USB-Schnittstelle

Diese Datei beschreibt, wie man Mixer, Routing, Clock und Anzeigen des US-20x20 über USB steuert und ausliest. Sie richtet sich an alle, die einen Treiber oder ein Steuerprogramm schreiben wollen.

Grundlage sind Mitschnitte des Windows Settings Panels V4.00 mit Firmware 2.00 (Stand 21.12.2026). Firmware 1.02 verhält sich beim Panelstart und beim Fader gleich. Eine offizielle Beschreibung gibt es nicht. Was nicht gemessen ist, steht ausdrücklich dabei. Die Belege zu jedem Parameter stehen in `protocol.md`.

**Inhalt**

1. [Das Wichtigste in Kürze](#1-das-wichtigste-in-kürze)
2. [Das USB-Gerät](#2-das-usb-gerät)
3. [Nachrichten senden und empfangen](#3-nachrichten-senden-und-empfangen)
4. [Adressierung](#4-adressierung)
5. [Kanalzug](#5-kanalzug)
6. [Stereo-Master](#6-stereo-master)
7. [AUX-Wege](#7-aux-wege)
8. [Reverb](#8-reverb)
9. [Ausgangs-Routing](#9-ausgangs-routing)
10. [Clock, Samplerate und weitere Geräteeinstellungen](#10-clock-samplerate-und-weitere-geräteeinstellungen)
11. [Im Gerät speichern](#11-im-gerät-speichern)
12. [Status und Meter lesen](#12-status-und-meter-lesen)
13. [Verhalten je Betriebsart](#13-verhalten-je-betriebsart)
14. [Hinweise für einen Treiber](#14-hinweise-für-einen-treiber)
15. [Was noch offen ist](#15-was-noch-offen-ist)
16. [Alle Tags auf einen Blick](#16-alle-tags-auf-einen-blick)

---

## 1. Das Wichtigste in Kürze

- **Audio und MIDI** laufen über normale USB-Klassen (UAC2, MIDI 1.0).
- **Der Mixer** wird über Vendor-Requests auf Endpoint 0 gesteuert: Senden mit `0x1D`, Lesen mit `0x1E`.
- Eine Nachricht ist eine Kette kleiner Elemente aus **Tag, Typ und Wert**.
- **Mixer-Einstellungen lassen sich nach heutigem Wissen nicht auslesen.** Lesbar sind Betriebsart, Clock, Samplerate, Firmware und Meter. Ein Programm muss sich den Mixer-Zustand selbst merken.
- Änderungen wirken sofort. Dauerhaft werden sie mit dem Kommando `a2 01`.

Beispiel: Fader von Kanal 20 auf −10 dB.

```
61 02 04   62 02 14   81 02 f6
Kanalzüge  Kanal 20   Fader = −10
```

---

## 2. Das USB-Gerät

| Eigenschaft | Wert |
|---|---|
| USB-ID | `0644:8053` (TEAC Corp., „US-20x20“) |
| USB-Version | 3.0, läuft auch an USB 2.0 |
| Seriennummer | keine („no serial number“) |

| Interface | Aufgabe | Endpoints |
|---|---|---|
| 0 | Audio-Steuerung: Clock Source 1 und Terminals, keine Mixer- oder Lautstärke-Units | EP 0 |
| 1 | Aufnahme | `0x83` IN, isochron |
| 2 | Wiedergabe | `0x07` OUT, isochron; `0x85` IN, Feedback |
| 3 | Audio-Steuerung für MIDI | – |
| 4 | MIDI | `0x02` OUT, `0x81` IN |

**Audioformate** (Aufnahme und Wiedergabe gleich, 24 Bit in 3 Bytes):

| Altsetting | Kanäle | Hinweis |
|---|---|---|
| 0 | – | Stream aus |
| 1 | 20 | nur bis 96 kHz sinnvoll, für mehr reicht die Paketgröße nicht |
| 2 | 12 | dieses Format nutzte der Windows-Treiber in den Messungen |

Ein eigenes Vendor-Interface gibt es nicht. Die Mixer-Kommandos gehen über Endpoint 0 direkt an das Gerät.

---

## 3. Nachrichten senden und empfangen

### Requests

| | Senden | Lesen |
|---|---|---|
| `bmRequestType` | `0x40` | `0xC0` |
| `bRequest` | `0x1D` | `0x1E` |
| `wValue`, `wIndex` | 0, 0 | 0, 0 |
| Länge | so lang wie die Nachricht, das Panel sendet höchstens 64 Bytes | 64 Bytes |

Lesen geht in zwei Schritten: Erst wird mit `0x1D` eine Abfrage gesendet, dann wird mit `0x1E` die Antwort geholt.

### Aufbau einer Nachricht

Jedes Element beginnt mit einem Byte **Tag** (was) und einem Byte **Typ** (wie lang der Wert ist).

| Typ | Wert | Beispiel |
|---|---|---|
| `01` | keiner | `71 01` |
| `02` | 1 Byte | `83 02 01` |
| `03` | 2 Bytes, little endian | `72 03 41 01` = 321 |
| `04` | 4 Bytes, little endian | `17 04 80 bb 00 00` = 48000 |
| `05` | Text: 1 Byte Länge, dann ASCII | `34 05 08 …` = „US-20x20“ |

Mehrere Elemente stehen einfach hintereinander. Eine Prüfsumme oder ein Endezeichen gibt es nicht.

> **Vorsicht bei Typ `01`:** Er bedeutet nicht immer „lesen“. Beim Routing (`41`, `42`, `43`) und beim Speichern (`a2`) löst er eine Aktion aus.

### Wertformate

| Bezeichnung | Bedeutung |
|---|---|
| **dB** | 1 Byte mit Vorzeichen, 1 Schritt = 1 dB. `00` = 0 dB, `f6` = −10 dB, `06` = +6 dB. **`81` = −∞** |
| **u8** | 1 Byte ohne Vorzeichen |
| **an/aus** | `01` = an, `00` = aus |

Alle Beispiele unten sind Bytes aus echten Mitschnitten. Weggelassen ist nur die Meter-Abfrage `71 01`, die das Panel fast jeder Nachricht voranstellt.

---

## 4. Adressierung

Die meisten Kommandos beginnen mit einer Adresse aus **Block** (`61`) und **Nummer** (`62`). Nummern zählen ab 1.

| Block | Bedeutung | Nummern |
|---|---|---|
| `01` | Ausgänge | 1–20 |
| `02` | Stereo-Master | 1 = L, 2 = R |
| `03` | Signale vom Computer | 1–20 |
| `04` | Kanalzüge (Eingänge) | 1–20 |
| `05` | AUX-Busse | 1–4 |

| Kanalzug | Eingang | Ausgang gleicher Nummer |
|---|---|---|
| 1–2 | MIC/INST 1–2 | LINE OUT 1–2 |
| 3–8 | MIC/LINE 3–8 | LINE OUT 3–8 |
| 9–10 | LINE IN 9–10 | LINE OUT 9–10 |
| 11–12 | COAX L/R | COAX L/R |
| 13–20 | OPTICAL 1–8 | OPTICAL 1–8 |

**Globale Einstellungen** wie Reverb oder Clock haben keine Adresse, ihr Tag steht allein.

---

## 5. Kanalzug

Alle Kommandos beginnen mit `61 02 04 62 02 <Kanal>`.

### 5.1 Fader, Pan, Schalter

| Parameter | Tag | Werte | Startwert |
|---|---|---|---|
| Fader | `81` | dB, −96 … +6, `81` = −∞ | 0 dB |
| Pan | `82` | mit Vorzeichen: −127 = ganz links, 0 = Mitte, +127 = ganz rechts | 0 |
| Mute | `83` | an/aus | aus |
| Solo, nur in der Betriebsart MIXER | `84` | an/aus | aus |
| Phase | `85` | 1 = invertiert, 0 = normal | 0 |

„Startwert“ ist hier und im Folgenden der Wert, den das Panel beim ersten Mitschnitt schrieb.

- Das Panel kennt 41 Pan-Stufen (L20 … C … R20) und sendet Stufe × 127 / 20, gerundet.
- **Solo in AUDIO I/F** hat kein Kommando. Das Panel schaltet dort alle anderen Kanäle stumm (siehe Abschnitt 14).

```
61 02 04 62 02 14 81 02 f6      Kanal 20: Fader −10 dB
61 02 04 62 02 01 82 02 81      Kanal 1:  Pan ganz links
61 02 04 62 02 01 83 02 01      Kanal 1:  Mute an
61 02 04 62 02 01 84 02 01      Kanal 1:  Solo an (MIXER)
61 02 04 62 02 01 85 02 01      Kanal 1:  Phase invertiert
```

### 5.2 Equalizer

Der EQ hat vier Bänder. Das Panel sendet immer **ein ganzes Band am Stück**:

`51 02 <Band> 52 02 <Gain> 53 02 <Frequenz> 54 02 <Q> 55 02 <an/aus>`

| Parameter | Tag | Werte |
|---|---|---|
| Band | `51` | 1 = LOW, 2 = LOW MID, 3 = HIGH MID, 4 = HIGH |
| Gain | `52` | dB + 12: `00` = −12 dB, `0c` = 0 dB, `18` = +12 dB |
| Frequenz | `53` | Index in die Tabelle unten |
| Q | `54` | 0–6 = 0,25 / 0,5 / 1 / 2 / 4 / 8 / 16. Bei LOW und HIGH immer `ff` |
| EQ an/aus | `55` | an/aus, in allen vier Bändern gleich |

| Band | Frequenz-Index | Startwerte |
|---|---|---|
| LOW | 0–31 (32 Hz – 1,6 kHz) | 0 dB, Index 5 (80 Hz) |
| LOW MID | 0–63 (32 Hz – 18 kHz) | 0 dB, Index 14 (300 Hz), Q 1 |
| HIGH MID | wie LOW MID, nicht einzeln gemessen | 0 dB, Index 27 (1,2 kHz), Q 1 |
| HIGH | ab 32 (1,7 kHz), gemessen bis 59 (14 kHz) | 0 dB, Index 47 (5 kHz) |

- **Low Cut (LCF)** hat kein eigenes Tag. Er ist an, wenn im Band LOW der Gain auf `ff` steht.
- **EQ einschalten:** Das Panel sendet alle vier Bänder mit `55 02 01`. Solange der EQ aus ist, sendet es Änderungen gar nicht.

```
61 02 04 62 02 01 51 02 02 52 02 0c 53 02 3f 54 02 02 55 02 01      Kanal 1: LOW MID, 0 dB, 18 kHz, Q 1, EQ an
61 02 04 62 02 01 51 02 01 52 02 ff 53 02 05 54 02 ff 55 02 01      Kanal 1: Low Cut an, 80 Hz
```

**Frequenztabelle in Hz** (Index = Zeile + Spalte)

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

### 5.3 Kompressor und Link

Auch hier sendet das Panel immer den **ganzen Block** `91` bis `97`.

| Parameter | Tag | Werte | Startwert |
|---|---|---|---|
| Threshold | `91` | dB, −32 (`e0`) … 0 | 0 dB |
| Ratio | `92` | Verhältnis × 10, nur die Stufen unten | 1,0:1 |
| Attack | `93` | u8 in ms, 2 … 200 | 2 ms |
| Release | `94` | u8 in 10 ms, 1 … 100 (10 … 1000 ms) | 10 ms |
| Gain | `95` | u8 in dB, 0 … 20 | 0 dB |
| Link | `96` | 1 = nicht verbunden, 2 = linker Kanal, 3 = rechter Kanal | 1 |
| Kompressor an/aus | `97` | an/aus | aus |

| Ratio | 1,0 | 1,1 | 1,3 | 1,5 | 1,7 | 2 | 2,5 | 3 | 3,5 | 4 | 5 | 6 | 8 | 16 | inf |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Byte (dezimal) | 10 | 11 | 13 | 15 | 17 | 20 | 25 | 30 | 35 | 40 | 50 | 60 | 80 | 160 | 255 |

**Link** verbindet einen ungeraden Kanal mit dem folgenden geraden, etwa 1 und 2. Das Panel sendet dafür beide Kompressorblöcke in einer Nachricht, den ungeraden mit `96 02 02`, den geraden mit `96 02 03`.

```
61 02 04 62 02 01 91 02 00 92 02 0a 93 02 02 94 02 01 95 02 00 96 02 01 97 02 01      Kanal 1: Kompressor an, Startwerte
```

---

## 6. Stereo-Master

Adresse: `61 02 02 62 02 01` für links, `62 02 02` für rechts. Das Panel setzt immer beide Seiten auf denselben Wert.

| Parameter | Tag | Werte | Startwert |
|---|---|---|---|
| Fader | `81` | dB bis +6, `81` = −∞ | −∞ |
| Mute | `83` | an/aus | aus |

```
61 02 02 62 02 01 81 02 06 61 02 02 62 02 02 81 02 06      Master auf +6 dB
61 02 02 62 02 01 83 02 01 61 02 02 62 02 02 83 02 01      Master stumm
```

---

## 7. AUX-Wege

Ein AUX-Kommando nennt erst die Quelle, dann den Zielbus, dann die Einstellung, alles in **einer** Nachricht:

`<Quelle> 41 01   61 02 05 62 02 <AUX 1–4> 42 01   44 02 <Abgriff> 45 02 <Pegel> 46 01`

| Zweck | Quelle | Abgriff `44` | Pegel `45` | Startwert |
|---|---|---|---|---|
| **AUX-Send** eines Kanals | `61 02 04 62 02 <Kanal>` | 1 = aus, 2 = PRE, 3 = POST | dB bis +6, `81` = −∞ | aus, −∞ |
| **AUX MASTER** eines Busses | `61 02 02 62 02 01` | immer 1 | dB | 0 dB |

Abgriff und Pegel werden immer zusammen gesendet. AUX 1 speist zugleich den Reverb.

```
61 02 04 62 02 01 41 01 61 02 05 62 02 01 42 01 44 02 02 45 02 81 46 01      Kanal 1 → AUX 1: PRE, −∞
61 02 04 62 02 01 41 01 61 02 05 62 02 01 42 01 44 02 01 45 02 06 46 01      Kanal 1 → AUX 1: Abgriff aus, Pegel +6 dB
61 02 02 62 02 01 41 01 61 02 05 62 02 02 42 01 44 02 01 45 02 f3 46 01      AUX MASTER 2: −13 dB
```

---

## 8. Reverb

Globale Einstellungen ohne Adresse, in zwei Gruppen. Das Panel sendet jede Gruppe vollständig.

**Klang:** `d1 02 <Typ> d2 02 <Pre Delay> d3 02 <Zeit> d4 02 <Diffusion> d5 01`

| Parameter | Tag | Werte |
|---|---|---|
| Typ | `d1` | 1 = HALL, 2 = ROOM, 3 = LIVE, 4 = STUDIO, 5 = PLATE |
| Pre Delay | `d2` | u8 in ms, bis 250 |
| Reverb Time | `d3` | u8 in 0,1 s, bis 100 (10 s) |
| Diffusion | `d4` | u8, bis 100 |
| Abschluss | `d5` | ohne Wert, steht immer am Ende. Vermutlich übernimmt das Gerät damit die Werte |

**Rückweg:** `47 02 <Pegel> 48 02 <an/aus>`

| Parameter | Tag | Werte | Startwert |
|---|---|---|---|
| RETURN | `47` | dB, `81` = −∞ | −∞ |
| Reverb an/aus | `48` | an/aus | an |

Beim Wechsel des Typs setzt das Panel auch die passenden Vorgaben:

| Typ | Pre Delay | Zeit | Diffusion |
|---|---|---|---|
| HALL | 90 ms | 2,7 s | 20 |
| ROOM | 25 ms | 1,4 s | 60 |
| LIVE | 6 ms | 2,6 s | 50 |
| STUDIO | 60 ms | 0,4 s | 70 |
| PLATE | 42 ms | 2,7 s | 50 |

```
d1 02 02 d2 02 19 d3 02 0e d4 02 3c d5 01 47 02 81 48 02 01      ROOM mit Vorgaben, RETURN −∞, Reverb an
47 02 ec 48 02 01                                                RETURN −20 dB, Reverb an
```

---

## 9. Ausgangs-Routing

Jeder Ausgang bekommt genau eine Quelle. Quelle und Ziel stehen in **einer** Nachricht:

`61 02 <Quellblock> 62 02 <Nr> 41 01   61 02 01 62 02 <Ausgang> 42 01 43 01`

| Quelle | Block | Nummern |
|---|---|---|
| Stereo-Master | `02` | 1 = L, 2 = R |
| Computer | `03` | 1–20 |
| AUX-Bus | `05` | 1–4 |

| Ausgang | Buchse |
|---|---|
| 1–10 | LINE OUT 1–10 (1/2 auch PHONES) |
| 11, 12 | COAX L, R |
| 13–20 | OPTICAL 1–8 |

```
61 02 02 62 02 01 41 01 61 02 01 62 02 01 42 01 43 01      LINE OUT 1  ← Master L
61 02 05 62 02 01 41 01 61 02 01 62 02 01 42 01 43 01      LINE OUT 1  ← AUX 1
61 02 03 62 02 14 41 01 61 02 01 62 02 0a 42 01 43 01      LINE OUT 10 ← Computer 20
61 02 05 62 02 04 41 01 61 02 01 62 02 14 42 01 43 01      OPTICAL 8   ← AUX 4
```

**Standard-Routing des Panels**

| Betriebsart | Belegung |
|---|---|
| AUDIO I/F | Ausgang n ← Computer n |
| MIXER | LINE OUT 1/2 und COAX L/R ← Master L/R, alle übrigen reihum ← AUX 1–4 |

**Computer Out to Stereo BUS** (`49`, an/aus, global) mischt die Computer-Signale zusätzlich auf den Stereo-Master: ungerade Kanäle links, gerade rechts. Startwert: an.

```
49 02 00      Computer Out to Stereo BUS aus
```

---

## 10. Clock, Samplerate und weitere Geräteeinstellungen

Alle Einstellungen sind global, also ohne Adresse.

| Parameter | Tag | Typ | Werte |
|---|---|---|---|
| Clock-Quelle | `19` | `02` | 1 = INTERNAL, 2 = WORD, 3 = COAXIAL, 4 = OPTICAL |
| Bereich bei OPTICAL | `87` | `02` | 0 = Auto oder 44,1–96 kHz, 1 = 176,4/192 kHz |
| Internal Sample Rate, nur MIXER | `17` | `04` | Rate in Hz |
| Digitales Format am COAX-Ausgang | `86` | `02` | 1 = S/PDIF, 2 = AES/EBU |
| Mixer True Bypass | `4a` | `02` | an/aus |

```
19 02 02                     Clock WORD
19 02 04 87 02 00            Clock OPTICAL, Auto oder 44,1–96 kHz
17 04 80 bb 00 00            Internal Sample Rate 48 kHz
86 02 02                     COAX-Ausgang AES/EBU
4a 02 01                     Mixer True Bypass an
```

Fehlt an einer externen Quelle das Signal, meldet das Gerät „nicht eingerastet“ (Abschnitt 12).

### Samplerate in AUDIO I/F

Hier gilt nicht `17`, sondern der normale UAC2-Request an Clock Source 1:

| `bmRequestType` | `bRequest` | `wValue` | `wIndex` | Daten |
|---|---|---|---|---|
| `0x21` | `0x01` (CUR) | `0x0100` | `0x0100` | Rate in Hz, 4 Bytes, little endian |

Der Windows-Treiber sendet ihn beim Start der Wiedergabe. Der Linux-Treiber `snd-usb-audio` beherrscht diesen Request bereits.

---

## 11. Im Gerät speichern

```
a2 01      Save into the unit
```

Das Gerät sichert damit seinen **aktuellen** Zustand. Es werden keine Einstellungen mitgeschickt, und eine besondere Antwort kommt nicht.

Geprüft ist das für Kompressor und Routing: Beide waren nach dem Aus- und Einschalten ohne Computer-Kommando noch aktiv. Der frühere Speicherstand wird ohne Rückfrage überschrieben, die Sicherheitsabfrage kommt nur vom Panel.

---

## 12. Status und Meter lesen

### Ablauf

1. Abfrage mit `0x1D` senden.
2. Antwort mit `0x1E` holen, 64 Bytes.

Jede Antwort beginnt mit `a1 03 01 00`, danach folgen Elemente wie in Abschnitt 3. Drei Dinge sind beim Auswerten wichtig:

- Der ungenutzte Rest ist mit Nullen gefüllt.
- Antworten können **mitten in einem Element enden**. Alles davor ist gültig.
- Liegt nichts Neues vor, kommen nur der Kopf und Nullen.

| Abfrage | Zweck | So oft fragt das Panel |
|---|---|---|
| `71 01` | Meter | etwa 40-mal pro Sekunde |
| `31 01 18 01 1a 01 1b 01 71 01 c1 01` | Status | einmal pro Sekunde |
| `61 02 04 62 02 <Kanal> b1 01` | Kompressor-Reduktion eines Kanals | etwa 9-mal pro Sekunde |

### Status

| Tag | Typ | Bedeutung |
|---|---|---|
| `c1` | `02` | Betriebsart: 1 = AUDIO I/F, 2 = MIC PRE, 3 = MIXER |
| `18` | `04` | aktuelle Samplerate in Hz |
| `1a` | `02` | aktive Clock-Quelle, Werte wie `19` |
| `1b` | `02` | Clock: 1 = eingerastet, 0 = nicht eingerastet |
| `32` | `03` | Firmware-Version × 100 (200 = 2.00) |
| `33` | `03` | Build-Nummer (53 = „0053“) |
| `34` | `05` | Gerätename |
| `35`, `36` | `05` | Datum und Uhrzeit des Firmware-Builds |
| `12` | `05` | Debug-Text der Firmware, kann ignoriert werden |

`32` bis `36` kommen nach der ersten Abfrage mit `31 01`.

Ausschnitt einer Antwort: 48 kHz, Quelle INTERNAL, eingerastet, AUDIO I/F.

```
18 04 80 bb 00 00 1a 02 01 1b 02 01 c1 02 01
```

### Meter und Kompressor-Reduktion

| Tag | Typ | Bedeutung |
|---|---|---|
| `72` | `03` | Spitzenpegel des davor genannten Kanals (Block `04`) oder Masters (Block `02`) |
| `b2` | `03` | Verstärkungsfaktor des Kompressors für den abgefragten Kanal |

Beide Werte sind **linear**, 32767 entspricht 0 dB:

> **dB = 20 · log10(Wert / 32767)**

| Wert | 32767 | 16092 | 8046 | 3204 | 321 | 32 |
|---|---|---|---|---|---|---|
| dB | 0 | −6,2 | −12,2 | −20,2 | −40,2 | −60,2 |

- Eine Antwort enthält nur einige Kanäle. Das Gerät liefert sie reihum über mehrere Antworten.
- Der Kanal-Meter misst **hinter EQ und Kompressor, vor Fader und Mute**.
- `b2` steht in Ruhe auf 32765, also 0 dB. Ein Wert von 8587 bedeutet 11,6 dB Reduktion.

Antwort mit den Metern der Kanäle 1 bis 4, danach folgen Nullen:

```
a1 03 01 00 61 02 04 62 02 01 72 03 05 00 61 02 04 62 02 02 72 03 00 00 61 02 04 62 02 03 72 03 00 00 61 02 04 62 02 04 72 03 00 00
```

---

## 13. Verhalten je Betriebsart

Die Betriebsart lässt sich nur mit der MODE-Taste am Gerät wechseln, ein USB-Kommando dafür ist nicht bekannt. Reihenfolge: AUDIO I/F → MIXER → MIC PRE → AUDIO I/F.

| | AUDIO I/F | MIXER | MIC PRE |
|---|---|---|---|
| Wert in `c1` | 1 | 3 | 2 |
| Audio über USB | ja | nein | nein |
| Samplerate setzen | UAC2-Request | Tag `17` | nicht untersucht |
| Solo | über Mute nachbilden | Tag `84` | nicht untersucht |
| Beim Wechsel dorthin schreibt das Panel | sein Computer-Routing | sein Mixer-Routing | nichts |

Beim Aus- und Einschalten blieb die Betriebsart in beiden Versuchen erhalten.

---

## 14. Hinweise für einen Treiber

- **Zustand selbst führen.** Der Mixer-Zustand ist nicht lesbar. Das Panel schreibt deshalb beim Start seinen eigenen Stand komplett ins Gerät. Ein Treiber kann das genauso machen, überschreibt dann aber den im Gerät geladenen Stand.
- **Blöcke vollständig senden.** EQ-Band, Kompressor, AUX-Send und Reverb sendet das Panel immer als Ganzes. Ob das Gerät auch Einzelwerte annimmt, ist nicht geprüft.
- **Solo in AUDIO I/F nachbilden.** Alle anderen Kanäle stumm schalten und deren vorherige Mute-Zustände merken, um sie danach wiederherzustellen.
- **Betriebsart überwachen.** Der Wechsel wird nur auf Abfrage gemeldet. Danach das passende Routing neu senden.
- **Aufnahme liegt hinter dem Kompressor.** Seine Einstellung landet also auch auf der USB-Aufnahme (gemessen an Kanal 9).
- **Aufnahme braucht Wiedergabe.** Das Gerät liefert nur Aufnahmedaten, während auch die Wiedergabe läuft. Einzelheiten und Kernel-Patches: `../projekt/DokuDriverUS20x20.md`.
- **Speichern nur auf Wunsch.** `a2 01` nicht nach jeder Änderung senden, weil es den gespeicherten Stand überschreibt.
- **Verwandtes Gerät.** Das US-16x08 nutzt dieselben Requests und dasselbe Nachrichtenformat. `../referenz/mixer_us16x08.c` ist deshalb eine gute Vorlage.

**Beim Panelstart** sendet das Panel zusätzlich `8a 02 01`. Der Zweck ist unklar, vermutlich meldet es sich damit an. Ob das Gerät Kommandos auch ohne diese Nachricht annimmt, muss der erste Linux-Test zeigen.

---

## 15. Was noch offen ist

| Frage | Stand |
|---|---|
| Funktionieren die Kommandos aus einem eigenen Programm? | **Ja**, unter Linux mit pyusb geprüft am 22.12.2026 (siehe Abschnitt 17) |
| Wofür steht `8a 02 01`? | unbekannt. **Nicht nötig:** Das Gerät nimmt Abfragen und Kommandos auch ohne diese Nachricht an |
| Lassen sich Mixer-Werte doch auslesen? | Das Panel versucht es nie |
| Meter des Stereo-Masters | Gleiche Umrechnung wie die Kanäle, gemessen in AUDIO I/F |
| Liegt der Kanal-Meter vor oder hinter dem EQ? | **hinter dem EQ** (HIGH MID +12 dB bei 1 kHz hebt den Kanal-Meter um 12 dB) |
| Verwirft das Gerät ungespeicherte Änderungen beim Ausschalten? | **Ja**. Nach dem Aus- und Einschalten gilt wieder der gespeicherte Stand (Abschnitt 17) |
| Internal Sample Rate über 48 kHz | Das Panel bietet bis 192 kHz an, gemessen sind 44,1 und 48 kHz |
| Scene laden im Panel | nicht mitgeschnitten |
| 96 kHz unter Windows | Der Treiber sendete trotzdem 48 kHz, Ursache unbekannt |

---

## 16. Alle Tags auf einen Blick

| Tag | Typ | Bedeutung | Bereich | Abschnitt |
|---|---|---|---|---|
| `12` | `05` | Debug-Text (Antwort) | global | 12 |
| `17` | `04` | Internal Sample Rate | global | 10 |
| `18` | `01` / `04` | Samplerate: Abfrage / Antwort | global | 12 |
| `19` | `02` | Clock-Quelle | global | 10 |
| `1a` | `01` / `02` | aktive Clock-Quelle: Abfrage / Antwort | global | 12 |
| `1b` | `01` / `02` | Clock eingerastet: Abfrage / Antwort | global | 12 |
| `31` | `01` | Geräteinfo abfragen | global | 12 |
| `32`–`36` | `03`, `05` | Version, Build, Name, Datum, Uhrzeit (Antwort) | global | 12 |
| `41` | `01` | Quelle festlegen | Routing, AUX | 7, 9 |
| `42` | `01` | Ziel festlegen | Routing, AUX | 7, 9 |
| `43` | `01` | Abschluss der Routing-Nachricht | Routing | 9 |
| `44` | `02` | AUX-Abgriff | AUX | 7 |
| `45` | `02` | AUX-Pegel | AUX | 7 |
| `46` | `01` | Abschluss der AUX-Nachricht | AUX | 7 |
| `47` | `02` | Reverb RETURN | global | 8 |
| `48` | `02` | Reverb an/aus | global | 8 |
| `49` | `02` | Computer Out to Stereo BUS | global | 9 |
| `4a` | `02` | Mixer True Bypass | global | 10 |
| `51`–`55` | `02` | EQ: Band, Gain, Frequenz, Q, an/aus | Kanal | 5.2 |
| `61` | `02` | Block | Adresse | 4 |
| `62` | `02` | Nummer | Adresse | 4 |
| `71` | `01` | Meter abfragen | global | 12 |
| `72` | `03` | Meterwert (Antwort) | Kanal, Master | 12 |
| `81` | `02` | Fader | Kanal, Master | 5.1, 6 |
| `82` | `02` | Pan | Kanal | 5.1 |
| `83` | `02` | Mute | Kanal, Master | 5.1, 6 |
| `84` | `02` | Solo, nur MIXER | Kanal | 5.1 |
| `85` | `02` | Phase | Kanal | 5.1 |
| `86` | `02` | COAX-Ausgangsformat | global | 10 |
| `87` | `02` | Bereich bei Clock OPTICAL | global | 10 |
| `8a` | `02` | unbekannt, nur beim Panelstart | global | 14 |
| `91`–`95` | `02` | Kompressor: Threshold, Ratio, Attack, Release, Gain | Kanal | 5.3 |
| `96` | `02` | Link | Kanal | 5.3 |
| `97` | `02` | Kompressor an/aus | Kanal | 5.3 |
| `a1` | `03` | Kopf jeder Antwort | – | 12 |
| `a2` | `01` | Save into the unit | global | 11 |
| `b1` | `01` | Kompressor-Reduktion abfragen | Kanal | 12 |
| `b2` | `03` | Kompressor-Reduktion (Antwort) | Kanal | 12 |
| `c1` | `01` / `02` | Betriebsart: Abfrage / Antwort | global | 12 |
| `d1`–`d4` | `02` | Reverb: Typ, Pre Delay, Zeit, Diffusion | global | 8 |
| `d5` | `01` | Abschluss der Reverb-Nachricht | global | 8 |

---

## 17. Messungen unter Linux (22.12.2026)

**Aufbau:**
- Betriebsart AUDIO I/F, 48 kHz, Firmware 2.00.
- Kabel LINE OUT 3 → LINE IN 9.
- Testton 1 kHz mit −12 dBFS über ALSA auf Computer 3.
- Gesendet mit `us20x20/transport.py`, gemessen über die Meter von Kanal 9 und Master L/R.
- Ablauf: `tools/probe_alle.py`. Im letzten Lauf entsprachen 53 von 54 Schritten der Erwartung. Die Ausnahme war eine falsche Erwartung: Direktsignal und Hall löschen sich bei 1 kHz teilweise aus. Die Erwartung ist inzwischen korrigiert.

**Antworten:**
- Die Antworten kommen aus einer **Warteschlange**. Ein Lesevorgang liefert die ältesten Antworten, oft noch die auf eine frühere Abfrage.
- Ein Element, das nicht mehr in die 64 Bytes passt, kommt im nächsten Lesevorgang vollständig.
- Hinter einem Abschluss `00 00` können Reste älterer Antworten stehen. Sie gelten nicht.
- Eine Abfrage `71 01` liefert in zwei Antworten einen vollen Umlauf aus 20 Kanälen und Master L/R.
- `8a 02 01` ist nicht nötig.

**Kanalzug:**

| Parameter | Ergebnis |
|---|---|
| Kanal 9 bei Fader 0 dB und Pan C | Master −15,2 dB je Seite: Die Pan-Mitte senkt um 3 dB |
| Fader −10 dB | Master −10 dB, Kanal-Meter unverändert (der Meter liegt vor dem Fader) |
| Pan L20 / R20 | volle Seite −12,2 dB, Gegenseite −76 dB bei L20, −53 dB bei R20 |
| Mute | Master −∞, **auch die PRE-AUX-Sends werden stumm** |
| Phase | Der Spitzenpegel bleibt unverändert |
| EQ HIGH MID oder LOW MID +12 dB bei 1 kHz, Q 1 | +12,0 dB; −12 dB ergibt −12,0 dB |
| EQ HIGH +12 dB bei 1,7 kHz (Shelf) | +6,8 dB bei 1 kHz |
| Low Cut bei 1,6 kHz | −8,8 dB bei 1 kHz |
| EQ aus (`55 02 00`) | Die Werte der Bänder wirken nicht |
| Kompressor Gain +6, Ratio 1:1 | +6,0 dB |
| Kompressor −20 dB, 4:1 | −17,9 dB (rechnerisch −18 dB) |

**Master:** Fader −10 dB ergibt −10 dB. Mute schaltet beide Seiten auf −∞.

**Computer Out to Stereo BUS:** Computer 3 kommt mit −12,0 dB nur auf Master L, also ungerade links.

**AUX und Reverb:**
- **AUX 1 → Reverb → RETURN → Master** funktioniert. AUX-Send, AUX MASTER und RETURN wirken jeweils dB-genau.
- Mit RETURN aus (`48 02 00`) bleibt der Master still.
- Mit STUDIO liegt der Hall links etwa 10 dB höher als rechts.
- POST hängt am Fader: Bei Fader −∞ kommt nichts an.
- AUX 2–4 speisen keinen Reverb.
- Die AUX-Ausgänge 2–4 sind nicht gemessen. Ein Ausgang auf einen AUX-Bus würde mit dem Kabel eine Rückkopplung bilden.

**Routing:** LINE OUT 3 ← Computer 4 macht Kanal 9 still, ← Computer 3 stellt ihn wieder her.

**Mixer True Bypass an:**
- Der Kompressor von Kanal 9 (−32 dB, ∞:1) wirkte nicht mehr, Kanal 9 zeigte −12,2 dB.
- Der Master zeigte weiter −15,2 dB.
- Beim Ausschalten wirkte der Kompressor wieder.

**Ohne Messung gesendet:** COAX-Format und Clock INTERNAL. Das Gerät blieb eingerastet.

**Ungespeicherte Änderungen gehen beim Ausschalten verloren.**
- Kompressor Kanal 9 auf −32 dB und ∞:1 gestellt, ohne `a2 01` zu senden: Kanal 9 zeigte −31,9 dB.
- Nach dem Aus- und Einschalten, ohne Kommando: wieder −12,2 dB.
- Das Gerät lädt also beim Start den gespeicherten Stand. Eine App muss ihren Stand nach jedem Einschalten neu schreiben oder gezielt speichern.

