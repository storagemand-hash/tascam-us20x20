#!/bin/bash
# Richtet alles für das TASCAM US-20x20 auf einem (neuen) Ubuntu-Rechner ein. Als normaler Benutzer ausführen:
#   bash einrichten.sh
# Schritte (jeder wird übersprungen, wenn schon erledigt; das Skript kann beliebig oft laufen):
#   1. fehlende Pakete installieren (fragt vorher)
#   2. Secure-Boot-Schlüssel (MOK) prüfen; fehlt er: bau/mok-einrichten.sh, neu starten, dann einrichten.sh nochmal
#   3. Startmenü-Gruppe "TASCAM US-20x20": "US-20x20: Treiber laden" und "US-20x20: Treiber entladen"
#   4. Treiber bauen und laden
# Log: logs/einrichten.log

DIR="$(cd "$(dirname "$0")" && pwd)"
mkdir -p "$DIR/logs"
exec > >(tee -a "$DIR/logs/einrichten.log") 2>&1
echo; echo "######## $(date '+%F %T')  einrichten.sh"

ok()   { echo "  [ok]     $*"; }
fail() { echo "  [FEHLER] $*"; exit 1; }

[ "$(id -u)" -ne 0 ] || fail "Bitte als normaler Benutzer ausführen, nicht mit sudo."
command -v apt-get >/dev/null || fail "Kein apt: gedacht für Ubuntu."
KV=$(uname -r | cut -d- -f1)

echo "== 1. Pakete"
PAKETE=(build-essential patch "linux-headers-$(uname -r)" "linux-source-$KV" mokutil shim-signed
        alsa-utils pulseaudio-utils)
KGCC=$(sed -n 's/.*gcc[^)]*) \([0-9]*\)\..*/\1/p' /proc/version | head -1)
[ -n "$KGCC" ] && PAKETE+=("gcc-$KGCC")
FEHLT=()
for p in "${PAKETE[@]}"; do
  dpkg-query -W -f='${Status}' "$p" 2>/dev/null | grep -q "ok installed" || FEHLT+=("$p")
done
if [ ${#FEHLT[@]} -eq 0 ]; then
  ok "alle Pakete vorhanden"
else
  echo "  Es fehlen: ${FEHLT[*]}"
  read -r -p "  Jetzt mit apt installieren? [j/N] " A
  [ "$A" = "j" ] || [ "$A" = "J" ] || fail "Abgebrochen. Von Hand: sudo apt install ${FEHLT[*]}"
  sudo apt-get update && sudo apt-get install -y "${FEHLT[@]}" || fail "apt fehlgeschlagen"
  ok "installiert"
fi

echo "== 2. Secure Boot"
if mokutil --sb-state 2>/dev/null | grep -q enabled; then
  if sudo test -f /var/lib/shim-signed/mok/MOK.der \
     && sudo mokutil --test-key /var/lib/shim-signed/mok/MOK.der 2>&1 | grep -q "already enrolled"; then
    ok "Secure Boot an, MOK eingetragen"
  else
    echo "  Secure Boot ist an, der Schlüssel zum Signieren fehlt oder ist noch nicht eingetragen."
    bash "$DIR/bau/mok-einrichten.sh"
    echo
    echo "  Nach dem Neustart und 'Enroll MOK' bitte einrichten.sh noch einmal ausführen."
    exit 0
  fi
else
  ok "Secure Boot aus"
fi

echo "== 3. Startmenü"
bash "$DIR/desktop/einrichten.sh" | sed 's/^/  /'

echo "== 4. Treiber bauen und laden"
bash "$DIR/treiber-laden.sh" || fail "Treiber laden fehlgeschlagen, siehe logs/treiber.log und logs/bauen.log"
echo
ok "Fertig. Später vor jeder Nutzung: Startmenü \"US-20x20: Treiber laden\" oder bash $DIR/treiber-laden.sh"
