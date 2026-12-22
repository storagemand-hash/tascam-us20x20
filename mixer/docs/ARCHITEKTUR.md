# Mixer: Architektur und WebSocket-Protokoll

## Aufbau

```
              Heimnetz / localhost, Port 8020
 Browser (Rechner) ─┐
                    ├── WebSocket (JSON) ──  us20x20d ── pyusb ── US-20x20
 Browser (Tablet) ──┘   + HTTP für die Seite     │
                                                 └── ~/.config/us20x20/ (Zustand, Szenen, PIN)
```

Das Gerät meldet seine Mixer-Werte nicht (nur Status und Pegel). Der Dienst führt deshalb den kompletten Mixer-Stand selbst; er ist die einzige Quelle. Jede Änderung geht an das Gerät und als Meldung an alle verbundenen Browser.

| Modul | Aufgabe |
|---|---|
| `us20x20/protocol.py` | Nachrichten bauen und zerlegen (TLV), Wertetabellen. Kein USB, kein Netz. Grundlage ist `USB-SCHNITTSTELLE.md` |
| `us20x20/transport.py` | USB über pyusb in eigenem Thread; prüft jede Nachricht vor dem Senden; Schein-Gerät für Tests |
| `us20x20/befehle.py` | einzelne Parameter in Nachrichten übersetzen |
| `us20x20/poller.py` | Pegel, Status und Kompressor-Reduktion abfragen (etwa 36 Runden/s) |
| `us20x20/state.py` | Mixer-Zustand, Kanalgruppen, Änderung → USB-Nachrichten |
| `us20x20/store.py` | Dateien in `~/.config/us20x20`: Zustand, Szenen, Einstellungen, PIN-Hash, Anmeldungen |
| `us20x20/device.py` | Verbindung zum Gerät, Ab- und Anstecken, Betriebsart |
| `us20x20/server.py` | WebSocket und HTTP, PIN, Verteilen an alle Clients, QR-Code |
| `us20x20/cli.py` | Kommandozeile: `status`, `meter`, `set` … |
| `web/` | HTML, CSS, JavaScript ohne Build-Schritt, Bühne 1280 × 900, skaliert |

## Pfade

Jeder Wert hat einen Pfad, den Dienst und Oberfläche gleich benutzen:

```
ch.<1–20>.name | fader | pan | mute | solo | phase          fader dB oder null (−∞), pan −20 … 20
ch.<n>.eq.on                                                EQ an/aus
ch.<n>.eq.<1–4>.gain | freq | q                             gain dB oder null (Low Cut, nur Band 1)
ch.<n>.comp.threshold | ratio | attack | release | gain | on
link.<1–19>                                                 Kanal n mit n+1 verbinden (nicht 10+11)
ch.<n>.aux.<1–4>.tap | level                                tap "aus" | "pre" | "post"
master.fader | mute
aux.<1–4>.master
reverb.type | predelay | time | diffusion | return | on
route.<audio|mixer>.<1–20>                                  "pc:3" | "master:L" | "aux:2"
device.pc_stereo | bypass | coax | clock | optical_high | rate
```

**Kanalgruppen:** Benachbarte verbundene Kanäle bilden eine Gruppe. Kompressor, Mute und Solo sind gleich; Fader fahren gemeinsam in dB; Phase, EQ, AUX und Pan bleiben je Kanal. Für Paare 1+2, 3+4 … schaltet der Dienst zusätzlich den Kompressor-Link im Gerät.

## Nachrichten

Client → Dienst:

| Nachricht | Zweck |
|---|---|
| `{"t":"hello","pin":"1234"}` oder `{"t":"hello","token":"…"}` | anmelden, innerhalb von 10 s |
| `{"t":"set","p":"ch.9.fader","v":-10}` | Wert ändern; `"einzeln":true` bewegt einen Fader ohne seine Gruppe |
| `{"t":"save","ja":true}` | im Gerät speichern |
| `{"t":"write_all"}` | kompletten Stand ins Gerät schreiben |
| `{"t":"scene.list"}`, `scene.save`, `scene.load`, `scene.delete` (mit `"name"`) | Szenen |
| `{"t":"ping","id":…,"rtt":ms}` | Laufzeitmessung, Antwort `pong` |
| `{"t":"config","start":"schreiben"\|"unveraendert"}` | Startverhalten |
| `{"t":"pin.change","old":"1234","new":"5678"}` | PIN ändern, alle Anmeldungen werden ungültig |

`set` auf `device.clock` (extern) oder `device.optical_high` braucht zusätzlich `"ja":true`.

Dienst → Client:

| Nachricht | Zweck |
|---|---|
| `{"t":"welcome","token":…,"snapshot":{…},"device":{…},"scenes":[…]}` | nach der Anmeldung |
| `{"t":"changed","c":[["ch.9.fader",-10], …]}` | Änderungen, an alle; mit `"force":true` als Korrektur an den Absender |
| `{"t":"device", …}` | Verbindung, Betriebsart, Clock, ungespeichert |
| `{"t":"meter","ch":[20],"m":[L,R],"gr":{"9":…}}` | Pegel, etwa 20-mal pro Sekunde |
| `{"t":"snapshot","snapshot":{…}}` | nach dem Laden einer Szene, an alle |
| `{"t":"scenes","list":[…]}` | Szenenliste |
| `{"t":"clients","list":[{"id","ip","agent","since","rtt"}]}` | verbundene Geräte |
| `{"t":"config","start":…,"addresses":[…]}` | Startverhalten, Adressen im Heimnetz (QR-Code unter `/qr/<i>.svg`) |
| `{"t":"pin.changed","token":…}` | neues Token nach PIN-Änderung |
| `{"t":"error","code":…,"msg":…}` | Fehler |

## Sicherheit

- Gesendet werden nur dokumentierte Nachrichten; `transport.py` prüft jede vor dem Senden.
- Speichern im Gerät und externe Clock nur mit ausdrücklicher Bestätigung (`"ja":true`).
- PIN mit Sperre nach 5 Fehlversuchen (60 s). Sie schützt vor versehentlichem Zugriff, nicht vor Angreifern: Der Dienst gehört nicht ins Internet.
