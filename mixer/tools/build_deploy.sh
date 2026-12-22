#!/bin/sh
# Builds the folder deploy/ with everything needed to run (without tests, design, docs, measurement tools).
# Then:  cd deploy && ./install.sh
set -eu
REPO=$(cd "$(dirname "$0")/.." && pwd)
TARGET="$REPO/deploy"
rm -rf "$TARGET"
mkdir -p "$TARGET/us20x20" "$TARGET/web/js" "$TARGET/web/css" "$TARGET/bin" "$TARGET/contrib"

cp "$REPO"/us20x20/*.py "$TARGET/us20x20/"
cp "$REPO/web/index.html" "$TARGET/web/"
cp "$REPO/web/css/mixer.css" "$TARGET/web/css/"
for f in "$REPO"/web/js/*.js; do
    case "$(basename "$f")" in probe.js) ;; *) cp "$f" "$TARGET/web/js/" ;; esac
done
cp "$REPO/bin/us20x20d" "$TARGET/bin/"
cp "$REPO/contrib/us20x20d.service" "$REPO/contrib/us20x20-mixer.desktop" "$REPO/contrib/us20x20-mixer.png" \
   "$REPO/contrib/70-us20x20.rules" "$TARGET/contrib/"
cp "$REPO/web/icon.png" "$TARGET/web/"
cp "$REPO/contrib/install.sh" "$TARGET/install.sh"
cp "$REPO/contrib/README-deploy.md" "$TARGET/README.md"
chmod +x "$TARGET/install.sh" "$TARGET/bin/us20x20d"

VER=$(git -C "$REPO" describe --always --dirty 2>/dev/null || echo unknown)
echo "$VER $(date +%Y-%m-%d)" > "$TARGET/VERSION"
echo "deploy/ built: $(cat "$TARGET/VERSION"), $(find "$TARGET" -type f | wc -l) files, $(du -sh "$TARGET" | cut -f1)"
