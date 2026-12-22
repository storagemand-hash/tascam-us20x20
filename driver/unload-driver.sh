#!/bin/bash
# Back to the normal Ubuntu driver snd-usb-audio (unloads a self-built one, whichever it is).
# The US-20x20 then runs without its fixes (see README.md).
#   bash unload-driver.sh
# A reboot has the same effect.
# Log (appended): logs/driver.log

DIR="$(cd "$(dirname "$0")" && pwd)"
mkdir -p "$DIR/logs"
exec > >(tee -a "$DIR/logs/driver.log") 2>&1
echo; echo "######## $(date '+%F %T')  $(basename "$0") $*"

ok()   { echo "  [ok]     $*"; }
fail() { echo "  [ERROR] $*"; systemctl --user start pipewire.socket pipewire-pulse.socket wireplumber 2>/dev/null; exit 1; }

if [ "$(cat /sys/module/snd_usb_audio/taint 2>/dev/null)" != "O" ]; then
  ok "The Ubuntu driver is already running (or none)."
  exit 0
fi
sudo -v || fail "sudo not possible"
systemctl --user stop pipewire.socket pipewire-pulse.socket pipewire pipewire-pulse wireplumber
sleep 1
sudo rmmod snd_usb_audio 2>/dev/null; sudo rmmod snd_usbmidi_lib 2>/dev/null
lsmod | grep -q '^snd_usb_audio ' && fail "snd_usb_audio cannot be unloaded ('fuser -v /dev/snd/*')"
sudo modprobe snd_usb_audio || fail "Ubuntu driver cannot be loaded"
systemctl --user start pipewire.socket pipewire-pulse.socket wireplumber
[ -z "$(cat /sys/module/snd_usb_audio/taint)" ] && ok "Ubuntu driver active" || echo "  [WARNING] taint = $(cat /sys/module/snd_usb_audio/taint)"
