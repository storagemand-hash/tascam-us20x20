# US-20x20 Mixer – Entwicklungsdokumentation

Stand 22.12.2026. Der Weg vom ersten Test unter Linux bis zum fertigen Mixer.

## Überblick

Das TASCAM US-20x20 lässt sich seit dem 22.12.2026 vollständig unter Linux mischen: Ein Dienst auf dem Rechner steuert den DSP-Mixer des Geräts, bedient wird er über eine Web-Oberfläche am Rechner oder am Tablet.

TASCAM liefert nur einen Windows-Treiber mit Settings Panel und pflegt ihn nicht mehr. Unter Linux lief zwar Audio, der interne Mixer mit EQ, Kompressor, Fadern, AUX, Reverb und Routing war aber nicht erreichbar.

| Phase | Inhalt | Zeitraum | Ergebnis |
| --- | --- | --- | --- |
| 1 | Audio unter Linux absichern | 18.–20.12.2026 | zwei Kernel-Korrekturen in `snd-usb-audio`, Ordner `treiber/` |
| 2a | USB-Protokoll des Settings Panels entschlüsseln | 21.12.2026 | 92 Mitschnitte, Protokollbeschreibung `mixer/docs/USB-SCHNITTSTELLE.md` |
| 2b | Mixer-Programm bauen | 22.12.2026 | Dienst `us20x20d` mit Web-Oberfläche, Ordner `mixer/` |
| 3 | Mixer-Steuerung im Kernel | offen | Ausblick |

Belege, Analysewerkzeuge und Gerätedaten liegen in `hintergrund/`.

## Ausgangslage und Phase 1: Audio

Phase 1 hat Audio unter Linux mit zwei Korrekturen am Kernel-Treiber `snd-usb-audio` zuverlässig gemacht; der Mixer blieb dabei noch unerreichbar.

Die Bestandsaufnahme am 18.12.2026 zeigte ein class-compliant Gerät mit USB Audio Class 2.0. Linux bindet es mit dem Standardtreiber, `amixer` findet aber keinen einzigen Regler. Ein eigenes Vendor-Interface gibt es nicht, der DSP wird also über Steuer-Transfers an Endpunkt 0 gesteuert.

Zwei Fehler im Audiobetrieb waren zu beheben:

- **Abtastrate:** Mit 20 Kanälen klingt das Gerät ab 176,4 kHz gestört. Die Korrektur begrenzt 20 Kanäle auf höchstens 96 kHz, darüber nutzt der Treiber die 12-Kanal-Einstellung.
- **Aufnahme allein:** Eine Aufnahme ohne gleichzeitige Wiedergabe bricht mit „Input/output error“ ab, weil das Gerät seinen Takt erst mit der Wiedergabe startet. Die Korrektur lässt den Wiedergabe-Endpunkt während jeder Aufnahme mit Stille mitlaufen.

Ergebnis ist der Ordner `treiber/`: Er baut den gepatchten Treiber, signiert ihn für Secure Boot und lädt ihn über zwei Starter im Menü „TASCAM US-20x20“.

Als Vorlage für den Mixer diente schon hier das Schwestergerät US-16x08. Dafür gibt es im Kernel einen Mixer-Treiber (`mixer_us16x08.c`).

## Phase 2a: Protokoll entschlüsseln

Phase 2a hat am 21.12.2026 das komplette Steuerprotokoll des Settings Panels aus 92 USB-Mitschnitten abgeleitet, ohne selbst ein einziges Kommando an das Gerät zu senden.

**Umgebung:**

- Windows-10-VM `win10-tascam` unter QEMU/libvirt mit TASCAM-Treiber und Settings Panel V4.00
- das Gerät per USB-Passthrough in der VM
- Ablage auf dem Host als Samba-Freigabe, in der VM Laufwerk Z:
- Mitschnitt auf dem Host mit `dumpcap` an `usbmon4`, Auswertung mit `tshark` und einem eigenen Dekoder (`hintergrund/werkzeuge/tascam_dekoder.py`)

**Vorgehen:** Pro Mitschnitt genau eine Aktion im Panel, mit bekanntem Vorher- und Nachher-Wert, zum Beispiel Fader Kanal 1 von 0 auf −10 dB. Die Firmware wurde dabei von 1.02 auf 2.00 aktualisiert; das Protokoll blieb gleich.

**Ergebnis:** Das Panel spricht wie beim US-16x08 über Vendor-Control-Transfers an Endpunkt 0. Gesetzt wird mit Request `0x1D`, gelesen mit `0x1E`, immer 64 Bytes. Jede Nachricht besteht aus Elementen der Form Typ, Länge, Wert. Ein Parameter wird über Block und Kanal adressiert: `61 02 <Block> 62 02 <Kanal> <Parameter> 02 <Wert>`, mit den Blöcken Ausgang, Master, Computer, Kanal und AUX.

Die maßgebliche Beschreibung aller Parameter mit Wertebereichen und Beispielbytes ist `mixer/docs/USB-SCHNITTSTELLE.md`. Zwei Befunde prägten die spätere Architektur:

- **Werte lesbar:** Das Gerät meldet Status (Betriebsart, Rate, Clock, Firmware) und Pegel, aber **keine Mixer-Werte**. Das Programm muss den Mixer-Stand deshalb selbst führen.
- **Schreiben beim Start:** Das Panel schreibt beim Öffnen seinen kompletten Zustand ins Gerät.

## Gestaltung der Oberfläche

Die Oberfläche folgt einem eigenen Entwurf im Stil eines analogen Pults. Abgenommen wurde Variante B mit 3D-Reglern und rotem Master-Fader. Das vorhandene `tascam-gtk` des US-16x08 diente nur als Gegenbeispiel.

**Seiten:**

- **Analog 1–10 und Digital 11–20:** je zehn Kanalzüge, rechts der Master
- **Ausgänge:** die Quelle für jeden der 20 Ausgänge
- **Gerät:** Status, Clock, Digitalformat, Szenen, Speichern, Zugang

**Kanalzug von oben nach unten** wie am analogen Pult:

1. Kompressor mit RATIO und GAIN, dazu die Anzeige der Pegelreduktion
2. EQ mit vier Gain-Knöpfen
3. AUX 1–4 mit Abgriff AUS, PRE oder POST
4. Pan
5. Fader mit S, M und Ø als kleine quadratische Tasten daneben
6. Kanalnummer und editierbarer Name

**Klappfelder:** Selten gebrauchte Regler liegen hinter einer schmalen Lasche am rechten Rand. Beim Kompressor sind das THR, ATT und REL, beim EQ Frequenz, Güte und LOW CUT. Es ist immer nur ein Klappfeld offen; ein Tipp auf eine Kanalnummer schließt alle.

**Änderungen nach der ersten Durchsicht:**

- Die Zeile mit Kanalnummern oben entfiel, die Nummer steht unten am Fader.
- dB-Werte unter den Fadern entfielen.
- Ausgeschaltete Mute-Tasten sind grau statt dunkelrot.

Die Entwürfe liegen als HTML in `entwicklung/entwurf/`; abgenommen sind die Dateien mit `2` im Namen.

## Architektur

Der Mixer besteht aus einem Dienst `us20x20d`, der als einziges Programm mit dem Gerät spricht, und einer Web-Oberfläche, die jeder Browser im Heimnetz laden kann.

```
 Browser am Rechner ─┐      ┌─ Dienst us20x20d (Python) ──────────────────────┐
                     │      │  Hub: WebSocket und HTTP                        │
 Tablet im WLAN ─────┼──────┼─ Anmeldung mit PIN, Änderungen an alle          │
   WebSocket,        │      │        ↕                                        │
   Port 8020         ┘      │  Zustand und Ablage                             │
                            │  Mixer-Stand, Szenen, PIN in ~/.config          │
                            │        ↕                                        │
                            │  USB-Thread (pyusb)                             │      US-20x20
                            │  sendet Befehle, liest Pegel 36-mal/s  ←────────┼───→  DSP-Mixer
                            └─────────────────────────────────────────────────┘  Vendor-Control an EP0
```

Weil das Gerät seine Mixer-Werte nicht meldet, ist der Zustand im Dienst die einzige Quelle für den Mixer-Stand. Jede Änderung geht an das Gerät und als Meldung an alle verbundenen Browser, so bleiben Rechner und Tablet gleich.

- **Dienst:** Python mit asyncio, pyusb in einem eigenen Thread und websockets. Schnelle Fader-Bewegungen werden gebündelt; Pegel gehen 20-mal pro Sekunde an jeden Browser.
- **Oberfläche:** reines HTML, CSS und JavaScript ohne Build-Schritt, auf eine Bühne von 1280 × 900 Punkten skaliert.
- **Nachrichten:** JSON über WebSocket, zum Beispiel `{"t":"set","p":"ch.9.fader","v":-10}`. Jeder Wert hat einen Pfad wie `ch.<n>.comp.ratio` oder `route.audio.3`.
- **Zugang:** Anmeldung mit PIN; danach merkt sich der Browser ein Token 180 Tage lang. Nach 5 Fehlversuchen sperrt der Dienst die Adresse für 60 s.
- **Startverhalten:** wählbar zwischen „Gerät unverändert lassen“ und „Stand des Dienstes ins Gerät schreiben“.
- **Betriebsart:** Wechselt sie an der MODE-Taste, sendet der Dienst das passende Routing.

## Phase 2b: Umsetzung in 14 Schritten

Phase 2b lief am 22.12.2026 in den Schritten 0 bis 13 ab. Jeder Schritt endete mit Tests, einer Abnahme am Gerät und einem Commit.

Die Reihenfolge ging vom Sichersten zum Riskantesten: erst Code ohne Gerät, dann nur lesen, dann ein einzelnes Kommando, erst danach alles.

| Schritt | Inhalt |
| --- | --- |
| 13 | Abschluss: User-Dienst, Starter, `install.sh`, QR-Code, Dauerlauf, README; danach deploy-Ordner und Icon |
| – | Kanalgruppen (siehe eigener Abschnitt) |
| 12 | Dienst mit dem echten Gerät, Laufzeitmessung ping/pong |
| 11 | Seiten Ausgänge und Gerät; Startverhalten, PIN ändern, verbundene Geräte |
| 10 | Kanalzug, Master, beide Mixer-Seiten |
| 9 | Bedienelemente: Drehknopf, Fader, Pan, Tasten, Meter, Klappfeld |
| 8 | Grundgerüst der Web-Oberfläche: Skalierung, Seiten, Anmeldung |
| 7 | Dienst `us20x20d` mit WebSocket und PIN |
| 6 | Zustand, Dateien, Szenen |
| 5 | Alle Parameter über die Kommandozeile, geprüft mit Testton |
| 4 | Erstes Kommando: Kompressor Kanal 9 |
| 3 | Pegel lesen |
| 2 | USB-Zugriff, nur lesen: Statusabfrage |
| 1 | Protokollbibliothek ohne Gerät |
| 0 | Pakete, udev-Regel, Repository, Gerät aus der VM zurück |

Zu Beginn war eine GTK-Anwendung geplant. Der Wunsch, den Mixer auch vom Tablet aus zu bedienen, führte vor Schritt 1 zur Trennung in Dienst und Web-Oberfläche.

## Erkenntnisse am Gerät

Am echten Gerät wurden 53 von 54 Parametertests bestätigt; die eine Abweichung lag an einer falschen Erwartung, nicht am Gerät.

Gemessen wurde mit einem Testton über eine Kabelschleife von LINE OUT 3 nach LINE IN 9 (`tools/probe_alle.py`). Das Werkzeug sendet je einen Parameter und liest den Pegel von Kanal 9 und vom Master zurück.

**Antworten des Geräts:**

- Antworten kommen aus einer Warteschlange und hinken nach. Ein Element, das bei 64 Bytes abgeschnitten wird, kommt beim nächsten Lesen vollständig.
- Eine Pegelabfrage liefert alle 20 Kanäle und Master L/R in zwei Lesevorgängen, etwa 36 Runden pro Sekunde.
- Die Pegelreduktion des Kompressors beantwortet das Gerät nur für die letzte Anfrage einer Runde und nur zuverlässig als eigene Nachricht. Der Dienst fragt deshalb jede zweite Runde reihum einen Kanal mit eingeschaltetem Kompressor ab.

**Mixer:**

- Der Kanalpegel wird nach EQ und Kompressor, aber vor dem Fader gemessen.
- Mute schaltet auch die PRE-AUX-Sends stumm.
- Pan in der Mitte senkt um 3 dB.
- EQ ±12 dB und Kompressor-Gain stimmen genau.
- Nur AUX 1 speist den Reverb.
- Computer-Kanäle auf dem Stereo-Bus: ungerade links, gerade rechts.

**Speichern:**

- Ungespeicherte Änderungen gehen beim Ausschalten verloren; das Gerät lädt dann den gespeicherten Stand.
- Dauerhaft wird ein Stand erst mit „Im Gerät speichern“.

## Kanalgruppen

Nachbarkanäle lassen sich zu Gruppen verbinden; das ersetzt die LINK-Taste des Kompressors und entstand nach dem Abschluss von Schritt 12.

Das Gerät kennt nur einen Kompressor-Link für feste Paare 1+2, 3+4 usw. Gewünscht war stattdessen, beliebige Nachbarn verbinden zu können, mit gemeinsamen Fadern.

**Regeln:**

- Ein Kreisknopf zwischen zwei Namensfeldern verbindet (grünes +) oder trennt (rotes −). Mehrere Verbindungen ergeben eine Gruppe, etwa 3–5. Kanal 10 und 11 liegen auf verschiedenen Seiten und lassen sich nicht verbinden.
- **Gekoppelt:** alle Kompressor-Werte, S und M. Bei Paaren 1+2, 3+4 … schaltet der Dienst zusätzlich den echten Kompressor-Link im Gerät ein.
- **Einzeln:** Ø, EQ, AUX und Pan. Ø bleibt bewusst frei, weil gerade Paare wie Snare oben und unten unterschiedliche Polarität brauchen.
- **Fader** fahren gemeinsam in dB. Stößt einer oben an +6 dB, bleibt die Gruppe stehen. Rutscht einer unter −∞, merkt sich der Dienst den Abstand.
- **Einzeln verstellen:** Fader-Kappe 0,5 s halten (sie wird gelb), Alt-Taste mit der Maus, oder der Abgleich-Modus über die Taste ⇅ zwischen den Kanalnummern.

**Iterationen nach Rückmeldungen:**

1. Ein verschmolzenes Namensfeld wurde vom − verdeckt. Jetzt behält jeder Kanal sein Feld; ein Steg verbindet sie optisch.
2. Die ⇅-Taste war nicht anklickbar, weil das Nachbarfeld den Klick abfing. Sie sitzt jetzt zwischen den Nummern.
3. Langes Drücken am Tablet löste das Kontextmenü aus. Das ist jetzt abgeschaltet.
4. Ein Klappfeld verdeckte den halben Kopplungsknopf. Jetzt kommt nur das Klappfeld selbst nach vorn.
5. Steg mit 1-Pixel-Lücke und Schattenfuge, gelbe Leiste im Abgleich, abgeschnittener Kreis: behoben.

Im Zustand ist eine Gruppe der Pfad `link.<n>` (Kanal n mit n+1).

## Tests und Abnahme

Alle 51 automatischen Tests laufen ohne Gerät durch, und die Testliste von Schritt 13 ist am echten Gerät vollständig bestanden.

Die automatischen Tests (`python3 -m unittest discover -s tests`) prüfen Protokoll, Poller, Kommandozeile, Zustand mit Gruppen und den Dienst mit einem Schein-Gerät. Die Dienst-Tests decken unter anderem zwei Clients, PIN, Sperre, Szenen, externe Clock und HTTP ab.

| Test | Ergebnis |
| --- | --- |
| Alle Parameter mit Testton | 53 von 54, die Abweichung war eine falsche Erwartung |
| Ab- und Anstecken | Verbindung kommt nach etwa 2 s von selbst zurück |
| Betriebsart mit MODE-Taste wechseln | AUDIO I/F, MIXER, MIC PRE erkannt, Routing gesendet |
| Rechner und Tablet gleichzeitig | Fader laufen mit, Pegel auf beiden |
| Laufzeit im WLAN | Tablet etwa 11 ms hin und zurück, am Rechner 0,6 ms |
| Neustart von Dienst und Browser | Zustand und Anmeldung bleiben erhalten |
| Szenen am echten Gerät | Speichern, Laden, Löschen funktionieren |
| Dauerlauf 30 min, 2 Clients | CPU 7,9 % eines Kerns, Speicher konstant 68 MB, 19,6 Pegelmeldungen/s je Client, 13 500 Änderungen, 0 Fehler |

Die Oberfläche konnte während der Entwicklung nicht automatisch angesehen werden, weil Firefox als Snap in der Sandbox nicht headless lief. Jede Darstellung wurde deshalb von Hand am Rechner und am Tablet geprüft.

## Installation und Betrieb

Der Mixer läuft als User-Dienst `us20x20d` und startet mit jeder Anmeldung auf Port 8020.

**Installieren und aktualisieren:**

1. `mixer/tools/deploy_bauen.sh` erzeugt den Ordner `deploy/` mit Dienst, Oberfläche, Dienst- und Starter-Datei, Icon, udev-Regel und `install.sh`. Der Ordner steht nicht in git.
2. `mixer/deploy/install.sh` kopiert das Programm nach `~/.local/share/us20x20-mixer`, richtet Dienst und Starter ein und fragt beim ersten Mal nach der PIN.

Der Dienst läuft so unabhängig vom Entwicklungsordner. Eine neue Fassung kommt mit denselben zwei Befehlen.

| Ort | Inhalt |
| --- | --- |
| `~/.local/share/us20x20-mixer` | installiertes Programm, Stand in `VERSION` |
| `~/.config/us20x20` | Mixer-Zustand, Szenen, Einstellungen, PIN-Hash, Anmeldungen |
| `~/.config/systemd/user/us20x20d.service` | Dienst |
| Menü „TASCAM US-20x20“ | Starter „US-20x20 Mixer“, neben den Treiber-Startern |

**Bedienung:** am Rechner http://localhost:8020/, am Tablet die Adresse oder den QR-Code auf der Seite Gerät.

- **Protokoll:** `journalctl --user -u us20x20d -f`
- **Gerät freigeben:** Für die Kommandozeile oder das Panel in der VM vorher `systemctl --user stop us20x20d`; sonst ist das USB-Gerät belegt.

## Regeln während der Entwicklung

Das Gerät wird nicht mehr hergestellt und ist schwer zu ersetzen; deshalb galten feste Regeln, die das Programm zum Teil selbst durchsetzt.

| Regel | Umsetzung |
| --- | --- |
| Nur dokumentierte Kommandos senden, keine unbekannten Tags, keine Firmware-Funktionen | jede Nachricht wird vor dem Senden vollständig geprüft (`transport.check`) |
| „Im Gerät speichern“ nur mit Zustimmung | Dienst verlangt `ja:true`, Oberfläche fragt nach |
| Externe Clock nur mit Zustimmung, danach zurück auf INTERNAL | Dienst verlangt `ja:true`; beim kompletten Schreiben wird nur INTERNAL gesendet |
| Panel in der VM und eigenes Programm nie gleichzeitig am Gerät | Gerät vor jedem Wechsel per `virsh` umhängen bzw. Dienst stoppen |
| Vor Tonversuchen LINE OUT 1–2 und PHONES leise | vor jedem Test von Hand zugedreht |
| Rückkopplung über das Kabel LINE OUT 3 → LINE IN 9 vermeiden | Ausgang 3 bleibt auf Computer 3, auch in der MIXER-Belegung |
| Die PIN schützt nur vor versehentlichem Zugriff | Dienst nur im Heimnetz, nie im Internet; Sperre nach 5 Fehlversuchen |
| Fortschritt immer festhalten | Commit nach jedem abgenommenen Schritt, Stand im Implementierungsplan |

Der erste selbst gesendete Befehl in Schritt 4 war bewusst harmlos: Kompressor auf Kanal 9 ein und wieder aus, mit einer Person am Gerät.

## Offene Punkte und Ausblick

Der Mixer ist im Alltag nutzbar; offen sind nur Prüfungen, für die Quellen fehlten, und die Kernel-Variante als Phase 3.

- [ ] Pegel der digitalen Eingänge (COAX, OPTICAL) prüfen; es war keine digitale Quelle vorhanden.
- [ ] Gemeinsames Regeln beim Kompressor-Link messen; dafür braucht es zwei Eingänge mit verschiedenen Pegeln.
- [ ] Solo und interne Samplerate im MIXER-Betrieb am Gerät nachprüfen.

**Phase 3:** Ein zweites Backend `backend_alsa.py` könnte die Regler über ALSA-Steuerelemente eines Kernel-Mixer-Treibers ansprechen, nach dem Vorbild von `mixer_us16x08.c`. Oberfläche und WebSocket-Protokoll blieben dabei unverändert.
