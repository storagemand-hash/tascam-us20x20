#!/bin/bash
# MIDI test for the TASCAM US-20x20.
# Connect MIDI OUT to MIDI IN on the device with one MIDI cable first. Do not test through a cheap
# USB MIDI adapter: some lose data themselves (section 5.5 in docs/DRIVER.md).
# Run as a normal user (not with sudo):
#   bash driver/tests/midi-test.sh            # without and with running audio, about 45 s
#   bash driver/tests/midi-test.sh noaudio    # only without audio
# The audio part plays silence and captures 20 channels at 48 kHz. If another program (e.g. PipeWire)
# already plays and captures, its streams are used instead.
# Only the first MIDI port is used; nothing is ever sent to "MIDI 2", whose purpose is unknown.
# The log goes to driver/logs/midi-test.log. Exit code 0 = all tests passed.

DIR="$(cd "$(dirname "$0")" && pwd)"
LOG="$(cd "$DIR/.." && pwd)/logs/midi-test.log"
T=$(mktemp -d)
mkdir -p "$DIR/../logs"
exec > >(tee "$LOG") 2>&1
AUDIO=()
cleanup() { [ ${#AUDIO[@]} -gt 0 ] && kill "${AUDIO[@]}" 2>/dev/null; rm -rf "$T"; }
trap cleanup EXIT

h() { echo; echo "===== $* ====="; }

cat > "$T/midi.py" <<'EOF2'
# Usage: midi.py <card number>
import os, random, select, statistics, sys, threading, time
card = sys.argv[1]
try:
    fd = os.open(f"/dev/snd/midiC{card}D0", os.O_RDWR | os.O_NONBLOCK)
except OSError as e:
    sys.exit(f"  [ERROR] cannot open the MIDI port: {e.strerror} (used by another program?)")

# If the first port is busy, the kernel hands out the next free one ("MIDI 2"). Check before sending.
mine, sect = set(), ""
for line in open(f"/proc/asound/card{card}/midi0"):
    if line.startswith(("Output", "Input")):
        sect = line.strip()
    elif "Owner PID" in line and line.split(":")[1].strip() == str(os.getpid()):
        mine.add(sect)
if mine != {"Output 0", "Input 0"}:
    sys.exit(f"  [ERROR] got {sorted(mine)} instead of the first port; close other MIDI programs")

def read_for(seconds):
    while select.select([fd], [], [], seconds)[0]:
        os.read(fd, 4096)

def write(data):
    while data:
        select.select([], [fd], [])
        try:
            data = data[os.write(fd, data):]
        except BlockingIOError:
            pass

def loop(msgs, rate=0):
    """Send msgs (rate in bytes/s, 0 = unpaced) and return what comes back."""
    stop, got = threading.Event(), []
    def rx():
        last = time.monotonic()
        while not (stop.is_set() and time.monotonic() - last > 0.4):
            if select.select([fd], [], [], 0.05)[0]:
                got.append(os.read(fd, 4096)); last = time.monotonic()
    th = threading.Thread(target=rx); th.start()
    t0, n = time.monotonic(), 0
    for m in msgs:
        if rate:
            time.sleep(max(0, t0 + n / rate - time.monotonic()))
        write(m); n += len(m)
    stop.set(); th.join()
    return b"".join(got)

failed = 0
def result(name, ok, text):
    global failed
    failed += not ok
    print(f"  {'[ok]   ' if ok else '[ERROR]'} {name}: {text}", flush=True)

def test(name, msgs, rate=0):
    got, want = loop(msgs, rate), b"".join(msgs)
    result(name, got == want, f"{len(got)} of {len(want)} bytes" + ("" if got == want else ", data differs"))
    if not got:
        sys.exit("  [ERROR] nothing comes back any more, aborting. Was the cable unplugged?")

random.seed(1)
r = lambda: random.randrange(128)
notes = lambda n: [bytes([0x90 | random.randrange(16), r(), r()]) for _ in range(n)]

read_for(0.3)
if not loop([bytes([0x90, 60, 1, 0x80, 60, 0])]):
    sys.exit("  [ERROR] nothing comes back. Is a cable plugged in from MIDI OUT to MIDI IN?")

test("all message types", [bytes.fromhex(x) for x in (
    "903C40", "803C00", "A03C05", "B00163", "C005", "D007", "E00141", "F112", "F20102", "F303", "F6", "FE")] * 20)
test("clock/start/continue/stop back to back", [bytes([x]) for x in b"\xf8\xfa\xfb\xfc"] * 25)
test("SysEx 4 kB", [b"\xf0\x7d" + bytes(r() for _ in range(4000)) + b"\xf7"])
test("notes at 800 bytes/s", notes(400), 800)
test("notes at 3000 bytes/s, 5 s", notes(5000), 3000)
test("burst of 6600 bytes", notes(2200))

lat = []
for i in range(200):
    m = bytes([0x90, i % 128, 1 + i % 100]); t = time.perf_counter(); write(m); g = b""
    while len(g) < 3 and select.select([fd], [], [], 0.5)[0]:
        g += os.read(fd, 64)
    if g != m:
        break
    lat.append((time.perf_counter() - t) * 1000)
    time.sleep(0.003)
result("round trip", len(lat) == 200, f"{len(lat)} of 200 notes" + (
    f", median {statistics.median(lat):.2f} ms, max {max(lat):.2f} ms" if lat else ""))

got = loop(notes(3000))
print(f"  [info]  burst of 9000 bytes: {len(got)} arrive (loss is expected, the device buffers about 7 kB)")
test("notes after the overflow", notes(20), 300)
loop([bytes([0xB0 | c, 123, 0]) for c in range(16)])       # all notes off
sys.exit(1 if failed else 0)
EOF2

h "Environment"
date
uname -r
echo "snd_usb_audio taint: $(cat /sys/module/snd_usb_audio/taint 2>&1)   (O = patched driver)"
CARD=$(grep -l '^US20x20$' /proc/asound/card*/id 2>/dev/null | head -1 | sed 's/.*card\([0-9]*\).*/\1/')
[ -n "$CARD" ] || { echo "US-20x20 not found, aborting."; exit 1; }
echo "Card: $CARD"
amidi -l | grep -E "hw:$CARD,"
RC=0

h "Test 1: MIDI without audio"
python3 -I "$T/midi.py" "$CARD" || RC=1

if [ "$1" != "noaudio" ] && [ "$RC" = 0 ]; then
  h "Test 2: MIDI with running audio"
  running() { [ "$(grep -c 'Status: Running' "/proc/asound/card$CARD/stream0")" = 2 ]; }
  if running; then
    echo "  Capture and playback are already running in another program (e.g. PipeWire), using these streams."
  else
    FMT=(-q -D "hw:$CARD,0" -t raw -f S24_3LE -c 20 -r 48000)
    aplay "${FMT[@]}" /dev/zero & AUDIO+=($!)
    sleep 1
    arecord "${FMT[@]}" /dev/null & AUDIO+=($!)
    sleep 1
  fi
  if running; then
    for d in p c; do
      echo "  pcm0$d: $(grep -E '^(channels|rate|format):' "/proc/asound/card$CARD/pcm0$d/sub0/hw_params" | tr '\n' ' ')"
    done
    python3 -I "$T/midi.py" "$CARD" || RC=1
    if running; then echo "  [ok]    audio still running"
    else echo "  [ERROR] audio stopped during the test (or the other program closed the device)"; RC=1; fi
  else
    echo "  [ERROR] audio does not start (device used by another program? 'fuser -v /dev/snd/*')"; RC=1
  fi
fi

echo
[ "$RC" = 0 ] && echo "All tests passed. Log: $LOG" || echo "There were ERRORS. Log: $LOG"
exit $RC
