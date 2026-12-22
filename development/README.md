# Entwicklung

Wie das Projekt entstanden ist, von der ersten Bestandsaufnahme bis zum installierten Mixer.

| Datei | Inhalt |
|---|---|
| [`DEVELOPMENT.md`](DEVELOPMENT.md) | Gesamtverlauf: Phase 1 (Audio), 2a (Protokoll entschlüsseln), 2b (Mixer in 14 Schritten), Kanalgruppen, Tests, Regeln, offene Punkte |
| [`mockups/`](mockups/) | Entwürfe der Oberfläche als HTML. Abgenommen ist Variante B (Dateien mit `2` im Namen); `canvas.json` ordnet sie an |

Die ausführliche technische Beschreibung jedes Teils steht nicht hier, sondern bei ihm:

- Treiber: [`../driver/docs/DRIVER.md`](../driver/docs/DRIVER.md)
- USB-Protokoll: [`../mixer/docs/USB-PROTOCOL.md`](../mixer/docs/USB-PROTOCOL.md)
- Mixer-Aufbau: [`../mixer/docs/ARCHITECTURE.md`](../mixer/docs/ARCHITECTURE.md)

Für eine Änderung gilt: auf `develop` arbeiten, Testfälle im `tests/`-Ordner des Teils ergänzen, `DEVELOPMENT.md` um den Schritt erweitern.
