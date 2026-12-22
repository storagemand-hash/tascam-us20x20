#!/bin/bash
# Creates two application menu entries with the US-20x20 icon, collected in the group "TASCAM US-20x20" (no sudo):
#   US-20x20: Load driver, US-20x20: Unload driver
# Group: GNOME (Ubuntu) gets an app folder (gsettings), other desktops (XFCE, KDE, MATE …)
# a submenu (freedesktop menu file). Both are created, each desktop uses its own.
# The entries point to this folder. If the folder is moved: run this script there once more.
# Remove: bash remove.sh
set -e
D="$(cd "$(dirname "$0")/.." && pwd)"
APPS="$HOME/.local/share/applications"
ICONS="$HOME/.local/share/icons/hicolor/256x256/apps"
DIRS="$HOME/.local/share/desktop-directories"
MENUS="$HOME/.config/menus/applications-merged"
GROUP="TASCAM US-20x20"
CAT="X-US20x20"             # own category: all entries of the group
mkdir -p "$APPS" "$ICONS" "$DIRS" "$MENUS"
cp -f "$D"/icons/us20x20*.png "$ICONS/"

# entry <file> <Name> <Comment> <Exec> <Icon>
entry() {
  cat > "$APPS/$1" <<E
[Desktop Entry]
Type=Application
Name=$2
Comment=$3
Exec=$4
Icon=$5
Terminal=false
Categories=$CAT;
E
}

entry us20x20-load-driver.desktop "US-20x20: Load driver" \
  "Load the US-20x20 driver, build it first if needed (asks for the sudo password)" \
  "bash \"$D/desktop/in-terminal.sh\" \"$D/load-driver.sh\"" us20x20-load-driver
entry us20x20-unload-driver.desktop "US-20x20: Unload driver" \
  "Back to the normal Ubuntu driver (asks for the sudo password)" \
  "bash \"$D/desktop/in-terminal.sh\" \"$D/unload-driver.sh\"" us20x20-unload-driver

# --- Group for XFCE, KDE, MATE, Cinnamon … (freedesktop menu specification)
cat > "$DIRS/us20x20.directory" <<E
[Desktop Entry]
Type=Directory
Name=$GROUP
Icon=us20x20
E
cat > "$MENUS/us20x20.menu" <<E
<!DOCTYPE Menu PUBLIC "-//freedesktop//DTD Menu 1.0//EN"
 "http://www.freedesktop.org/standards/menu-spec/1.0/menu.dtd">
<Menu>
  <Name>Applications</Name>
  <Menu>
    <Name>$GROUP</Name>
    <Directory>us20x20.directory</Directory>
    <Include><Category>$CAT</Category></Include>
    <Layout>
      <Filename>us20x20-load-driver.desktop</Filename>
      <Filename>us20x20-unload-driver.desktop</Filename>
      <Merge type="all"/>
    </Layout>
  </Menu>
</Menu>
E

# --- Group for GNOME: app folder
if gsettings list-schemas 2>/dev/null | grep -qx org.gnome.desktop.app-folders; then
  S="org.gnome.desktop.app-folders.folder:/org/gnome/desktop/app-folders/folders/us20x20/"
  gsettings set "$S" name "$GROUP"
  gsettings set "$S" categories "['$CAT']"
  gsettings set "$S" apps "['us20x20-load-driver.desktop', 'us20x20-unload-driver.desktop']"
  # Add the folder to the list, existing folders are kept
  NEW=$(gsettings get org.gnome.desktop.app-folders folder-children | python3 -I -c '
import ast, sys
t = sys.stdin.read().strip().removeprefix("@as ")
l = ast.literal_eval(t) if t else []
if "us20x20" not in l: l.append("us20x20")
print(repr(l))')
  gsettings set org.gnome.desktop.app-folders folder-children "$NEW"
  echo "GNOME app folder \"$GROUP\" created."
fi

update-desktop-database "$APPS" 2>/dev/null || true
gtk-update-icon-cache -f -t "$HOME/.local/share/icons/hicolor" 2>/dev/null || true
echo "Application menu group \"$GROUP\" with: Load driver, Unload driver"
