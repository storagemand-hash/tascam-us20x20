#!/bin/bash
# JACK test for the TASCAM US-20x20 with the patched snd-usb-audio.
# Run on the HOST as a normal user (not with sudo):
#   bash driver/tests/jack-test.sh        (part A and B)
#   bash driver/tests/jack-test.sh B      (part B only)
# Prerequisite (once): sudo apt install jackd2 jack-example-tools pipewire-jack
# The log goes to driver/logs/jack-test.log.
# Turn the volume down first: jack_simple_client plays a sine tone on output 1/2.
#
# Part A: real jackd directly on hw:US20x20 (PipeWire is stopped for this)
#         buffer 256, 128 and 64 samples x 2 periods, 48 kHz, 20 inputs/20 outputs,
#         each 10 s idle + 20 s load (sine playback + capture).
# Part B: JACK via PipeWire (pw-jack) with quantum 128.

DIR="$(cd "$(dirname "$0")" && pwd)"
LOG="$DIR/../logs/jack-test.log"
T=$(mktemp -d)
mkdir -p "$DIR/../logs"
exec > >(tee "$LOG") 2>&1
h() { echo; echo "===== $* ====="; }

restore() {
  pkill -x jackd 2>/dev/null; pkill -x jack_simple_client 2>/dev/null; pkill -x jack_rec 2>/dev/null
  pw-metadata -n settings 0 clock.force-quantum 0 >/dev/null 2>&1
  systemctl --user start pipewire.socket pipewire-pulse.socket wireplumber 2>/dev/null
  rm -rf "$T"
}
trap restore EXIT

h "Environment"
date; uname -r
echo "snd_usb_audio taint: $(cat /sys/module/snd_usb_audio/taint 2>&1)   (O = patched driver)"
echo "Groups: $(id -nG)"
echo "Real-time limit (ulimit -r): $(ulimit -r)   Memlock (ulimit -l): $(ulimit -l)"
for b in jackd jack_lsp jack_bufsize jack_simple_client jack_rec pw-jack; do
  printf "  %-20s %s\n" "$b" "$(command -v $b || echo MISSING)"
done
jackd --version 2>/dev/null | head -1

# Helper: counts problems in the jackd log
problems() { grep -ciE "xrun|time ?out|error|failed|cannot" "$1"; }

run_jackd() {   # $1 = period size
  local P=$1 L="$T/jackd-$1.log"
  h "Part A: jackd, 48 kHz, $P samples x 2 periods ($(awk "BEGIN{printf \"%.1f\", 2*$P/48}") ms)"
  jackd -R -d alsa -d hw:US20x20 -r 48000 -p "$P" -n 2 -i 20 -o 20 > "$L" 2>&1 &
  local J=$!
  sleep 3
  if ! kill -0 $J 2>/dev/null; then
    echo "  jackd did not start. Log:"; sed 's/^/    /' "$L" | tail -20; return
  fi
  echo "  Sample rate: $(jack_samplerate 2>/dev/null)  Buffer: $(jack_bufsize 2>/dev/null | head -1)"
  echo "  Ports: $(jack_lsp 2>/dev/null | grep -c '^system:capture') inputs, $(jack_lsp 2>/dev/null | grep -c '^system:playback') outputs"
  local n0; n0=$(problems "$L")
  sleep 10
  local n1; n1=$(problems "$L")
  echo "  Idle 10 s: $((n1 - n0)) problem messages"
  timeout 20 jack_simple_client >/dev/null 2>&1 &
  sleep 0.5
  timeout 19 jack_rec -f "$T/rec-$P.wav" -d 18 -b 24 system:capture_1 system:capture_2 > "$T/rec-$P.log" 2>&1
  pkill -x jack_simple_client 2>/dev/null
  sleep 1
  local n2; n2=$(problems "$L")
  echo "  Load 20 s (sine out, capture channel 1+2 in): $((n2 - n1)) problem messages"
  python3 -I - "$T/rec-$P.wav" <<'EOF'
import sys, wave, math
try:
    w = wave.open(sys.argv[1])
except Exception as e:
    print("  Capture not readable:", e); sys.exit()
n = w.getnchannels(); r = w.getframerate(); sw = w.getsampwidth(); d = w.readframes(w.getnframes()); fr = len(d) // (sw * n)
out = []
for c in range(n):
    s = sum(int.from_bytes(d[(i*n+c)*sw:(i*n+c)*sw+sw], 'little', signed=True) ** 2 for i in range(0, fr, 11))
    k = len(range(0, fr, 11)); full = float(1 << (8*sw-1))
    out.append(f"{c+1}:{20*math.log10(math.sqrt(s/k)/full) if s else -999:.0f}")
print(f"  Capture: {fr/r:.2f} s, {n} channels, {r} Hz; RMS dBFS: {' '.join(out)}")
EOF
  kill $J 2>/dev/null; wait $J 2>/dev/null
  echo "  Problem messages from jackd (max. 10):"
  grep -iE "xrun|time ?out|error|failed|cannot" "$L" | sort | uniq -c | sort -rn | head -10 | sed 's/^/    /'
  sleep 2
}

if [ "$1" != "B" ] && command -v jackd >/dev/null; then
  systemctl --user stop pipewire.socket pipewire-pulse.socket pipewire pipewire-pulse wireplumber
  sleep 2
  for P in 256 128 64; do run_jackd $P; done
  systemctl --user start pipewire.socket pipewire-pulse.socket wireplumber
else
  h "Part A skipped"
fi

h "Part B: JACK via PipeWire (pw-jack), quantum 128"
if command -v pw-jack >/dev/null && command -v jack_simple_client >/dev/null; then
  systemctl --user start pipewire.socket pipewire-pulse.socket wireplumber
  # Wait until WirePlumber has set up the card again (after part A up to 30 s)
  for i in $(seq 1 30); do
    CARD=$(pactl list short cards 2>/dev/null | awk '/US-20x20|US20x20/ {print $2; exit}')
    [ -n "$CARD" ] && break; sleep 1
  done
  echo "  Card: ${CARD:-NOT FOUND} (after $i s)"
  [ -n "$CARD" ] && pactl set-card-profile "$CARD" pro-audio
  sleep 3
  pw-metadata -n settings 0 clock.force-quantum 128 >/dev/null
  AUDIO=$(pw-jack jack_lsp 2>/dev/null | grep -i "US-20x20" | grep -vi "midi")
  echo "  Audio ports: $(echo "$AUDIO" | grep -ciE 'capture|input') inputs, $(echo "$AUDIO" | grep -ciE 'playback|output') outputs"
  echo "$AUDIO" | head -2 | sed 's/^/    /'
  IN1=$(echo "$AUDIO" | grep -iE 'capture|input' | sed -n 1p)
  IN2=$(echo "$AUDIO" | grep -iE 'capture|input' | sed -n 2p)
  OUT1=$(echo "$AUDIO" | grep -iE 'playback|output' | sed -n 1p)
  OUT2=$(echo "$AUDIO" | grep -iE 'playback|output' | sed -n 2p)
  timeout 50 pw-jack jack_simple_client >/dev/null 2>&1 &
  sleep 1
  # Under PipeWire, jack_simple_client connects to the default output (built-in card).
  # Remove all its connections and connect it to output 1/2 of the US-20x20.
  SC=$(pw-jack jack_lsp 2>/dev/null | grep -E '^(jack_)?simple(_client)?:output' | head -2)
  for port in $SC; do
    pw-jack jack_lsp -c "$port" 2>/dev/null | sed -n 's/^ \{1,\}//p' | while read -r target; do
      pw-jack jack_disconnect "$port" "$target" 2>/dev/null
    done
  done
  P1=$(echo "$SC" | sed -n 1p); P2=$(echo "$SC" | sed -n 2p)
  pw-jack jack_connect "$P1" "$OUT1" && pw-jack jack_connect "$P2" "$OUT2"
  [ -z "$P1" ] && echo "  [ERROR] ports of jack_simple_client not found"
  echo "  Sine connected: $P1 -> $OUT1, $P2 -> $OUT2"
  pw-jack jack_lsp -c 2>/dev/null | grep -A2 -E "^(jack_)?simple(_client)?:output" | sed "s/^/    /"
  timeout 48 pw-jack jack_rec -f "$T/rec-pw.wav" -d 42 -b 24 "$IN1" "$IN2" > "$T/rec-pw.log" 2>&1 &
  # Read the ERR column (field 9) of the Tascam nodes from pw-top
  errs() { pw-top -b -n 2 2>/dev/null | awk '/pro-input-0|pro-output-0/ {e[$NF]=$9} END {for (k in e) printf "%s=%s ", (k ~ /input/ ? "input" : "output"), e[k]}'; }
  sleep 5
  echo "  Counters after start (5 s):          $(errs)"
  pw-top -b -n 2 2>/dev/null | grep -iE "pro-input-0|pro-output-0|simple" | tail -3 | sed 's/^/    /'
  sleep 30
  echo "  Counters after 30 s continuous run:  $(errs)"
  wait
  python3 -I - "$T/rec-pw.wav" <<'EOF'
import sys, wave, math
try:
    w = wave.open(sys.argv[1])
except Exception as e:
    print("  Capture not readable:", e); sys.exit()
n = w.getnchannels(); r = w.getframerate(); sw = w.getsampwidth(); d = w.readframes(w.getnframes()); fr = len(d) // (sw * n)
if not fr: print("  Capture empty"); sys.exit()
out = []
for c in range(n):
    s = sum(int.from_bytes(d[(i*n+c)*sw:(i*n+c)*sw+sw], 'little', signed=True) ** 2 for i in range(0, fr, 11))
    k = len(range(0, fr, 11)); full = float(1 << (8*sw-1))
    out.append(f"{c+1}:{20*math.log10(math.sqrt(s/k)/full) if s else -999:.0f}")
print(f"  Capture: {fr/r:.2f} s, {n} channels, {r} Hz; RMS dBFS: {' '.join(out)}")
EOF
  pw-metadata -n settings 0 clock.force-quantum 0 >/dev/null
else
  echo "  skipped: pw-jack or jack_simple_client missing (sudo apt install pipewire-jack jack-example-tools)"
fi

h "PipeWire messages"
journalctl --user -u pipewire -u wireplumber --since "-5 min" --no-pager 2>/dev/null | grep -iE "xrun|error|warn" | tail -10

echo; echo "Done. Log: $LOG"
