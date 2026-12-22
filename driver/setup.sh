#!/bin/bash
# Sets up everything for the TASCAM US-20x20 on a (new) Ubuntu machine. Run as a normal user:
#   bash setup.sh
# Steps (each is skipped if already done; the script can be run as often as you like):
#   1. install missing packages (asks first)
#   2. check the Secure Boot key (MOK); if missing: build/setup-mok.sh, reboot, then run setup.sh again
#   3. application menu group "TASCAM US-20x20": "US-20x20: Load driver" and "US-20x20: Unload driver"
#   4. build and load the driver
# Log: logs/setup.log

DIR="$(cd "$(dirname "$0")" && pwd)"
mkdir -p "$DIR/logs"
exec > >(tee -a "$DIR/logs/setup.log") 2>&1
echo; echo "######## $(date '+%F %T')  setup.sh"

ok()   { echo "  [ok]     $*"; }
fail() { echo "  [ERROR] $*"; exit 1; }

[ "$(id -u)" -ne 0 ] || fail "Please run as a normal user, not with sudo."
command -v apt-get >/dev/null || fail "No apt: this is meant for Ubuntu."
KV=$(uname -r | cut -d- -f1)

echo "== 1. Packages"
PACKAGES=(build-essential patch "linux-headers-$(uname -r)" "linux-source-$KV" mokutil shim-signed
        alsa-utils pulseaudio-utils)
KGCC=$(sed -n 's/.*gcc[^)]*) \([0-9]*\)\..*/\1/p' /proc/version | head -1)
[ -n "$KGCC" ] && PACKAGES+=("gcc-$KGCC")
MISSING=()
for p in "${PACKAGES[@]}"; do
  dpkg-query -W -f='${Status}' "$p" 2>/dev/null | grep -q "ok installed" || MISSING+=("$p")
done
# linux-source-$KV is one package name for every build of $KV: without a version apt takes the newest,
# which may be newer than the running kernel. Pin it to the version of the running kernel's image.
SRC_PKG="linux-source-$KV"
SRC_WANT=$(dpkg-query -W -f='${Version}' "linux-image-$(uname -r)" 2>/dev/null)
SRC_HAVE=$(dpkg-query -W -f='${Version}' "$SRC_PKG" 2>/dev/null)
for i in "${!MISSING[@]}"; do [ "${MISSING[$i]}" = "$SRC_PKG" ] && unset 'MISSING[i]'; done
MISSING=("${MISSING[@]}")
if [ -n "$SRC_WANT" ] && [ "$SRC_HAVE" != "$SRC_WANT" ]; then
  [ -n "$SRC_HAVE" ] && echo "  $SRC_PKG is $SRC_HAVE, the running kernel needs $SRC_WANT"
  MISSING+=("$SRC_PKG=$SRC_WANT")
elif [ -z "$SRC_WANT" ] && [ -z "$SRC_HAVE" ]; then
  MISSING+=("$SRC_PKG")
fi
if [ ${#MISSING[@]} -eq 0 ]; then
  ok "all packages present"
else
  echo "  Missing: ${MISSING[*]}"
  read -r -p "  Install them now with apt? [y/N] " A
  [ "$A" = "y" ] || [ "$A" = "Y" ] || fail "Aborted. By hand: sudo apt install --allow-downgrades ${MISSING[*]}"
  sudo apt-get update || fail "apt update failed"
  if [ -n "$SRC_WANT" ] && ! apt-cache madison "$SRC_PKG" | grep -q " $SRC_WANT "; then
    fail "$SRC_PKG $SRC_WANT (matching the running kernel) is no longer offered by apt.
           Update the kernel and reboot, then run setup.sh again:
             sudo apt full-upgrade && sudo reboot"
  fi
  sudo apt-get install -y --allow-downgrades "${MISSING[@]}" || fail "apt failed"
  ok "installed"
fi

echo "== 2. Secure Boot"
if mokutil --sb-state 2>/dev/null | grep -q enabled; then
  if sudo test -f /var/lib/shim-signed/mok/MOK.der \
     && sudo mokutil --test-key /var/lib/shim-signed/mok/MOK.der 2>&1 | grep -q "already enrolled"; then
    ok "Secure Boot on, MOK enrolled"
  else
    echo "  Secure Boot is on, the signing key is missing or not enrolled yet."
    bash "$DIR/build/setup-mok.sh"
    echo
    echo "  After the reboot and 'Enroll MOK', please run setup.sh once more."
    exit 0
  fi
else
  ok "Secure Boot off"
fi

echo "== 3. Application menu"
bash "$DIR/desktop/install.sh" | sed 's/^/  /'

echo "== 4. Build and load the driver"
bash "$DIR/load-driver.sh" || fail "Loading the driver failed, see logs/driver.log and logs/build.log"
echo
ok "Done. Later, before each use: application menu \"US-20x20: Load driver\" or bash $DIR/load-driver.sh"
