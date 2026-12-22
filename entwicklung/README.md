# Entwicklung

Wie das Projekt entstanden ist, von der ersten Bestandsaufnahme bis zum installierten Mixer.

| Datei | Inhalt |
|---|---|
| [`ENTWICKLUNG.md`](ENTWICKLUNG.md) | Gesamtverlauf: Phase 1 (Audio), 2a (Protokoll entschlüsseln), 2b (Mixer in 14 Schritten), Kanalgruppen, Tests, Regeln, offene Punkte |
| [`entwurf/`](entwurf/) | Entwürfe der Oberfläche als HTML. Abgenommen ist Variante B (Dateien mit `2` im Namen); `canvas.json` ordnet sie an |

Die ausführliche technische Beschreibung jedes Teils steht nicht hier, sondern bei ihm:

- Treiber: [`../treiber/docs/TREIBER.md`](../treiber/docs/TREIBER.md)
- USB-Protokoll: [`../mixer/docs/USB-SCHNITTSTELLE.md`](../mixer/docs/USB-SCHNITTSTELLE.md)
- Mixer-Aufbau: [`../mixer/docs/ARCHITEKTUR.md`](../mixer/docs/ARCHITEKTUR.md)

Für eine Änderung gilt: auf `develop` arbeiten, Testfälle im `tests/`-Ordner des Teils ergänzen, `ENTWICKLUNG.md` um den Schritt erweitern.
