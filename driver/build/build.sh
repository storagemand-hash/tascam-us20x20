#!/bin/bash
# Builds snd-usb-audio with the US-20x20 patches (patches/) for the running Ubuntu kernel and signs it
# with the MOK if Secure Boot is on. Loads nothing. Called automatically by ../load-driver.sh
# when no matching build exists (first start, kernel update). By hand: bash build.sh
#
# Build folder: ~/us20x20-build/linux-source-<KV> (unpacked fresh on every run)
# Log:          ../logs/build.log
# Environment:  IGNORE_SOURCE_VERSION=1  build even though the linux-source package does not exactly match the kernel

DIR="$(cd "$(dirname "$0")" && pwd)"
LOGDIR="$(cd "$DIR/.." && pwd)/logs"
LOG="$LOGDIR/build.log"
PATCHES="$DIR/patches"
KV=$(uname -r | cut -d- -f1)                 # e.g. 7.0.0
SRC_TAR="/usr/src/linux-source-$KV/linux-source-$KV.tar.bz2"
BUILD_ROOT="$HOME/us20x20-build"
BUILD="$BUILD_ROOT/linux-source-$KV"
KBUILD="/lib/modules/$(uname -r)/build"
MOK_DIR=/var/lib/shim-signed/mok

mkdir -p "$LOGDIR"
exec > >(tee "$LOG") 2>&1

ok()   { echo "  [ok]     $*"; }
warn() { echo "  [WARNING] $*"; }
fail() { echo "  [ERROR] $*"; exit 1; }

echo "== $(date '+%F %T')  build US-20x20 driver, kernel $(uname -r)"

echo "== Prerequisites"
ls "$PATCHES"/*.diff >/dev/null 2>&1 || fail "No .diff files in $PATCHES"
ok "patches: $(ls "$PATCHES"/*.diff | wc -l)"
[ -f "$SRC_TAR" ] || fail "Kernel source missing: $SRC_TAR  (sudo apt install linux-source-$KV, or ../setup.sh)"
ok "source: $SRC_TAR"
[ -d "$KBUILD" ] || fail "Kernel headers missing: $KBUILD  (sudo apt install linux-headers-$(uname -r))"
ok "headers: $KBUILD"
# Does the Ubuntu source match the running kernel? Package version e.g. 7.0.0-48.48, kernel 7.0.0-48-generic.
QV=$(dpkg-query -W -f='${Version}' "linux-source-$KV" 2>/dev/null)
ABI=$(uname -r | cut -d- -f2)
if [ "$(echo "$QV" | cut -d- -f2 | cut -d. -f1)" = "$ABI" ]; then
  ok "source package linux-source-$KV $QV matches $(uname -r)"
elif [ -n "$IGNORE_SOURCE_VERSION" ]; then
  warn "source package $QV does not match $(uname -r), continuing anyway (IGNORE_SOURCE_VERSION set)"
elif [ "$(echo "$QV" | cut -d- -f2 | cut -d. -f1)" -gt "$ABI" ] 2>/dev/null; then
  fail "Source package linux-source-$KV is $QV, newer than the running kernel $(uname -r). Either
           install the source matching the running kernel:
             sudo apt install --allow-downgrades linux-source-$KV=$KV-$ABI.$ABI
           or update the kernel, reboot and run again:
             sudo apt update && sudo apt full-upgrade && sudo reboot
           (If no matching package is available: build anyway with IGNORE_SOURCE_VERSION=1.)"
else
  fail "Source package linux-source-$KV is $QV, older than the running kernel $(uname -r). Update first:
           sudo apt update && sudo apt install --only-upgrade linux-source-$KV
           (If no matching package is available: build anyway with IGNORE_SOURCE_VERSION=1.)"
fi
command -v patch >/dev/null || fail "'patch' missing (sudo apt install patch)"
command -v make  >/dev/null || fail "'make' missing (sudo apt install build-essential)"

# The module must be built with the same gcc major version as the kernel.
KGCC=$(sed -n 's/.*gcc[^)]*) \([0-9]*\)\..*/\1/p' /proc/version | head -1)
SGCC=$(gcc -dumpversion 2>/dev/null | cut -d. -f1)
CCARG=()
if [ -z "$KGCC" ]; then
  warn "gcc version of the kernel not recognized ($(cat /proc/version)), using gcc $SGCC"
elif [ "$KGCC" = "$SGCC" ]; then
  ok "gcc $SGCC, same as the kernel"
elif command -v "gcc-$KGCC" >/dev/null; then
  CCARG=(CC="gcc-$KGCC"); ok "kernel is built with gcc $KGCC, using gcc-$KGCC"
else
  fail "Kernel is built with gcc $KGCC, installed is gcc ${SGCC:-none}:  sudo apt install gcc-$KGCC"
fi

SB=""
if mokutil --sb-state 2>/dev/null | grep -q enabled; then
  SB=1
  sudo -v || fail "sudo not possible (needed for signing)"
  sudo test -f "$MOK_DIR/MOK.priv" && sudo test -f "$MOK_DIR/MOK.der" \
    || fail "Secure Boot is on, but there is no MOK in $MOK_DIR. First: bash $DIR/setup-mok.sh"
  sudo mokutil --test-key "$MOK_DIR/MOK.der" 2>&1 | grep -q "already enrolled" \
    || fail "MOK exists but is not enrolled. First: bash $DIR/setup-mok.sh"
  ok "Secure Boot on, MOK enrolled"
else
  ok "Secure Boot off, no signing"
fi

echo; echo "== Unpack source fresh to $BUILD"
rm -rf "$BUILD"
mkdir -p "$BUILD_ROOT"
tar xjf "$SRC_TAR" -C "$BUILD_ROOT" --wildcards '*/sound/usb/*' || fail "Unpacking failed"
[ -d "$BUILD/sound/usb" ] || fail "After unpacking, $BUILD/sound/usb is missing"
ok "unpacked"
cd "$BUILD" || exit 1

echo; echo "== Apply patches"
TMP=$(mktemp)
for p in "$PATCHES"/*.diff; do
  name=$(basename "$p")
  echo "-- $name"
  if ! patch -p1 -N --dry-run --no-backup-if-mismatch < "$p" > "$TMP" 2>&1; then
    cat "$TMP"; rm -f "$TMP"
    fail "$name cannot be applied. The kernel has changed, the patches need to be adapted."
  fi
  patch -p1 -N --no-backup-if-mismatch < "$p" | sed 's/^/     /'
done
rm -f "$TMP"
ok "all patches applied"

echo; echo "== Build"
START=$(date +%s)
make -C "$KBUILD" M="$BUILD/sound/usb" "${CCARG[@]}" modules -j"$(nproc)" > "$BUILD/make.log" 2>&1
RC=$?
echo "make exit=$RC, duration $(( $(date +%s) - START )) s, log: $BUILD/make.log"
grep -E ': (warning|error):' "$BUILD/make.log" | head -20
[ "$RC" -eq 0 ] && [ -f sound/usb/snd-usb-audio.ko ] || { tail -30 "$BUILD/make.log"; fail "Build failed"; }
ok "built: vermagic $(modinfo -F vermagic sound/usb/snd-usb-audio.ko | awk '{print $1}')"

if [ -n "$SB" ]; then
  echo; echo "== Sign"
  SIGN="/usr/src/linux-headers-$(uname -r)/scripts/sign-file"
  for k in sound/usb/snd-usb-audio.ko sound/usb/snd-usbmidi-lib.ko; do
    if [ -x "$SIGN" ]; then
      sudo "$SIGN" sha512 "$MOK_DIR/MOK.priv" "$MOK_DIR/MOK.der" "$k" || fail "Signing $k failed"
    else
      sudo kmodsign sha512 "$MOK_DIR/MOK.priv" "$MOK_DIR/MOK.der" "$k" || fail "Signing $k failed"
    fi
    sudo chown "$USER" "$k"
    ok "$(basename "$k") signed by: $(modinfo -F signer "$k")"
  done
fi
echo; ok "Done. Load: bash $(cd "$DIR/.." && pwd)/load-driver.sh"
