# Projekt: TASCAM US-20x20 – automatische Protokollanalyse in der Windows-VM

Ziel: Für jedes Bedienelement des TASCAM Settings Panels festhalten, welche USB-Nachricht es sendet (Element → Request → Werte).
Aus den Ergebnissen entstehen später unter Linux ein Python-Prototyp (pyusb) und ein Kernel-Mixer-Quirk nach dem Vorbild von `mixer_us16x08.c`.

Du arbeitest die Experimente aus `Z:\windows-uebergabe\phase2\mitschnitt-plan.md` **selbstständig** ab: Panel per pyautogui bedienen, auf dem Host mitschneiden lassen, dekodieren, Ergebnis eintragen.

## Umgebung

- Windows-10-VM `win10-tascam` auf einem Ubuntu-Host. Arbeitsverzeichnis `C:\tascam`, Shell PowerShell oder Git-Bash.
- `Z:\` ist die Samba-Freigabe des Hosts (`~/tascam-data`). **Nur dort ist etwas sicher gespeichert.** Die VM wird gelegentlich auf einen Snapshot zurückgesetzt, und alles in `C:\` geht dabei verloren.
- Bildschirm: fest **1600 × 900**, Skalierung 100 %. Das Panel-Fenster ist etwa 1276 × 762 groß. **Die Auflösung nicht ändern.**
- Das US-20x20 ist per USB durchgereicht. Treiber und Settings Panel V4.00, Firmware **2.00 (Build 0053)**. Details in `Z:\versionen.txt`.
- Werkzeuge: Python 3 mit pyautogui, pillow, pywinauto; Wireshark/tshark (`C:\Program Files\Wireshark\tshark.exe`); Git-Bash.
- Bildschirmfotos kannst du mit pyautogui speichern und dir mit dem Read-Werkzeug ansehen. Lege sie nach `C:\tascam\screens\`. Vergleichsbilder des Panels liegen in `Z:\tascam-us20x20-originals\*.jpg`.

## Unterlagen

- `Z:\ERKENNTNISSE.md`: Zusammenfassung aller bisherigen Ergebnisse. **Zuerst lesen.**
- `Z:\windows-uebergabe\phase2\protocol.md`: **Ergebnisdatei**, jede Aussage mit Beleg (Mitschnittname)
- `Z:\windows-uebergabe\phase2\mitschnitt-plan.md`: Experimente, Abhakliste, Notiztabelle
- `Z:\windows-uebergabe\CLAUDE.md`: Hintergrund der Linux-Arbeit, Vorbild US-16x08
- `Z:\windows-uebergabe\referenz\`: Handbücher (Reference Manual beschreibt jedes Bedienelement) und `mixer_us16x08.c/.h`

## Werkzeuge in `Z:\windows-uebergabe\phase2\`

### Mitschnitt anfordern: `mitschnitt.py`

Mitgeschnitten wird **auf dem Host** (usbmon), nicht in der VM. Ein Dienst auf dem Host führt Aufträge aus `Z:\auftraege\` aus.

```powershell
cd Z:\windows-uebergabe\phase2
python mitschnitt.py start 25_ch1_pan_C_L 20     # wartet, bis der Mitschnitt läuft
#   ... jetzt die EINE Aktion im Panel ausführen ...
python mitschnitt.py warte 25_ch1_pan_C_L        # wartet bis zum Ende, gibt den Pfad aus
```

Aus einem eigenen Skript geht das mit `from mitschnitt import start, warte`.

- Die Datei landet in `Z:\windows-uebergabe\mitschnitte\NAME.pcapng`.
- Namen dürfen nur `A-Z a-z 0-9 _ . + -` enthalten. Ein vorhandener Name wird abgelehnt.
- Windows sieht neue Dateien auf Z: manchmal erst mit einigen Sekunden Verzug. Die Dauer deshalb großzügig wählen (Aktion + 15 s).
- Meldet `start` „Keine Antwort vom Host“, läuft der Dienst auf dem Host nicht. Dann den Nutzer bitten, `bash ~/Documents/mitschnitt-dienst.sh` auf dem Host zu starten.

### Dekodieren: `tascam_dekoder.py`

```powershell
python tascam_dekoder.py ..\mitschnitte\NAME.pcapng          # alle OUT-Nachrichten außer Leerlauf
python tascam_dekoder.py ..\mitschnitte\NAME.pcapng --kurz   # je Parameter (Block, Kanal, Tag) alle Werte
python tascam_dekoder.py ..\mitschnitte\NAME.pcapng --in     # zusätzlich IN-Antworten außer Metern
python tascam_dekoder.py A.pcapng --diff B.pcapng            # nur Werte, die in B nicht vorkommen
```

**Selbsttest vor dem ersten Experiment:**
`python tascam_dekoder.py ..\mitschnitte\22_ch1_fader_-inf_+6dB.pcapng --kurz` muss die Zeile `Block 4  Kanal 1  Tag 0x81: 113 Werte, zuletzt 6` ausgeben.
Danach einen Testmitschnitt anfordern (`python mitschnitt.py start test_vm 5`, `python mitschnitt.py warte test_vm`) und prüfen, ob er dekodierbar ist.

## Was schon bekannt ist (Details in ERKENNTNISSE.md und protocol.md)

- Setzen: Vendor-Request `0x40/0x1D/0/0`. Lesen und Meter: `0xC0/0x1E/0/0`, 64 Bytes.
- Die Nutzdaten sind Elemente aus Tag, Typ und Wert. `61 02 <Block>` und `62 02 <Kanal/Bus>` gelten für die folgenden Elemente.
- **Fader belegt:** Block 04, Kanal 1–20, Tag 0x81, int8 in dB: +6 … −96, −∞ = 0x81. Unter −60 dB im 4-dB-Raster.
- Vermutet (Block 04): 0x82 Pan, 0x83 Mute, 0x85 Phase, 0x51–0x55 EQ (0x51 = Band), 0x91–0x97 Kompressor; Block 05 = AUX 1–4, Block 02 = Master?
- **Offene Frage:** Die Tags 0xd1–0xd4 und 0x47–0x4a werden beim Panelstart direkt nach Kanal 20 gesendet, ohne neues `61/62`. Gehören sie zu Kanal 20 oder sind sie global (Reverb, Master)? Das klären die Experimente 60/61/70.
- Beim Öffnen schreibt das Panel seinen gespeicherten Zustand komplett ins Gerät.
- Das Protokoll ist bei Firmware 1.02 und 2.00 gleich.

## Ablauf je Experiment

1. Ein Bildschirmfoto machen und das Bedienelement im Panel finden. Den Ausgangswert notieren.
2. `start(NAME, DAUER)`, 3 s warten, **genau eine** Änderung per pyautogui (klicken, ziehen, Wert eingeben), 3 s warten, `warte(NAME)`.
3. Ein Bildschirmfoto nach der Änderung machen und den Endwert im Panel ablesen.
4. Dekodieren (`--kurz`). Pro Parameter mit **mindestens zwei verschiedenen Zielwerten** mitschneiden (bei Reglern Minimum, Mitte, Maximum), damit Wert und Umrechnung eindeutig sind.
5. In `protocol.md` eintragen (Tabelle „Parameter“, mit Beleg) und in `mitschnitt-plan.md` abhaken, mit einer Zeile in der Notiztabelle.
6. Das Bedienelement **ohne Mitschnitt** auf den Ausgangswert zurückstellen.

Dateinamen: `NN_bereich_parameter_von_nach`, z. B. `25_ch1_pan_C_L`. Weitere Mitschnitte zum selben Punkt bekommen eine Endung: `25b_…`.

**Reihenfolge:** zuerst 23–29 und 70 (Kanalzug und Master, wichtig für Direct Monitoring), dann 80–83 (Routing), dann EQ 30–34, Kompressor 40–45, AUX 50–53 und Reverb 60–61.

**Nicht selbst ausführen, sondern den Nutzer fragen:**
- 10/11: MODE-Taste am Gerät, also ein physischer Eingriff
- 90: externe Clock (die MODE-LED blinkt dann)
- 91: Coax-Format
- 92: Samplerate im Windows-Sound-Dialog (das ist eine Windows-Einstellung)
- 95/96: Save into the unit und Scene laden

**Vorher:** Kanal 1 steht noch auf +6 dB. Stell ihn zuerst ohne Mitschnitt auf 0 dB.

## Verboten ohne ausdrückliche Freigabe des Nutzers

- Firmware-Update oder -Updater starten, Werksreset
- „Save into the unit“, Scene speichern, laden oder überschreiben
- Treiber deinstallieren oder aktualisieren
- **Eigene USB-Requests an das Gerät senden.** Nur mitschneiden, nicht senden.
- Windows-Einstellungen ändern (Updates, Energie, Anzeige, Netzwerk, Sound)
- Clock-Quelle auf eine externe Quelle stellen

Wenn ein Klick in einen unerwarteten Dialog führt (Firmware, Speichern, Reset): **nichts bestätigen**, mit Escape oder „Abbrechen“ schließen und den Nutzer informieren.
Bei physischen Eingriffen (Gerät aus/ein, Tasten, Kabel) den Nutzer fragen und warten.

## Arbeitsweise

- Der Nutzer schreibt Deutsch und erwartet Antworten auf Deutsch.
- Zwischendurch kurz melden, welches Experiment läuft. Nur fragen, wenn etwas blockiert oder auf der Verbotsliste steht.
- Ergebnisse immer sofort nach `Z:\` schreiben, nicht erst am Ende.
