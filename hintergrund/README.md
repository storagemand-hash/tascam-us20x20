# Hintergrund

Material, das man für die Nutzung nicht braucht, das aber erklärt, woher das Wissen stammt.

| Ordner | Inhalt |
|---|---|
| `geraet/` | `geraeteinfo.md` (Sollverhalten laut Handbuch), `lsusb -v` in allen Betriebsarten und an USB 2.0, `versionen.txt` (Firmware, Treiber, Testumgebung), `US-20x20_Setting.ini` (Einstellungsdatei des Windows-Panels) |
| `protokoll-belege/` | `protocol.md`: jede Protokollaussage mit dem Mitschnitt, der sie belegt; `protokoll.md`: Rohprotokoll aller Panel-Experimente; `mitschnitt-plan.md`: Liste der Experimente |
| `werkzeuge/` | Analysewerkzeuge, siehe unten |
| `vm/` | Aufbau der Windows-VM zum Mitschneiden: `vm-einrichten.md`, `host-einrichten.sh` (libvirt, Samba, usbmon), `mitschnitt-dienst.sh`, Anleitung für den Analyse-Agenten in der VM, Docker-Einstellung aus Phase 1 |
| `design/` | Icon-Quellen in 1024 px |

## Werkzeuge

| Datei | Läuft auf | Zweck |
|---|---|---|
| `tascam_dekoder.py` | Linux, Windows | dekodiert die Vendor-Nachrichten eines Mitschnitts (braucht `tshark`) |
| `usb_auswertung.py` | Linux, Windows | zeigt alle Nicht-Audio-Transfers eines Mitschnitts als Tabelle |
| `pruefe_doku.py` | Windows-VM | prüft die Beispiele in `USB-SCHNITTSTELLE.md` gegen die Mitschnitte |
| `panel.py`, `mitschnitt.py` | Windows-VM | Panel per Maus bedienen und auf dem Host mitschneiden lassen |
| `ton.py`, `iso.py` | Windows-VM | Testton abspielen, Pegel aus dem Audio-Strom eines Mitschnitts lesen |

Die Mitschnitte selbst (etwa 700 MB) sind nicht im Repository. Die Skripte erwarten sie im Archiv neben dem Repository (`../tascam-us20x20-archiv/mitschnitte/`) (dort als `mitschnitte.zip`, vorher entpacken) oder über die Umgebungsvariable `MITSCHNITTE`. Die Anleitungen in `vm/` beschreiben den ursprünglichen Aufbau mit der Freigabe als Laufwerk `Z:`; die Pfade dort sind historisch.

Das Kernel-Vorbild für einen späteren Mixer-Treiber ist `sound/usb/mixer_us16x08.c` (Schwestergerät US-16x08) im Linux-Kernel.
