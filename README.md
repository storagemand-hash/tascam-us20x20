# TASCAM US-20x20 unter Linux

Das TASCAM US-20x20 ist ein USB-Audio-Interface mit eingebautem DSP-Mixer. Der Hersteller liefert dafür nur einen Windows-Treiber mit Settings Panel und pflegt ihn nicht mehr.
Dieses Repository macht das Gerät unter Linux vollständig nutzbar:

- **Audio:** zwei Korrekturen am Kernel-Treiber `snd-usb-audio`, gebaut und geladen per Skript, auch mit Secure Boot.
- **Mixer:** ein Dienst steuert EQ, Kompressor, Fader, AUX, Reverb, Routing und Clock des Geräts. Bedient wird er über eine Web-Oberfläche am Rechner oder am Tablet.

Getestet mit Ubuntu 26.04, Kernel 7.0, Firmware 2.00 des Geräts.

## Aufbau

| Ordner | Inhalt | Einstieg |
|---|---|---|
| [`treiber/`](treiber/) | Patches für `snd-usb-audio`, Skripte zum Bauen, Signieren und Laden, Tests für PipeWire und JACK | [`treiber/README.md`](treiber/README.md) |
| [`mixer/`](mixer/) | Dienst `us20x20d` (Python) und Web-Oberfläche, Tests | [`mixer/README.md`](mixer/README.md) |
| [`entwicklung/`](entwicklung/) | Entwicklungsverlauf von der ersten Analyse bis zum fertigen Mixer, GUI-Entwürfe | [`entwicklung/README.md`](entwicklung/README.md) |
| [`hintergrund/`](hintergrund/) | Gerätedaten, Belege zur Protokollanalyse, Analysewerkzeuge, VM-Aufbau | [`hintergrund/README.md`](hintergrund/README.md) |

## Schnellstart

```bash
# 1. Audio: Treiber einrichten (einmal pro Rechner, fragt nach sudo)
bash treiber/einrichten.sh

# 2. Mixer installieren
mixer/tools/deploy_bauen.sh
mixer/deploy/install.sh --system    # zeigt die einmaligen sudo-Befehle (Pakete, udev-Regel)
mixer/deploy/install.sh             # installiert den User-Dienst, fragt nach einer PIN
```

Danach läuft der Mixer unter http://localhost:8020/.

Der Kernel-Quellcode ist nicht im Repository. `treiber/bau/bauen.sh` holt ihn aus dem Ubuntu-Paket `linux-source` passend zum laufenden Kernel, wendet die Patches an und baut nur das Modul.

## Entwicklung

- Gearbeitet wird auf dem Zweig `develop`; `main` enthält nur abgenommene Stände.
- Jede Änderung kommt mit ihren Testfällen: `treiber/tests/`, `mixer/tests/`.
- Mixer-Tests ohne Gerät: `cd mixer && python3 -m unittest discover -s tests`
- Große Dateien (USB-Mitschnitte, Handbücher, Windows-Installer) liegen nicht im Repository, sondern in einem Archiv daneben (`../tascam-us20x20-archiv/`). Werkzeuge, die sie brauchen, finden sie dort oder über eine Umgebungsvariable.

## Sicherheit am Gerät

Der Mixer sendet nur Nachrichten, die in [`mixer/docs/USB-SCHNITTSTELLE.md`](mixer/docs/USB-SCHNITTSTELLE.md) dokumentiert sind; Firmware-Funktionen werden nie angesprochen. Speichern im Gerät und externe Clock verlangen eine Bestätigung. Die PIN schützt nur vor versehentlichem Zugriff im Heimnetz: Der Dienst gehört nicht ins Internet.

## Lizenz

GPL-2.0, siehe [`LICENSE`](LICENSE). TASCAM ist eine Marke der TEAC Corporation; dieses Projekt steht in keiner Verbindung zum Hersteller.
