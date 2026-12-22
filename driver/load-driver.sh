#!/bin/bash
# Loads the US-20x20 driver (snd-usb-audio with the US-20x20 patches) in place of the Ubuntu driver.
# If no build matches the running kernel (first start, kernel update), it is first built and signed
# automatically with build/build.sh (1-2 minutes, asks for sudo).
#
# Run as a normal user:
#   bash load-driver.sh       # load (build first if needed)
#   bash load-driver.sh -f    # reload, even if already loaded
#   bash load-driver.sh -b    # force rebuild, then load
# Back to the Ubuntu driver: unload-driver.sh (or reboot).
# Log (appended): logs/driver.log
#
# There is always only ONE snd-usb-audio. While this driver is loaded, the Eleven Rack is not recognized.

DIR="$(cd "$(dirname "$0")" && pwd)"
mkdir -p "$DIR/logs"
exec > >(tee -a "$DIR/logs/driver.log") 2>&1
echo; echo "######## $(date '+%F %T')  $(basename "$0") $*"
KV=$(uname -r | cut -d- -f1)
BUILD="${US20X20_BUILD:-$HOME/us20x20-build/linux-source-$KV}"
MOD="$BUILD/sound/usb"

ok()   { echo "  [ok]     $*"; }
fail() { echo "  [ERROR] $*"; systemctl --user start pipewire.socket pipewire-pulse.socket wireplumber 2>/dev/null; exit 1; }

echo "== Checks"
REBUILD=""
if [ "$1" = "-b" ]; then REBUILD="forced (-b)"
elif [ ! -f "$MOD/snd-usb-audio.ko" ] || [ ! -f "$MOD/snd-usbmidi-lib.ko" ]; then REBUILD="no build yet"
elif [ "$(modinfo -F vermagic "$MOD/snd-usb-audio.ko" | awk '{print $1}')" != "$(uname -r)" ]; then
  REBUILD="build is for kernel $(modinfo -F vermagic "$MOD/snd-usb-audio.ko" | awk '{print $1}')"
fi
if [ -n "$REBUILD" ]; then
  [ -n "$US20X20_BUILD" ] && fail "Build needed ($REBUILD), but US20X20_BUILD is set – please build there yourself"
  echo "== Build needed: $REBUILD"
  bash "$DIR/build/build.sh" || fail "Build failed, see $DIR/logs/build.log"
fi
ok "modules found: $MOD"

VM=$(modinfo -F vermagic "$MOD/snd-usb-audio.ko" | awk '{print $1}')
[ "$VM" = "$(uname -r)" ] \
  || fail "Modules were built for kernel $VM, but $(uname -r) is running. Rebuild: load-driver.sh -b"
ok "kernel matches: $VM"

if [ "$(mokutil --sb-state 2>/dev/null | grep -c enabled)" = 1 ]; then
  [ -n "$(modinfo -F signer "$MOD/snd-usb-audio.ko")" ] || fail "Secure Boot on, but module not signed (load-driver.sh -b; MOK: build/setup-mok.sh)"
  ok "Secure Boot on, module signed by: $(modinfo -F signer "$MOD/snd-usb-audio.ko")"
fi

# Which driver is running? srcversion instead of taint: another self-built driver (e.g. Eleven Rack) would also have taint=O.
EXPECTED=$(modinfo -F srcversion "$MOD/snd-usb-audio.ko")
if [ "$(cat /sys/module/snd_usb_audio/srcversion 2>/dev/null)" = "$EXPECTED" ] && [ "$1" != "-f" ] && [ "$1" != "-b" ]; then
  ok "US-20x20 driver is already loaded (to reload: -f)"
  exit 0
fi

echo "== Swap drivers"
sudo -v || fail "sudo not possible"
systemctl --user stop pipewire.socket pipewire-pulse.socket pipewire pipewire-pulse wireplumber
sleep 1
sudo modprobe -r snd_usb_audio 2>/dev/null || sudo rmmod snd_usb_audio snd_usbmidi_lib 2>/dev/null
lsmod | grep -q '^snd_usb_audio ' && fail "snd_usb_audio cannot be unloaded (a program keeps the card open? 'fuser -v /dev/snd/*')"
lsmod | grep -q '^snd_usbmidi_lib ' && sudo rmmod snd_usbmidi_lib
ok "old driver unloaded"

for m in $(modinfo -F depends "$MOD/snd-usb-audio.ko" "$MOD/snd-usbmidi-lib.ko" | tr ',' ' '); do
  case $m in snd-usbmidi-lib|snd_usbmidi_lib) ;; *) sudo modprobe "$m" ;; esac
done
sudo insmod "$MOD/snd-usbmidi-lib.ko" || fail "insmod snd-usbmidi-lib failed"
sudo insmod "$MOD/snd-usb-audio.ko"   || fail "insmod snd-usb-audio failed ('Key was rejected' = MOK not enrolled: build/setup-mok.sh)"
ok "patched driver loaded"

systemctl --user start pipewire.socket pipewire-pulse.socket wireplumber

echo "== Verification"
sleep 3
[ "$(cat /sys/module/snd_usb_audio/srcversion)" = "$EXPECTED" ] && ok "US-20x20 driver active" || echo "  [WARNING] loaded driver is not the expected one (srcversion $(cat /sys/module/snd_usb_audio/srcversion))"
CARD=$(grep -l US20x20 /proc/asound/card*/id 2>/dev/null | head -1 | xargs -r dirname)
if [ -n "$CARD" ]; then
  ok "US-20x20 is $(basename "$CARD")"
  R=$(grep -A8 "Altset 1" "$CARD/stream0" | grep Rates | head -1 | sed 's/^ *//')
  echo "$R" | grep -q 192000 && echo "  [WARNING] Altset 1 still offers 192 kHz: $R" || ok "quirk active: Altset 1 $R"
else
  echo "  [NOTE] US-20x20 not found (not plugged in or switched off?)"
fi
for i in $(seq 1 15); do
  pactl list short cards 2>/dev/null | grep -qi us-20x20 && break; sleep 1
done
pactl list short cards 2>/dev/null | grep -qi us-20x20 \
  && ok "PipeWire sees the US-20x20" \
  || echo "  [WARNING] PipeWire does not see the US-20x20 (inotify limit? 'journalctl --user -u wireplumber -b | tail')"
echo "Done."
