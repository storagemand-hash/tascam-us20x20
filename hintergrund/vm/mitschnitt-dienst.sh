#!/usr/bin/env bash
# Mitschnitt-Dienst auf dem Host: führt Mitschnitt-Aufträge aus der VM aus.
#
# Die VM (Claude Code) legt in Z:\auftraege\ eine Datei NAME.auftrag an, Inhalt: Dauer in Sekunden.
# Der Dienst startet dann dumpcap auf usbmon4 und schreibt
#   NAME.laeuft   sobald der Mitschnitt läuft (erst dann die Aktion im Panel ausführen)
#   NAME.fertig   wenn er beendet ist (Inhalt: dumpcap-Zusammenfassung)
#   NAME.fehler   bei ungültigem Auftrag oder dumpcap-Fehler
# Die Datei landet in ~/tascam-data/windows-uebergabe/mitschnitte/NAME.pcapng (= Z:\windows-uebergabe\mitschnitte\).
#
# Start (als normaler Benutzer, kein sudo):  bash ~/Documents/mitschnitt-dienst.sh
# Beenden: Strg+C
set -uo pipefail

DATEN="$HOME/tascam-data"
AUF="$DATEN/auftraege"
ZIEL="$DATEN/windows-uebergabe/mitschnitte"
IFACE="${IFACE:-usbmon4}"
mkdir -p "$AUF" "$ZIEL"

echo "Mitschnitt-Dienst: Aufträge in $AUF, Schnittstelle $IFACE. Beenden mit Strg+C."
while true; do
  for f in "$AUF"/*.auftrag; do
    [ -e "$f" ] || continue
    name=$(basename "$f" .auftrag)
    dauer=$(tr -dc '0-9' < "$f" | head -c 4)
    rm -f "$f"
    if ! [[ "$name" =~ ^[A-Za-z0-9_.+-]{1,80}$ ]] || [ -z "$dauer" ] || [ "$dauer" -lt 1 ] || [ "$dauer" -gt 900 ]; then
      echo "ungültiger Auftrag: '$name' Dauer '$dauer' (Name: A-Z a-z 0-9 _ . + -, Dauer 1–900 s)" > "$AUF/$name.fehler"
      echo "$(date +%T) ungültig: $name"
      continue
    fi
    datei="$ZIEL/$name.pcapng"
    if [ -e "$datei" ]; then
      echo "Datei existiert schon: $datei – anderen Namen wählen" > "$AUF/$name.fehler"
      echo "$(date +%T) existiert schon: $name"
      continue
    fi
    echo "$(date +%T) Start: $name ($dauer s)"
    dumpcap -q -i "$IFACE" -a "duration:$dauer" -w "$datei" > "$AUF/$name.log" 2>&1 &
    pid=$!
    sleep 1
    if kill -0 "$pid" 2>/dev/null; then
      date +%FT%T > "$AUF/$name.laeuft"
    fi
    if wait "$pid"; then
      chmod 644 "$datei"
      info=$(grep -o 'Packets captured: [0-9]*' "$AUF/$name.log")
      mv "$AUF/$name.log" "$AUF/$name.fertig"
      echo "$(date +%T) fertig: $name ($info)"
    else
      mv "$AUF/$name.log" "$AUF/$name.fehler"
      echo "$(date +%T) FEHLER: $name"
    fi
    rm -f "$AUF/$name.laeuft"
  done
  sleep 0.5
done
