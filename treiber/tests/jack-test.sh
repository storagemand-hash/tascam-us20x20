#!/bin/bash
# JACK-Test für das TASCAM US-20x20 mit dem gepatchten snd-usb-audio.
# Auf dem HOST als normaler Benutzer (nicht mit sudo) ausführen:
#   bash treiber/tests/jack-test.sh        (Teil A und B)
#   bash treiber/tests/jack-test.sh B      (nur Teil B)
# Voraussetzung (einmalig): sudo apt install jackd2 jack-example-tools pipewire-jack
# Das Protokoll landet in treiber/logs/jack-test.log.
# Lautstärke vorher runter: jack_simple_client spielt einen Sinuston auf Ausgang 1/2.
#
# Teil A: echtes jackd direkt auf hw:US20x20 (PipeWire wird dafür angehalten)
#         Puffer 256, 128 und 64 Samples x 2 Perioden, 48 kHz, 20 Ein-/20 Ausgänge,
#         je 10 s Leerlauf + 20 s Last (Sinus-Wiedergabe + Aufnahme).
# Teil B: JACK über PipeWire (pw-jack) mit Quantum 128.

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

h "Umgebung"
date; uname -r
echo "snd_usb_audio taint: $(cat /sys/module/snd_usb_audio/taint 2>&1)   (O = gepatchter Treiber)"
echo "Gruppen: $(id -nG)"
echo "Echtzeit-Limit (ulimit -r): $(ulimit -r)   Memlock (ulimit -l): $(ulimit -l)"
for b in jackd jack_lsp jack_bufsize jack_simple_client jack_rec pw-jack; do
  printf "  %-20s %s\n" "$b" "$(command -v $b || echo FEHLT)"
done
jackd --version 2>/dev/null | head -1

# Hilfsfunktion: zählt Probleme im jackd-Log
probleme() { grep -ciE "xrun|time ?out|error|failed|cannot" "$1"; }

run_jackd() {   # $1 = Periodengröße
  local P=$1 L="$T/jackd-$1.log"
  h "Teil A: jackd, 48 kHz, $P Samples x 2 Perioden ($(awk "BEGIN{printf \"%.1f\", 2*$P/48}") ms)"
  jackd -R -d alsa -d hw:US20x20 -r 48000 -p "$P" -n 2 -i 20 -o 20 > "$L" 2>&1 &
  local J=$!
  sleep 3
  if ! kill -0 $J 2>/dev/null; then
    echo "  jackd ist nicht gestartet. Log:"; sed 's/^/    /' "$L" | tail -20; return
  fi
  echo "  Samplerate: $(jack_samplerate 2>/dev/null)  Puffer: $(jack_bufsize 2>/dev/null | head -1)"
  echo "  Ports: $(jack_lsp 2>/dev/null | grep -c '^system:capture') Eingänge, $(jack_lsp 2>/dev/null | grep -c '^system:playback') Ausgänge"
  local n0; n0=$(probleme "$L")
  sleep 10
  local n1; n1=$(probleme "$L")
  echo "  Leerlauf 10 s: $((n1 - n0)) Problem-Meldungen"
  timeout 20 jack_simple_client >/dev/null 2>&1 &
  sleep 0.5
  timeout 19 jack_rec -f "$T/rec-$P.wav" -d 18 -b 24 system:capture_1 system:capture_2 > "$T/rec-$P.log" 2>&1
  pkill -x jack_simple_client 2>/dev/null
  sleep 1
  local n2; n2=$(probleme "$L")
  echo "  Last 20 s (Sinus raus, Aufnahme Kanal 1+2 rein): $((n2 - n1)) Problem-Meldungen"
  python3 -I - "$T/rec-$P.wav" <<'EOF'
import sys, wave, math
try:
    w = wave.open(sys.argv[1])
except Exception as e:
    print("  Aufnahme nicht lesbar:", e); sys.exit()
n = w.getnchannels(); r = w.getframerate(); sw = w.getsampwidth(); d = w.readframes(w.getnframes()); fr = len(d) // (sw * n)
out = []
for c in range(n):
    s = sum(int.from_bytes(d[(i*n+c)*sw:(i*n+c)*sw+sw], 'little', signed=True) ** 2 for i in range(0, fr, 11))
    k = len(range(0, fr, 11)); full = float(1 << (8*sw-1))
    out.append(f"{c+1}:{20*math.log10(math.sqrt(s/k)/full) if s else -999:.0f}")
print(f"  Aufnahme: {fr/r:.2f} s, {n} Kanäle, {r} Hz; RMS dBFS: {' '.join(out)}")
EOF
  kill $J 2>/dev/null; wait $J 2>/dev/null
  echo "  Problem-Meldungen von jackd (max. 10):"
  grep -iE "xrun|time ?out|error|failed|cannot" "$L" | sort | uniq -c | sort -rn | head -10 | sed 's/^/    /'
  sleep 2
}

if [ "$1" != "B" ] && command -v jackd >/dev/null; then
  systemctl --user stop pipewire.socket pipewire-pulse.socket pipewire pipewire-pulse wireplumber
  sleep 2
  for P in 256 128 64; do run_jackd $P; done
  systemctl --user start pipewire.socket pipewire-pulse.socket wireplumber
else
  h "Teil A übersprungen"
fi

h "Teil B: JACK über PipeWire (pw-jack), Quantum 128"
if command -v pw-jack >/dev/null && command -v jack_simple_client >/dev/null; then
  systemctl --user start pipewire.socket pipewire-pulse.socket wireplumber
  # Warten, bis WirePlumber die Karte wieder eingerichtet hat (nach Teil A bis zu 30 s)
  for i in $(seq 1 30); do
    CARD=$(pactl list short cards 2>/dev/null | awk '/US-20x20|US20x20/ {print $2; exit}')
    [ -n "$CARD" ] && break; sleep 1
  done
  echo "  Karte: ${CARD:-NICHT GEFUNDEN} (nach $i s)"
  [ -n "$CARD" ] && pactl set-card-profile "$CARD" pro-audio
  sleep 3
  pw-metadata -n settings 0 clock.force-quantum 128 >/dev/null
  AUDIO=$(pw-jack jack_lsp 2>/dev/null | grep -i "US-20x20" | grep -vi "midi")
  echo "  Audio-Ports: $(echo "$AUDIO" | grep -ciE 'capture|input') Eingänge, $(echo "$AUDIO" | grep -ciE 'playback|output') Ausgänge"
  echo "$AUDIO" | head -2 | sed 's/^/    /'
  IN1=$(echo "$AUDIO" | grep -iE 'capture|input' | sed -n 1p)
  IN2=$(echo "$AUDIO" | grep -iE 'capture|input' | sed -n 2p)
  OUT1=$(echo "$AUDIO" | grep -iE 'playback|output' | sed -n 1p)
  OUT2=$(echo "$AUDIO" | grep -iE 'playback|output' | sed -n 2p)
  timeout 50 pw-jack jack_simple_client >/dev/null 2>&1 &
  sleep 1
  # jack_simple_client verbindet sich unter PipeWire mit dem Standard-Ausgang (eingebaute Karte).
  # Alle seine Verbindungen lösen und fest mit Ausgang 1/2 des US-20x20 verbinden.
  SC=$(pw-jack jack_lsp 2>/dev/null | grep -E '^(jack_)?simple(_client)?:output' | head -2)
  for port in $SC; do
    pw-jack jack_lsp -c "$port" 2>/dev/null | sed -n 's/^ \{1,\}//p' | while read -r ziel; do
      pw-jack jack_disconnect "$port" "$ziel" 2>/dev/null
    done
  done
  P1=$(echo "$SC" | sed -n 1p); P2=$(echo "$SC" | sed -n 2p)
  pw-jack jack_connect "$P1" "$OUT1" && pw-jack jack_connect "$P2" "$OUT2"
  [ -z "$P1" ] && echo "  [FEHLER] Ports von jack_simple_client nicht gefunden"
  echo "  Sinus verbunden: $P1 -> $OUT1, $P2 -> $OUT2"
  pw-jack jack_lsp -c 2>/dev/null | grep -A2 -E "^(jack_)?simple(_client)?:output" | sed "s/^/    /"
  timeout 48 pw-jack jack_rec -f "$T/rec-pw.wav" -d 42 -b 24 "$IN1" "$IN2" > "$T/rec-pw.log" 2>&1 &
  # ERR-Spalte (Feld 9) der Tascam-Knoten aus pw-top lesen
  errs() { pw-top -b -n 2 2>/dev/null | awk '/pro-input-0|pro-output-0/ {e[$NF]=$9} END {for (k in e) printf "%s=%s ", (k ~ /input/ ? "Eingang" : "Ausgang"), e[k]}'; }
  sleep 5
  echo "  Zählerstand nach Start (5 s):      $(errs)"
  pw-top -b -n 2 2>/dev/null | grep -iE "pro-input-0|pro-output-0|simple" | tail -3 | sed 's/^/    /'
  sleep 30
  echo "  Zählerstand nach 30 s Dauerbetrieb: $(errs)"
  wait
  python3 -I - "$T/rec-pw.wav" <<'EOF'
import sys, wave, math
try:
    w = wave.open(sys.argv[1])
except Exception as e:
    print("  Aufnahme nicht lesbar:", e); sys.exit()
n = w.getnchannels(); r = w.getframerate(); sw = w.getsampwidth(); d = w.readframes(w.getnframes()); fr = len(d) // (sw * n)
if not fr: print("  Aufnahme leer"); sys.exit()
out = []
for c in range(n):
    s = sum(int.from_bytes(d[(i*n+c)*sw:(i*n+c)*sw+sw], 'little', signed=True) ** 2 for i in range(0, fr, 11))
    k = len(range(0, fr, 11)); full = float(1 << (8*sw-1))
    out.append(f"{c+1}:{20*math.log10(math.sqrt(s/k)/full) if s else -999:.0f}")
print(f"  Aufnahme: {fr/r:.2f} s, {n} Kanäle, {r} Hz; RMS dBFS: {' '.join(out)}")
EOF
  pw-metadata -n settings 0 clock.force-quantum 0 >/dev/null
else
  echo "  übersprungen: pw-jack oder jack_simple_client fehlt (sudo apt install pipewire-jack jack-example-tools)"
fi

h "PipeWire-Meldungen"
journalctl --user -u pipewire -u wireplumber --since "-5 min" --no-pager 2>/dev/null | grep -iE "xrun|error|warn" | tail -10

echo; echo "Fertig. Protokoll: $LOG"
