#!/bin/sh
# Installs the US-20x20 mixer for the logged-in user, run from the deploy folder.
# The program is copied to ~/.local/share/us20x20-mixer; the service runs from there,
# independent of the development folder. Running it again updates and restarts the service.
#
#   ./install.sh            install or update (without sudo)
#   ./install.sh --system   shows the commands that need sudo once (packages, udev rule)
#   ./install.sh --remove   remove the service and launcher again (state in ~/.config/us20x20 is kept)
set -eu
SOURCE=$(cd "$(dirname "$0")" && pwd)
PROJECT="$HOME/.local/share/us20x20-mixer"
UNIT_DIR="$HOME/.config/systemd/user"
APP_DIR="$HOME/.local/share/applications"
ICON_DIR="$HOME/.local/share/icons/hicolor/256x256/apps"

case "${1:-}" in
--system)
    cat <<TEXT
Run once with sudo:

  sudo apt install python3-usb python3-websockets qrencode
  sudo cp "$SOURCE/contrib/70-us20x20.rules" /etc/udev/rules.d/
  sudo udevadm control --reload && sudo udevadm trigger

Then unplug the device once and plug it back in.
TEXT
    exit 0 ;;
--remove)
    systemctl --user disable --now us20x20d.service 2>/dev/null || true
    rm -f "$UNIT_DIR/us20x20d.service" "$APP_DIR/us20x20-mixer.desktop" "$ICON_DIR/us20x20-mixer.png"
    rm -rf "$PROJECT"
    systemctl --user daemon-reload
    echo "Removed the service, launcher and $PROJECT. State and scenes remain in ~/.config/us20x20."
    exit 0 ;;
"") ;;
*) echo "Unknown option: $1" >&2; exit 2 ;;
esac

missing=""
python3 -c "import usb.core" 2>/dev/null || missing="$missing python3-usb"
python3 -c "import websockets.asyncio.server" 2>/dev/null || missing="$missing python3-websockets"
if [ -n "$missing" ]; then
    echo "Missing packages:$missing"
    echo "Please read  ./install.sh --system  first and run the commands with sudo."
    exit 1
fi
command -v qrencode >/dev/null || echo "Note: qrencode is missing, the Device page will then show no QR code."
[ -f /etc/udev/rules.d/70-us20x20.rules ] || echo "Note: udev rule is missing, see  ./install.sh --system"

for d in us20x20 web bin contrib; do
    [ -d "$SOURCE/$d" ] || { echo "$SOURCE/$d is missing: run install.sh from the deploy folder" >&2; exit 1; }
done

# Copy the program (replace the old version)
mkdir -p "$PROJECT" "$UNIT_DIR" "$APP_DIR"
for d in us20x20 web bin contrib; do
    rm -rf "$PROJECT/$d"
    cp -r "$SOURCE/$d" "$PROJECT/$d"
done
cp "$SOURCE/VERSION" "$SOURCE/README.md" "$SOURCE/install.sh" "$PROJECT/" 2>/dev/null || true
echo "Program copied to $PROJECT ($(cat "$PROJECT/VERSION" 2>/dev/null || echo 'version unknown'))"

sed "s#@PROJECT@#$PROJECT#" "$PROJECT/contrib/us20x20d.service" > "$UNIT_DIR/us20x20d.service"
cp "$PROJECT/contrib/us20x20-mixer.desktop" "$APP_DIR/"
# Icon; category X-US20x20 puts the launcher into the menu group "TASCAM US-20x20" of the driver package, if present
mkdir -p "$ICON_DIR"
cp "$PROJECT/contrib/us20x20-mixer.png" "$ICON_DIR/"
update-desktop-database "$APP_DIR" 2>/dev/null || true
gtk-update-icon-cache -f -t "$HOME/.local/share/icons/hicolor" 2>/dev/null || true
systemctl --user daemon-reload

if ! python3 -c "
import sys; sys.path.insert(0, '$PROJECT')
from us20x20.store import Store
sys.exit(0 if Store().load_config().get('pin_hash') else 1)"; then
    echo "No PIN set yet. Set it now (4–12 digits):"
    "$PROJECT/bin/us20x20d" --set-pin
fi

systemctl --user enable us20x20d.service
systemctl --user restart us20x20d.service
echo
echo "Done. From now on the service starts when you log in."
echo "  On the computer:  launcher \"US-20x20 Mixer\" or http://localhost:8020/"
echo "  Status:           systemctl --user status us20x20d"
echo "  Log:              journalctl --user -u us20x20d -f"
