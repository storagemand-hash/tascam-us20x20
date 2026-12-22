#!/bin/bash
# Runs a script in a terminal window (for the application menu entries "Load/Unload driver":
# sudo needs a terminal for the password). The window stays open until Enter is pressed.
#   bash in-terminal.sh <script> [arguments]
SCRIPT="$1"; shift
CMD="bash $(printf '%q ' "$SCRIPT" "$@"); echo; read -r -p 'Done. Enter = close window'"
if   command -v ptyxis         >/dev/null; then exec ptyxis --new-window -- bash -c "$CMD"
elif command -v gnome-terminal >/dev/null; then exec gnome-terminal -- bash -c "$CMD"
elif command -v kgx            >/dev/null; then exec kgx -e bash -c "$CMD"
elif command -v konsole        >/dev/null; then exec konsole -e bash -c "$CMD"
elif command -v xfce4-terminal >/dev/null; then exec xfce4-terminal -x bash -c "$CMD"
elif command -v x-terminal-emulator >/dev/null; then exec x-terminal-emulator -e bash -c "$CMD"
elif command -v xterm          >/dev/null; then exec xterm -e bash -c "$CMD"
else notify-send "TASCAM US-20x20" "No terminal found. Please run by hand: $SCRIPT" 2>/dev/null; exit 1
fi
