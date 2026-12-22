#!/bin/sh
# Installation des US-20x20-Mixers für den angemeldeten Benutzer, aus dem deploy-Ordner heraus.
# Das Programm wird nach ~/.local/share/us20x20-mixer kopiert; der Dienst läuft von dort,
# unabhängig vom Entwicklungsordner. Ein erneuter Aufruf aktualisiert und startet den Dienst neu.
#
#   ./install.sh            installieren oder aktualisieren (ohne sudo)
#   ./install.sh --system   zeigt die Befehle, die einmalig mit sudo nötig sind (Pakete, udev-Regel)
#   ./install.sh --entfernen  Dienst und Starter wieder entfernen (Zustand in ~/.config/us20x20 bleibt)
set -eu
QUELLE=$(cd "$(dirname "$0")" && pwd)
PROJEKT="$HOME/.local/share/us20x20-mixer"
UNIT_DIR="$HOME/.config/systemd/user"
APP_DIR="$HOME/.local/share/applications"
ICON_DIR="$HOME/.local/share/icons/hicolor/256x256/apps"

case "${1:-}" in
--system)
    cat <<TEXT
Einmalig mit sudo ausführen:

  sudo apt install python3-usb python3-websockets qrencode
  sudo cp "$QUELLE/contrib/70-us20x20.rules" /etc/udev/rules.d/
  sudo udevadm control --reload && sudo udevadm trigger

Danach das Gerät einmal ab- und wieder anstecken.
TEXT
    exit 0 ;;
--entfernen)
    systemctl --user disable --now us20x20d.service 2>/dev/null || true
    rm -f "$UNIT_DIR/us20x20d.service" "$APP_DIR/us20x20-mixer.desktop" "$ICON_DIR/us20x20-mixer.png"
    rm -rf "$PROJEKT"
    systemctl --user daemon-reload
    echo "Dienst, Starter und $PROJEKT entfernt. Zustand und Szenen liegen weiter in ~/.config/us20x20."
    exit 0 ;;
"") ;;
*) echo "Unbekannte Option: $1" >&2; exit 2 ;;
esac

fehlt=""
python3 -c "import usb.core" 2>/dev/null || fehlt="$fehlt python3-usb"
python3 -c "import websockets.asyncio.server" 2>/dev/null || fehlt="$fehlt python3-websockets"
if [ -n "$fehlt" ]; then
    echo "Es fehlen Pakete:$fehlt"
    echo "Bitte zuerst  ./install.sh --system  lesen und die Befehle mit sudo ausführen."
    exit 1
fi
command -v qrencode >/dev/null || echo "Hinweis: qrencode fehlt, die Seite Gerät zeigt dann keinen QR-Code."
[ -f /etc/udev/rules.d/70-us20x20.rules ] || echo "Hinweis: udev-Regel fehlt, siehe  ./install.sh --system"

for d in us20x20 web bin contrib; do
    [ -d "$QUELLE/$d" ] || { echo "$QUELLE/$d fehlt: install.sh aus dem deploy-Ordner starten" >&2; exit 1; }
done

# Programm kopieren (alte Fassung ersetzen)
mkdir -p "$PROJEKT" "$UNIT_DIR" "$APP_DIR"
for d in us20x20 web bin contrib; do
    rm -rf "$PROJEKT/$d"
    cp -r "$QUELLE/$d" "$PROJEKT/$d"
done
cp "$QUELLE/VERSION" "$QUELLE/README.md" "$QUELLE/install.sh" "$PROJEKT/" 2>/dev/null || true
echo "Programm nach $PROJEKT kopiert ($(cat "$PROJEKT/VERSION" 2>/dev/null || echo 'Version unbekannt'))"

sed "s#@PROJEKT@#$PROJEKT#" "$PROJEKT/contrib/us20x20d.service" > "$UNIT_DIR/us20x20d.service"
cp "$PROJEKT/contrib/us20x20-mixer.desktop" "$APP_DIR/"
# Symbol; Kategorie X-US20x20 legt den Starter in die Menügruppe „TASCAM US-20x20“ des Treiber-Pakets, falls vorhanden
mkdir -p "$ICON_DIR"
cp "$PROJEKT/contrib/us20x20-mixer.png" "$ICON_DIR/"
update-desktop-database "$APP_DIR" 2>/dev/null || true
gtk-update-icon-cache -f -t "$HOME/.local/share/icons/hicolor" 2>/dev/null || true
systemctl --user daemon-reload

if ! python3 -c "
import sys; sys.path.insert(0, '$PROJEKT')
from us20x20.store import Store
sys.exit(0 if Store().load_config().get('pin_hash') else 1)"; then
    echo "Noch keine PIN gesetzt. Jetzt festlegen (4–12 Ziffern):"
    "$PROJEKT/bin/us20x20d" --set-pin
fi

systemctl --user enable us20x20d.service
systemctl --user restart us20x20d.service
echo
echo "Fertig. Der Dienst startet ab jetzt mit der Anmeldung."
echo "  Am Rechner:  Starter „US-20x20 Mixer“ oder http://localhost:8020/"
echo "  Status:      systemctl --user status us20x20d"
echo "  Protokoll:   journalctl --user -u us20x20d -f"
