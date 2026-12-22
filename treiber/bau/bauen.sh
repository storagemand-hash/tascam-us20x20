#!/bin/bash
# Baut snd-usb-audio mit den US-20x20-Patches (patches/) für den laufenden Ubuntu-Kernel und signiert ihn
# mit dem MOK, falls Secure Boot an ist. Lädt nichts. Wird von ../treiber-laden.sh automatisch aufgerufen,
# wenn kein passender Build existiert (erster Start, Kernel-Update). Von Hand: bash bauen.sh
#
# Bau-Ordner: ~/us20x20-build/linux-source-<KV> (wird bei jedem Lauf frisch ausgepackt)
# Log:        ../logs/bauen.log
# Umgebung:   QUELLE_EGAL=1  bauen, obwohl das linux-source-Paket nicht genau zum Kernel passt

DIR="$(cd "$(dirname "$0")" && pwd)"
LOGDIR="$(cd "$DIR/.." && pwd)/logs"
LOG="$LOGDIR/bauen.log"
PATCHES="$DIR/patches"
KV=$(uname -r | cut -d- -f1)                 # z. B. 7.0.0
SRC_TAR="/usr/src/linux-source-$KV/linux-source-$KV.tar.bz2"
BUILD_ROOT="$HOME/us20x20-build"
BUILD="$BUILD_ROOT/linux-source-$KV"
KBUILD="/lib/modules/$(uname -r)/build"
MOK_DIR=/var/lib/shim-signed/mok

mkdir -p "$LOGDIR"
exec > >(tee "$LOG") 2>&1

ok()   { echo "  [ok]     $*"; }
warn() { echo "  [WARNUNG] $*"; }
fail() { echo "  [FEHLER] $*"; exit 1; }

echo "== $(date '+%F %T')  US-20x20-Treiber bauen, Kernel $(uname -r)"

echo "== Voraussetzungen"
ls "$PATCHES"/*.diff >/dev/null 2>&1 || fail "Keine .diff-Dateien in $PATCHES"
ok "Patches: $(ls "$PATCHES"/*.diff | wc -l) Stück"
[ -f "$SRC_TAR" ] || fail "Kernel-Quelle fehlt: $SRC_TAR  (sudo apt install linux-source-$KV, oder ../einrichten.sh)"
ok "Quelle: $SRC_TAR"
[ -d "$KBUILD" ] || fail "Kernel-Header fehlen: $KBUILD  (sudo apt install linux-headers-$(uname -r))"
ok "Header: $KBUILD"
# Passt der Ubuntu-Quellcode zum laufenden Kernel? Paketversion z. B. 7.0.0-48.48, Kernel 7.0.0-48-generic.
QV=$(dpkg-query -W -f='${Version}' "linux-source-$KV" 2>/dev/null)
ABI=$(uname -r | cut -d- -f2)
if [ "$(echo "$QV" | cut -d- -f2 | cut -d. -f1)" = "$ABI" ]; then
  ok "Quellpaket linux-source-$KV $QV passt zu $(uname -r)"
elif [ -n "$QUELLE_EGAL" ]; then
  warn "Quellpaket $QV passt nicht zu $(uname -r), trotzdem weiter (QUELLE_EGAL gesetzt)"
else
  fail "Quellpaket linux-source-$KV ist $QV, Kernel ist $(uname -r). Erst aktualisieren:
           sudo apt update && sudo apt install --only-upgrade linux-source-$KV
           (Ist kein passendes Paket verfügbar: mit QUELLE_EGAL=1 trotzdem bauen.)"
fi
command -v patch >/dev/null || fail "'patch' fehlt (sudo apt install patch)"
command -v make  >/dev/null || fail "'make' fehlt (sudo apt install build-essential)"

# Das Modul muss mit derselben gcc-Hauptversion gebaut werden wie der Kernel.
KGCC=$(sed -n 's/.*gcc[^)]*) \([0-9]*\)\..*/\1/p' /proc/version | head -1)
SGCC=$(gcc -dumpversion 2>/dev/null | cut -d. -f1)
CCARG=()
if [ -z "$KGCC" ]; then
  warn "gcc-Version des Kernels nicht erkannt ($(cat /proc/version)), nehme gcc $SGCC"
elif [ "$KGCC" = "$SGCC" ]; then
  ok "gcc $SGCC wie der Kernel"
elif command -v "gcc-$KGCC" >/dev/null; then
  CCARG=(CC="gcc-$KGCC"); ok "Kernel ist mit gcc $KGCC gebaut, nehme gcc-$KGCC"
else
  fail "Kernel ist mit gcc $KGCC gebaut, installiert ist gcc ${SGCC:-keins}:  sudo apt install gcc-$KGCC"
fi

SB=""
if mokutil --sb-state 2>/dev/null | grep -q enabled; then
  SB=1
  sudo -v || fail "sudo nicht möglich (zum Signieren nötig)"
  sudo test -f "$MOK_DIR/MOK.priv" && sudo test -f "$MOK_DIR/MOK.der" \
    || fail "Secure Boot ist an, aber es gibt keinen MOK in $MOK_DIR. Zuerst: bash $DIR/mok-einrichten.sh"
  sudo mokutil --test-key "$MOK_DIR/MOK.der" 2>&1 | grep -q "already enrolled" \
    || fail "MOK existiert, ist aber nicht eingetragen. Zuerst: bash $DIR/mok-einrichten.sh"
  ok "Secure Boot an, MOK eingetragen"
else
  ok "Secure Boot aus, Signieren entfällt"
fi

echo; echo "== Quelle frisch auspacken nach $BUILD"
rm -rf "$BUILD"
mkdir -p "$BUILD_ROOT"
tar xjf "$SRC_TAR" -C "$BUILD_ROOT" --wildcards '*/sound/usb/*' || fail "Auspacken fehlgeschlagen"
[ -d "$BUILD/sound/usb" ] || fail "Nach dem Auspacken fehlt $BUILD/sound/usb"
ok "ausgepackt"
cd "$BUILD" || exit 1

echo; echo "== Patches anwenden"
TMP=$(mktemp)
for p in "$PATCHES"/*.diff; do
  name=$(basename "$p")
  echo "-- $name"
  if ! patch -p1 -N --dry-run --no-backup-if-mismatch < "$p" > "$TMP" 2>&1; then
    cat "$TMP"; rm -f "$TMP"
    fail "$name lässt sich nicht anwenden. Der Kernel hat sich geändert, die Patches müssen angepasst werden."
  fi
  patch -p1 -N --no-backup-if-mismatch < "$p" | sed 's/^/     /'
done
rm -f "$TMP"
ok "alle Patches angewendet"

echo; echo "== Bauen"
START=$(date +%s)
make -C "$KBUILD" M="$BUILD/sound/usb" "${CCARG[@]}" modules -j"$(nproc)" > "$BUILD/make.log" 2>&1
RC=$?
echo "make exit=$RC, Dauer $(( $(date +%s) - START )) s, Log: $BUILD/make.log"
grep -E ': (warning|error):' "$BUILD/make.log" | head -20
[ "$RC" -eq 0 ] && [ -f sound/usb/snd-usb-audio.ko ] || { tail -30 "$BUILD/make.log"; fail "Bau fehlgeschlagen"; }
ok "gebaut: vermagic $(modinfo -F vermagic sound/usb/snd-usb-audio.ko | awk '{print $1}')"

if [ -n "$SB" ]; then
  echo; echo "== Signieren"
  SIGN="/usr/src/linux-headers-$(uname -r)/scripts/sign-file"
  for k in sound/usb/snd-usb-audio.ko sound/usb/snd-usbmidi-lib.ko; do
    if [ -x "$SIGN" ]; then
      sudo "$SIGN" sha512 "$MOK_DIR/MOK.priv" "$MOK_DIR/MOK.der" "$k" || fail "Signieren von $k fehlgeschlagen"
    else
      sudo kmodsign sha512 "$MOK_DIR/MOK.priv" "$MOK_DIR/MOK.der" "$k" || fail "Signieren von $k fehlgeschlagen"
    fi
    sudo chown "$USER" "$k"
    ok "$(basename "$k") signiert von: $(modinfo -F signer "$k")"
  done
fi
echo; ok "Fertig. Laden: bash $(cd "$DIR/.." && pwd)/treiber-laden.sh"
