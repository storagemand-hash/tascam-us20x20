# Mixer für das TASCAM US-20x20

Mixer, Routing und Geräteeinstellungen des TASCAM US-20x20 unter Linux steuern. Die Bedienung läuft über eine Web-Oberfläche, am Rechner wie am Tablet.

## Installation

Für den Betrieb wird zuerst der Ordner `deploy/` gebaut. Er enthält nur, was zum Laufen nötig ist: Dienst, Web-Oberfläche, Dienst- und Starter-Datei, udev-Regel und `install.sh`. Er steht nicht in git, sondern wird bei Bedarf neu erzeugt.

```sh
tools/deploy_bauen.sh        # erzeugt deploy/ aus dem aktuellen Stand
cd deploy
./install.sh --system        # zeigt die einmaligen sudo-Befehle (Pakete, udev-Regel)
./install.sh                 # installieren oder aktualisieren
```

`install.sh` kopiert das Programm nach `~/.local/share/us20x20-mixer` und richtet den User-Dienst `us20x20d` (Port 8020, startet mit der Anmeldung) und den Starter „US-20x20 Mixer“ ein. Beim ersten Mal fragt es nach einer PIN. Der Dienst läuft danach unabhängig vom Entwicklungsordner; eine neue Fassung kommt mit `tools/deploy_bauen.sh` und erneutem `./install.sh`.

Entfernen: `deploy/install.sh --entfernen`. Zustand, Szenen und PIN bleiben in `~/.config/us20x20`.

## Benutzen

- **Am Rechner:** Starter „US-20x20 Mixer“ oder http://localhost:8020/ öffnen.
- **Am Tablet:** Die Seite **Gerät** zeigt unter „Tablet verbinden“ die Adresse im Heimnetz und einen QR-Code. Nach der PIN merkt sich das Tablet die Anmeldung 180 Tage lang.
- **Seiten:**
  - **Analog 1–10 und Digital 11–20:** Kanalzüge mit Kompressor, EQ, AUX, Pan, Fader, Solo, Mute, Phase und Name, rechts der Master mit Reverb.
  - **Ausgänge:** Quelle je Ausgang.
  - **Gerät:**
    - Status, Clock, Digitalformat
    - Startverhalten, Szenen
    - Speichern im Gerät
    - PIN und verbundene Geräte

Gut zu wissen:
- **Das Gerät meldet seine Mixer-Werte nicht.** Der Dienst kennt nur den Stand, den er selbst gesendet und gespeichert hat. Mit dem Startverhalten „schreiben“ bringt er beim Verbinden das Gerät auf diesen Stand.
- **Änderungen sind sofort zu hören, gehen beim Ausschalten aber verloren.** Dauerhaft bleiben sie erst mit „Im Gerät speichern“, das vorher nachfragt.
- **Eine externe Clock (WORD, COAXIAL, OPTICAL) schaltet erst nach einer Rückfrage.**
- **Die PIN schützt vor versehentlichem Zugriff, nicht vor Angreifern im WLAN.** Der Dienst gehört nicht ins Internet.
- **Nicht gleichzeitig mit dem Tascam-Panel (z. B. in einer Windows-VM) am Gerät benutzen.**

Kommandos:

```sh
systemctl --user status us20x20d        # läuft der Dienst?
journalctl --user -u us20x20d -f        # Protokoll
systemctl --user restart us20x20d
bin/us20x20d --set-pin                  # PIN neu setzen (Dienst danach neu starten)
bin/us20x20d --fake --port 18020        # zum Ausprobieren ohne Gerät
python3 -m us20x20.cli status           # Gerätestatus auf der Kommandozeile (Dienst vorher stoppen)
python3 -m us20x20.cli meter --spitzen  # Pegel auf der Kommandozeile
```

Der Dienst und die Kommandozeile können nicht gleichzeitig auf das Gerät zugreifen.

## Entwicklung

```sh
python3 -m unittest discover -s tests        # Tests, ohne Gerät
python3 tools/dauerlauf.py --pin 1234 --port 8020 --url ws://127.0.0.1:8020/ws --minuten 30
```

`tools/probe_alle.py` prüft alle Parameter am Gerät mit einem Testton über die Schleife LINE OUT 3 → LINE IN 9. Vorher die Abhörregler zudrehen.

| Ordner | Inhalt |
|---|---|
| `docs/USB-SCHNITTSTELLE.md` | **maßgebliche Beschreibung des USB-Protokolls** |
| `docs/ARCHITEKTUR.md` | Aufbau des Dienstes, Pfade, WebSocket-Nachrichten |
| `us20x20/` | Dienst `us20x20d` in Python: Protokoll, USB, Zustand, WebSocket, Kommandozeile |
| `web/` | Web-Oberfläche (HTML, CSS, JavaScript ohne Build-Schritt); `probe.html` ist eine Testseite für die Bedienelemente |
| `contrib/` | systemd-User-Dienst, Starter, udev-Regel, `install.sh`, README für deploy |
| `tests/` | Tests mit unittest, Testdaten aus den USB-Mitschnitten |
| `tools/` | `deploy_bauen.sh`, Dauerlauf, Messungen am Gerät, `mitschnitte_extrahieren.py` (erzeugt `tests/daten/`) |
| `deploy/` | von `tools/deploy_bauen.sh` erzeugt, nicht in git |

Der Entwicklungsverlauf steht in `../entwicklung/`, Belege und Analysewerkzeuge in `../hintergrund/`.

## Ausblick Phase 3

Ein zweites Backend `backend_alsa.py` könnte die Regler über die ALSA-Steuerelemente eines Kernel-Treibers ansprechen, sobald es den gibt. Web-Oberfläche und WebSocket-Protokoll bleiben dabei unverändert.
