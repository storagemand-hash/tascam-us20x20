#!/usr/bin/env bash
# Capture service on the host: runs capture requests from the VM.
#
# The VM (Claude Code) creates a file NAME.request in Z:\auftraege\, content: duration in seconds.
# The service then starts dumpcap on usbmon4 and writes
#   NAME.running  as soon as the capture is running (only then perform the action in the panel)
#   NAME.done     when it has finished (content: dumpcap summary)
#   NAME.error    on an invalid request or a dumpcap error
# The file ends up in ~/tascam-data/windows-uebergabe/mitschnitte/NAME.pcapng (= Z:\windows-uebergabe\mitschnitte\).
#
# Start (as a normal user, no sudo):  bash ~/Documents/capture-service.sh
# Stop: Ctrl+C
set -uo pipefail

DATA="$HOME/tascam-data"
REQUESTS="$DATA/auftraege"
TARGET="$DATA/windows-uebergabe/mitschnitte"
IFACE="${IFACE:-usbmon4}"
mkdir -p "$REQUESTS" "$TARGET"

echo "Capture service: requests in $REQUESTS, interface $IFACE. Stop with Ctrl+C."
while true; do
  for f in "$REQUESTS"/*.request; do
    [ -e "$f" ] || continue
    name=$(basename "$f" .request)
    duration=$(tr -dc '0-9' < "$f" | head -c 4)
    rm -f "$f"
    if ! [[ "$name" =~ ^[A-Za-z0-9_.+-]{1,80}$ ]] || [ -z "$duration" ] || [ "$duration" -lt 1 ] || [ "$duration" -gt 900 ]; then
      echo "invalid request: '$name' duration '$duration' (name: A-Z a-z 0-9 _ . + -, duration 1–900 s)" > "$REQUESTS/$name.error"
      echo "$(date +%T) invalid: $name"
      continue
    fi
    file="$TARGET/$name.pcapng"
    if [ -e "$file" ]; then
      echo "File already exists: $file – choose another name" > "$REQUESTS/$name.error"
      echo "$(date +%T) already exists: $name"
      continue
    fi
    echo "$(date +%T) start: $name ($duration s)"
    dumpcap -q -i "$IFACE" -a "duration:$duration" -w "$file" > "$REQUESTS/$name.log" 2>&1 &
    pid=$!
    sleep 1
    if kill -0 "$pid" 2>/dev/null; then
      date +%FT%T > "$REQUESTS/$name.running"
    fi
    if wait "$pid"; then
      chmod 644 "$file"
      info=$(grep -o 'Packets captured: [0-9]*' "$REQUESTS/$name.log")
      mv "$REQUESTS/$name.log" "$REQUESTS/$name.done"
      echo "$(date +%T) done: $name ($info)"
    else
      mv "$REQUESTS/$name.log" "$REQUESTS/$name.error"
      echo "$(date +%T) ERROR: $name"
    fi
    rm -f "$REQUESTS/$name.running"
  done
  sleep 0.5
done
