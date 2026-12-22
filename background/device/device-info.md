# TASCAM US-20x20 – Sollverhalten laut Hersteller

Quellen:

- Reference Manual (englisch, Rev. C): https://www.teac.com/downloads/products/tascam/us-20x20/E_US-20x20_RM_vC.pdf
  (Rev. B: `…/E_US-20x20_RM_vB.pdf`, japanisch: `…/J_US-20x20_RM_vB.pdf`)
- Owner's Manual (mehrsprachig): https://www.deep-sound.ru/upload/iblock/b2e/us_20x20_om_multi.pdf
- Test von Sound On Sound (08/2016): https://www.soundonsound.com/reviews/tascam-us20x20
- Produktseite: https://www.tascam.com/us/product/us-20x20 (das Gerät ist laut tascam.jp eingestellt)

Seitenzahlen beziehen sich auf das Reference Manual (RM). Was hier fehlt, steht nicht im Handbuch.

## Allgemeines

- „Supports USB Audio Class 2.0“ (RM S. 3). Das Gerät ist class compliant, auch iOS wird unterstützt.
- Die Settings-Panel-Software gibt es nur für Windows und Mac. Sie ist die einzige vorgesehene Bedienung für Mixer, Routing und Clock-Quelle.
- Gerätespeicher: Mit „SceneMemory → Save into the unit“ speichert man die Einstellungen des Settings Panels im Gerät (RM S. 25/27). Außerdem gibt es 10 Scene-Memories im Panel.
  **Für Linux heißt das:** Das Gerät arbeitet mit den zuletzt unter Windows/Mac gespeicherten Einstellungen.
- PHONES 1 und PHONES 2 geben immer dasselbe Signal aus wie LINE OUT 1 und LINE OUT 2 (RM S. 23, OM S. 6).
- Lautstärken: Der Knopf „LINE OUT 1–2“ regelt nur LINE OUT 1–2, die Knöpfe PHONES 1/2 regeln die Kopfhörer.
  Ab Werk steht LINE OUT 1–2 auf Minimum.

## Betriebsarten (MODE-Taste, RM Kap. 7, S. 28 f.)

Umgeschaltet wird mit der MODE-Taste vorne. Die LED zeigt den aktiven Modus. Beim Umschalten meldet sich das Gerät am USB **nicht** neu an (gemessen).

### MIC PRE – eigenständiger Mikrofonvorverstärker

Das Routing ist fest und läuft ohne Computer:

| Eingang | Ausgang |
|---|---|
| MIC/INST IN1 … MIC/LINE IN8 | LINE OUT 1 … 8 (also auch PHONES = IN1/IN2) |
| IN1–8 (44,1/48 kHz), IN1–4 (88,2/96 kHz), IN1–2 (176,4/192 kHz) | OPTICAL OUT |
| IN1–2 | COAXIAL OUT, LINE OUT 9–10 |

- Die Pegel stellt man mit den Gain-Knöpfen ein.
- Die Seiten MIXER und OUTPUT SETTING sind gesperrt.
- Mit dem Schalter AUTO POWER SAVE geht das Gerät nach 30 min ohne Signal über −60 dBFS in Standby.
- **Gemessen am 19.12.2026:** Die USB-Streams laufen weiter, aber die Aufnahme ist überall 0 und die Wiedergabe unhörbar. An PHONES hört man das Mikrofon. Das ist **Sollverhalten**.

### AUDIO I/F – Audio-Interface

- Die Samplerate bestimmt der Rechner bzw. die DAW (Standard 44,1 kHz). „Internal Sample Rate“ ist in diesem Modus nicht einstellbar.
- **Werkseinstellung des Ausgangs-Routings** (RM S. 23):

| Ausgang | Quelle (USB-Wiedergabekanal) |
|---|---|
| LINE OUT 1–10 | COMPUTER 1–10 |
| COAX L/R | COMPUTER 11–12 |
| OPT 1–8 (ADAT) | COMPUTER 13–20 |

  Im Settings Panel lässt sich jedem Ausgang stattdessen MASTER L/R oder AUX 1–4 aus dem DSP-Mixer zuweisen.
- Der DSP-Mixer (4-Band-EQ und Kompressor pro Kanal, Reverb, AUX 1–4) ist „usable in interface and mixer modes“ und dient zum Mithören mit niedriger Latenz.
  Ab Werk stehen alle Kanalfader und der STEREO MASTER auf −∞. **Ohne Panel gibt es also kein Direct Monitoring.** Das Mithören der Eingänge muss über den Rechner laufen.
- Die USB-Eingangskanäle sind im Handbuch nicht als Tabelle aufgeführt. Vermutlich spiegeln sie die Ausgänge:
  1–8 = MIC IN1–8, 9–10 = LINE IN 9–10 (hinten), 11–12 = COAXIAL, 13–20 = OPTICAL.
  Das passt zur Messung: Kanal 1 trägt das Mikro, 2–10 sind analoges Rauschen, 11–20 sind exakt 0 (nichts digital angeschlossen).

### MIXER – eigenständiges Digitalpult

- Ausgänge sind nur MASTER L/R, AUX 1–4 und SOLO L/R, aber **kein COMPUTER-Bus** (RM S. 22).
  Werkseinstellung: LINE OUT 1/2 = MASTER L/R, LINE OUT 3–6 und 7–10 = AUX 1–4, COAX = MASTER, OPT 1–4 = AUX 1–4.
- Die Samplerate wird über das Betriebssystem bzw. die DAW gesetzt (Standard 44,1 kHz). „Internal Sample Rate“ ist im Panel einstellbar.
- Ob der Computer in diesem Modus Eingänge erhält oder Wiedergabe einspeisen kann, sagt das Handbuch nicht.
  **Gemessen am 19.12.2026:** Die USB-Streams laufen, aber die Aufnahme ist überall 0, und die Wiedergabe ist nicht hörbar. An PHONES liegt das Mikrofon über den Mixer an.
  USB-Audio ist in diesem Modus also in beide Richtungen stumm. Das ist **Sollverhalten**.

## Kanäle je Samplerate

- ADAT (OPTICAL) überträgt 8 Kanäle bei 44,1/48 kHz, 4 bei 88,2/96 kHz (SMUX2) und 2 bei 176,4/192 kHz (SMUX4) (OM S. 6).
- Bei 176,4/192 kHz wählt man im Panel „Digital Input (176.4k/192k)“ zwischen COAXIAL und OPTICAL 1/2 (RM S. 22).
  Das ergibt **12 Kanäle = 8 Mic + 2 Line + 2 digital**. Das passt zu Altset 2 mit 12 Kanälen.
- Bei 88,2/96 kHz sind von 20 USB-Kanälen effektiv 16 belegt (laut Händlerangaben). Die ADAT-Kanäle 5–8 entfallen durch SMUX2, die USB-Kanäle bleiben 20.
- Der Kompressor des DSP-Mixers ist bei 176,4/192 kHz nicht verfügbar (RM S. 16).

## Clock

- Mögliche Quellen: INTERNAL, COAXIAL, OPTICAL (TASCAM Auto / 44,1–96 kHz / 176,4–192 kHz) und WORD (RM S. 21).
- Ist eine externe Quelle eingestellt, aber kein Signal vorhanden, steht „Unlock“ im Panel und die **MODE-LED blinkt**.
- **Ohne Panel (Notfall):** Gerät mit gedrückter MODE-Taste einschalten. Dann wählt man mit der MODE-Taste anhand der Signal-LEDs 1–8 Clock-Quelle, Rate und die Richtung (AD/DA) des Mic-Pre-Modus aus und bestätigt durch langes Drücken (RM S. 29).
  Damit lässt sich die Clock auch unter Linux zurück auf INTERNAL stellen.

## Sonstiges aus Tests und Rezensionen

- Sound On Sound (2016) maß unter USB 2 am Mac mit Puffer 64 einen stabilen Betrieb und 2,6 ms zusätzliche, nicht gemeldete Wandler-Latenz.
  Kritik dort: Reverb-Algorithmen rauschen, das Monitoring-Routing ist unflexibel.
- Für 192 kHz mit 20 Kanälen reicht die Paketgröße des Geräts nicht: 1024 Bytes pro 125 µs, gebraucht würden 1440. Das ist im eigenen Patch 0001 dokumentiert und deckt sich mit der Hersteller-Angabe von 12 Kanälen bei 192 kHz.
