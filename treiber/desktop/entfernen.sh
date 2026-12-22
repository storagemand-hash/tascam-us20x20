#!/bin/bash
# Entfernt die mit einrichten.sh angelegten Startmenü-Einträge, die Gruppe "TASCAM US-20x20" und die Symbole.
rm -f "$HOME/.local/share/applications/us20x20-treiber-laden.desktop" \
      "$HOME/.local/share/applications/us20x20-treiber-entladen.desktop" \
      "$HOME/.local/share/desktop-directories/us20x20.directory" \
      "$HOME/.config/menus/applications-merged/us20x20.menu" \
      "$HOME"/.local/share/icons/hicolor/256x256/apps/us20x20*.png

if gsettings list-schemas 2>/dev/null | grep -qx org.gnome.desktop.app-folders; then
  NEU=$(gsettings get org.gnome.desktop.app-folders folder-children | python3 -I -c '
import ast, sys
t = sys.stdin.read().strip().removeprefix("@as ")
l = [x for x in (ast.literal_eval(t) if t else []) if x != "us20x20"]
print(repr(l))')
  gsettings set org.gnome.desktop.app-folders folder-children "$NEU"
  for k in name categories apps; do
    gsettings reset "org.gnome.desktop.app-folders.folder:/org/gnome/desktop/app-folders/folders/us20x20/" "$k"
  done
fi

update-desktop-database "$HOME/.local/share/applications" 2>/dev/null || true
echo "Startmenü-Einträge und Gruppe \"TASCAM US-20x20\" entfernt."
