#!/bin/sh
# Baut den Ordner deploy/ mit allem, was zum Betrieb nötig ist (ohne Tests, Entwurf, Doku, Messwerkzeuge).
# Danach:  cd deploy && ./install.sh
set -eu
REPO=$(cd "$(dirname "$0")/.." && pwd)
ZIEL="$REPO/deploy"
rm -rf "$ZIEL"
mkdir -p "$ZIEL/us20x20" "$ZIEL/web/js" "$ZIEL/web/css" "$ZIEL/bin" "$ZIEL/contrib"

cp "$REPO"/us20x20/*.py "$ZIEL/us20x20/"
cp "$REPO/web/index.html" "$ZIEL/web/"
cp "$REPO/web/css/mixer.css" "$ZIEL/web/css/"
for f in "$REPO"/web/js/*.js; do
    case "$(basename "$f")" in probe.js) ;; *) cp "$f" "$ZIEL/web/js/" ;; esac
done
cp "$REPO/bin/us20x20d" "$ZIEL/bin/"
cp "$REPO/contrib/us20x20d.service" "$REPO/contrib/us20x20-mixer.desktop" "$REPO/contrib/us20x20-mixer.png" \
   "$REPO/contrib/70-us20x20.rules" "$ZIEL/contrib/"
cp "$REPO/web/icon.png" "$ZIEL/web/"
cp "$REPO/contrib/install.sh" "$ZIEL/install.sh"
cp "$REPO/contrib/LIESMICH-deploy.md" "$ZIEL/README.md"
chmod +x "$ZIEL/install.sh" "$ZIEL/bin/us20x20d"

VER=$(git -C "$REPO" describe --always --dirty 2>/dev/null || echo unbekannt)
echo "$VER $(date +%Y-%m-%d)" > "$ZIEL/VERSION"
echo "deploy/ gebaut: $(cat "$ZIEL/VERSION"), $(find "$ZIEL" -type f | wc -l) Dateien, $(du -sh "$ZIEL" | cut -f1)"
