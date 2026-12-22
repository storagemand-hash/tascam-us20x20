# TASCAM US-20x20 unter Linux – Treiber einrichten und nutzen

Dieser Ordner enthält alles, um das TASCAM US-20x20 auf einem Ubuntu-Rechner zuverlässig zu betreiben, auch mit aktivem Secure Boot.
Dafür wird der Linux-Audiotreiber `snd-usb-audio` mit zwei Korrekturen gebaut und vor der Nutzung geladen:

- **20 Kanäle nur bis 96 kHz:** Darüber nutzt der Treiber automatisch 12 Kanäle, denn mehr schafft das Gerät bei diesen Raten nicht.
- **Aufnahme ohne gleichzeitige Wiedergabe:** Ohne diese Korrektur bricht eine reine Aufnahme mit „Input/output error“ ab.
- Dazu kommt eine allgemeine Korrektur, damit Wiedergabe und Aufnahme mit unterschiedlicher Kanalzahl zusammen laufen.

Ausführliche Beschreibung, Hintergründe und Messergebnisse: `docs/TREIBER.md`.

## Erstes Einrichten (einmal pro Rechner)

Als normaler Benutzer, nicht mit sudo:

```bash
bash einrichten.sh
```

Das Skript installiert fehlende Pakete (fragt vorher), richtet bei aktivem Secure Boot den Signaturschlüssel ein, legt die Startmenü-Einträge an, baut den Treiber und lädt ihn.
Man kann es beliebig oft ausführen, erledigte Schritte überspringt es.

**Bei Secure Boot** hält das Skript einmal an und bittet um einen Neustart:

1. Neu starten. Ein blauer Bildschirm „MOK management“ erscheint und wartet nur kurz, also gleich eine Taste drücken.
2. Dort **Enroll MOK → Continue → Yes →** das eben vergebene Einmal-Passwort **→ Reboot**.
3. Danach `bash einrichten.sh` noch einmal ausführen.

## Vor jeder Nutzung

Der Treiber ist nicht dauerhaft installiert und muss nach jedem Neustart geladen werden.

- Startmenü: **„US-20x20: Treiber laden“** (Gruppe „TASCAM US-20x20“), oder
- `bash treiber-laden.sh`

Nach einem Kernel-Update baut das Skript den Treiber automatisch neu (1–2 Minuten).
Zurück zum Ubuntu-Treiber geht es mit „US-20x20: Treiber entladen“ bzw. `bash treiber-entladen.sh`, oder mit einem Neustart.

Es gibt nur ein `snd-usb-audio`. Wird ein anderer selbst gebauter Treiber geladen, z. B. der für das Eleven Rack, läuft das US-20x20 wieder ohne seine Korrekturen.

## Am Gerät

- Die MODE-Taste muss auf **AUDIO I/F** stehen. In MIC PRE und MIXER tauscht das Gerät kein Audio mit dem Computer aus. Das ist so vorgesehen.
- Unter PipeWire das Profil **„Pro Audio“** wählen, sonst gibt es nur 12 statt 20 Kanäle:
  `pactl set-card-profile alsa_card.usb-TASCAM_US-20x20_no_serial_number-00 pro-audio`

## Inhalt

| Datei | Zweck |
|---|---|
| `einrichten.sh` | alles einrichten (siehe oben) |
| `treiber-laden.sh` | Treiber laden, bei Bedarf vorher bauen (`-f` neu laden, `-b` neu bauen) |
| `treiber-entladen.sh` | zurück zum Ubuntu-Treiber |
| `bau/bauen.sh` | bauen und signieren (wird automatisch aufgerufen) |
| `bau/mok-einrichten.sh` | Secure-Boot-Schlüssel anlegen und eintragen |
| `bau/patches/` | die Treiber-Patches, maßgebliche Fassung |
| `desktop/` | Startmenü-Einträge anlegen (`einrichten.sh`) bzw. entfernen (`entfernen.sh`) |
| `icons/` | Symbole für das Startmenü |
| `tests/` | `pw-test.sh` (PipeWire) und `jack-test.sh` (JACK), Abschnitte 5.3/5.4 in `docs/TREIBER.md` |
| `docs/TREIBER.md` | ausführliche Anleitung, Hintergründe, Messergebnisse, Patch-Inhalte |
| `logs/` | entsteht beim Ausführen: Protokolle aller Skripte, bei Problemen dort nachsehen |

Wird der Ordner verschoben, `bash desktop/einrichten.sh` am neuen Ort ausführen, damit die Startmenü-Einträge wieder stimmen.
