#!/bin/bash
# Startet ein Skript in einem Terminalfenster (für die Startmenü-Einträge "Treiber laden/entladen":
# sudo braucht ein Terminal für das Passwort). Das Fenster bleibt offen, bis Enter gedrückt wird.
#   bash in-terminal.sh <skript> [argumente]
SKRIPT="$1"; shift
CMD="bash $(printf '%q ' "$SKRIPT" "$@"); echo; read -r -p 'Fertig. Enter = Fenster schliessen'"
if   command -v ptyxis         >/dev/null; then exec ptyxis --new-window -- bash -c "$CMD"
elif command -v gnome-terminal >/dev/null; then exec gnome-terminal -- bash -c "$CMD"
elif command -v kgx            >/dev/null; then exec kgx -e bash -c "$CMD"
elif command -v konsole        >/dev/null; then exec konsole -e bash -c "$CMD"
elif command -v xfce4-terminal >/dev/null; then exec xfce4-terminal -x bash -c "$CMD"
elif command -v x-terminal-emulator >/dev/null; then exec x-terminal-emulator -e bash -c "$CMD"
elif command -v xterm          >/dev/null; then exec xterm -e bash -c "$CMD"
else notify-send "TASCAM US-20x20" "Kein Terminal gefunden. Bitte von Hand ausführen: $SKRIPT" 2>/dev/null; exit 1
fi
