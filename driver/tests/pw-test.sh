#!/bin/bash
# PipeWire test for the TASCAM US-20x20 with the patched snd-usb-audio.
# Run on the HOST as a normal user (not with sudo):
#   bash driver/tests/pw-test.sh [profile]
# Optional profile, e.g. pro-audio. Without it, the active profile stays.
# The log goes to driver/logs/pw-test.log. Turn the volume down first: tests 1 and 3 play a tone.

DIR="$(cd "$(dirname "$0")" && pwd)"
LOG="$DIR/../logs/pw-test.log"
T=$(mktemp -d)
mkdir -p "$DIR/../logs"
exec > >(tee "$LOG") 2>&1

h() { echo; echo "===== $* ====="; }

# Print level and length of a raw capture file (Python standard library only)
cat > "$T/lv.py" <<'EOF'
# Usage: lv.py <file.raw> <channels>   (raw data, s32le, 48 kHz)
import sys, math
d = open(sys.argv[1], 'rb').read(); n = int(sys.argv[2]); r = 48000; sw = 4
fr = len(d) // (sw * n)
print(f"  File: {fr / r:.2f} s, {n} channels, {r} Hz, 32 bit raw")
if not fr: sys.exit()
full = float(1 << 31); out = []
for c in range(n):
    s = 0; k = 0
    for i in range(0, fr, 11):
        o = (i * n + c) * sw
        v = int.from_bytes(d[o:o + sw], 'little', signed=True); s += v * v; k += 1
    out.append(f"{c + 1}:{(20 * math.log10(math.sqrt(s / k) / full)) if s else -999:.0f}")
print("  RMS dBFS per channel:", " ".join(out))
EOF

# 3 s sine tone 440 Hz, stereo, 48 kHz
python3 - "$T/tone.wav" <<'EOF'
import sys, wave, math, struct
w = wave.open(sys.argv[1], 'wb'); w.setnchannels(2); w.setsampwidth(2); w.setframerate(48000)
w.writeframes(b''.join(struct.pack('<hh', v, v) for v in
    (int(6000 * math.sin(2 * math.pi * 440 * i / 48000)) for i in range(48000 * 3))))
EOF

h "Environment"
date
uname -r
echo "snd_usb_audio taint: $(cat /sys/module/snd_usb_audio/taint 2>&1)   (O = patched driver)"
grep -A8 "Altset 1" /proc/asound/card*/stream0 2>/dev/null | grep Rates
systemctl --user start pipewire.socket pipewire-pulse.socket wireplumber
sleep 3
pipewire --version | tail -1
wpctl --version 2>/dev/null | head -1

h "Card and profile"
CARD=$(pactl list short cards | awk '/US-20x20|US20x20/ {print $2; exit}')
echo "Card: ${CARD:-NOT FOUND}"
if [ -n "$1" ] && [ -n "$CARD" ]; then
  echo "Setting profile: $1"; pactl set-card-profile "$CARD" "$1"; sleep 2
fi
# The German alternatives in the patterns below match pactl output under a German locale.
pactl list cards | awk -v c="$CARD" '$0 ~ "Name: "c {p=1} p && /^Card #/ && seen {exit} p {print; seen=1}' \
  | grep -E "Name:|Active Profile|Aktives Profil|^\s+(output|input|pro-audio|off)[^ ]*:" | head -30

SINK=$(pactl list short sinks   | awk '/US-20x20|US20x20/ {print $2; exit}')
SRC=$(pactl list short sources  | awk '/US-20x20|US20x20/ && !/monitor/ {print $2; exit}')
echo "Sink:   ${SINK:-NONE}"
echo "Source: ${SRC:-NONE}"
pactl list sinks   | awk -v s="$SINK" '$0 ~ "Name: "s {p=1} p && /Sample Specification|Abtastwert|Channel Map|Kanalzuordnung/ {print} p && /^$/ {exit}'
pactl list sources | awk -v s="$SRC"  '$0 ~ "Name: "s {p=1} p && /Sample Specification|Abtastwert|Channel Map|Kanalzuordnung/ {print} p && /^$/ {exit}'

CH=$(pactl list sources | awk -v s="$SRC" '$0 ~ "Name: "s {p=1} p && /(Sample Specification|Abtastwert-Angabe):/ {for(i=1;i<=NF;i++) if ($i ~ /ch$/) {sub("ch","",$i); print $i; exit}}')
echo "Capture with ${CH:-?} channels"
if [ -z "$SINK" ] || [ -z "$SRC" ]; then
  echo "Sink or source missing, aborting."
  pactl list short sinks; pactl list short sources; exit 1
fi

xruns() { pw-top -b -n 3 2>/dev/null | grep -iE "US-20x20|US20x20|ERR" | tail -4; }

h "Test 1: playback only (tone 3 s)"
pw-play --target "$SINK" "$T/tone.wav"; echo "  rc=$?"

h "Test 2: capture only (5 s)"
timeout 5 pw-record --raw --format s32 --rate 48000 --channels "${CH:-2}" --target "$SRC" "$T/rec2.raw"
python3 -I "$T/lv.py" "$T/rec2.raw" "${CH:-2}"

h "Test 3: capture running, playback joins after 1.5 s"
timeout 6 pw-record --raw --format s32 --rate 48000 --channels "${CH:-2}" --target "$SRC" "$T/rec3.raw" &
sleep 1.5
pw-play --target "$SINK" "$T/tone.wav"; echo "  playback rc=$?"
wait
python3 -I "$T/lv.py" "$T/rec3.raw" "${CH:-2}"

h "Test 4: playback running, capture joins after 1 s"
pw-play --target "$SINK" "$T/tone.wav" &
sleep 1
timeout 3 pw-record --raw --format s32 --rate 48000 --channels "${CH:-2}" --target "$SRC" "$T/rec4.raw"
wait
python3 -I "$T/lv.py" "$T/rec4.raw" "${CH:-2}"

h "Test 5: capture 10 s, with error counters (pw-top)"
timeout 10 pw-record --raw --format s32 --rate 48000 --channels "${CH:-2}" --target "$SRC" "$T/rec5.raw" &
sleep 5
xruns
wait
python3 -I "$T/lv.py" "$T/rec5.raw" "${CH:-2}"

h "PipeWire/WirePlumber messages since test start"
journalctl --user -u pipewire -u wireplumber --since "-2 min" --no-pager 2>/dev/null | grep -viE "^-- " | tail -20

h "Kernel messages"
if sudo -n true 2>/dev/null; then sudo dmesg | tail -10; else echo "(dmesg needs the sudo password; skipped)"; fi

rm -rf "$T"
echo; echo "Done. Log: $LOG"
