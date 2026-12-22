#!/bin/bash
# Legt zwei Startmenü-Einträge mit US-20x20-Symbol an, gesammelt in der Gruppe "TASCAM US-20x20" (kein sudo):
#   US-20x20: Treiber laden, US-20x20: Treiber entladen
# Gruppe: GNOME (Ubuntu) bekommt einen App-Ordner (gsettings), andere Desktops (XFCE, KDE, MATE …)
# ein Untermenü (freedesktop-Menüdatei). Beides wird angelegt, der jeweilige Desktop nimmt seins.
# Die Einträge zeigen auf diesen Ordner. Wird der Ordner verschoben: dieses Skript dort noch einmal ausführen.
# Entfernen: bash entfernen.sh
set -e
D="$(cd "$(dirname "$0")/.." && pwd)"
APPS="$HOME/.local/share/applications"
ICONS="$HOME/.local/share/icons/hicolor/256x256/apps"
DIRS="$HOME/.local/share/desktop-directories"
MENUS="$HOME/.config/menus/applications-merged"
GRUPPE="TASCAM US-20x20"
KAT="X-US20x20"             # eigene Kategorie: alle Einträge der Gruppe
mkdir -p "$APPS" "$ICONS" "$DIRS" "$MENUS"
cp -f "$D"/icons/us20x20*.png "$ICONS/"

# eintrag <datei> <Name> <Kommentar> <Exec> <Icon>
eintrag() {
  cat > "$APPS/$1" <<E
[Desktop Entry]
Type=Application
Name=$2
Comment=$3
Exec=$4
Icon=$5
Terminal=false
Categories=$KAT;
E
}

eintrag us20x20-treiber-laden.desktop "US-20x20: Treiber laden" \
  "US-20x20-Treiber laden, bei Bedarf vorher bauen (fragt nach dem sudo-Passwort)" \
  "bash \"$D/desktop/im-terminal.sh\" \"$D/treiber-laden.sh\"" us20x20-treiber-laden
eintrag us20x20-treiber-entladen.desktop "US-20x20: Treiber entladen" \
  "Zurück zum normalen Ubuntu-Treiber (fragt nach dem sudo-Passwort)" \
  "bash \"$D/desktop/im-terminal.sh\" \"$D/treiber-entladen.sh\"" us20x20-treiber-entladen

# --- Gruppe für XFCE, KDE, MATE, Cinnamon … (freedesktop-Menüspezifikation)
cat > "$DIRS/us20x20.directory" <<E
[Desktop Entry]
Type=Directory
Name=$GRUPPE
Icon=us20x20
E
cat > "$MENUS/us20x20.menu" <<E
<!DOCTYPE Menu PUBLIC "-//freedesktop//DTD Menu 1.0//EN"
 "http://www.freedesktop.org/standards/menu-spec/1.0/menu.dtd">
<Menu>
  <Name>Applications</Name>
  <Menu>
    <Name>$GRUPPE</Name>
    <Directory>us20x20.directory</Directory>
    <Include><Category>$KAT</Category></Include>
    <Layout>
      <Filename>us20x20-treiber-laden.desktop</Filename>
      <Filename>us20x20-treiber-entladen.desktop</Filename>
      <Merge type="all"/>
    </Layout>
  </Menu>
</Menu>
E

# --- Gruppe für GNOME: App-Ordner
if gsettings list-schemas 2>/dev/null | grep -qx org.gnome.desktop.app-folders; then
  S="org.gnome.desktop.app-folders.folder:/org/gnome/desktop/app-folders/folders/us20x20/"
  gsettings set "$S" name "$GRUPPE"
  gsettings set "$S" categories "['$KAT']"
  gsettings set "$S" apps "['us20x20-treiber-laden.desktop', 'us20x20-treiber-entladen.desktop']"
  # Ordner in die Liste aufnehmen, vorhandene Ordner bleiben erhalten
  NEU=$(gsettings get org.gnome.desktop.app-folders folder-children | python3 -I -c '
import ast, sys
t = sys.stdin.read().strip().removeprefix("@as ")
l = ast.literal_eval(t) if t else []
if "us20x20" not in l: l.append("us20x20")
print(repr(l))')
  gsettings set org.gnome.desktop.app-folders folder-children "$NEU"
  echo "GNOME-App-Ordner \"$GRUPPE\" angelegt."
fi

update-desktop-database "$APPS" 2>/dev/null || true
gtk-update-icon-cache -f -t "$HOME/.local/share/icons/hicolor" 2>/dev/null || true
echo "Startmenü-Gruppe \"$GRUPPE\" mit: Treiber laden, Treiber entladen"
