#!/bin/bash
# Secure-Boot-Schlüssel (MOK) einrichten, damit der Kernel den selbst gebauten Treiber lädt. Einmal pro Rechner.
# Nur nötig, wenn Secure Boot an ist. Auf dem Rechner als normaler Benutzer ausführen (fragt nach sudo):
#   bash mok-einrichten.sh
#
# Ablauf:
#   1. Gibt es schon einen MOK in /var/lib/shim-signed/mok (z. B. durch NVIDIA/VirtualBox per DKMS), wird er benutzt.
#      Sonst wird einer angelegt. Der private Schlüssel MOK.priv gehört nur root und verlässt den Rechner nie.
#   2. Ist er noch nicht eingetragen, wird er vorgemerkt. Dabei fragt mokutil nach einem EINMAL-Passwort (gut merken).
#   3. Neu starten. Beim Start erscheint ein blauer Bildschirm "MOK management" und wartet nur kurz auf eine Taste:
#        Enroll MOK -> Continue -> Yes -> Passwort eingeben -> Reboot
#      Bildschirm verpasst? Dieses Skript noch einmal ausführen und neu starten.
#   4. Danach dieses Skript noch einmal ausführen: es meldet dann "eingetragen".

MOK_DIR=/var/lib/shim-signed/mok
ok()   { echo "  [ok]     $*"; }
fail() { echo "  [FEHLER] $*"; exit 1; }

mokutil --sb-state 2>/dev/null | grep -q enabled || { ok "Secure Boot ist aus, kein MOK nötig."; exit 0; }
command -v mokutil >/dev/null || fail "mokutil fehlt: sudo apt install mokutil shim-signed"
sudo -v || fail "sudo nicht möglich"

if sudo test -f "$MOK_DIR/MOK.priv" && sudo test -f "$MOK_DIR/MOK.der"; then
  ok "MOK vorhanden in $MOK_DIR"
else
  echo "== Kein MOK vorhanden, lege einen an"
  sudo update-secureboot-policy --new-key 2>/dev/null
  if ! sudo test -f "$MOK_DIR/MOK.priv"; then
    sudo mkdir -p "$MOK_DIR"
    sudo openssl req -new -x509 -newkey rsa:2048 -nodes -days 36500 -outform DER \
         -keyout "$MOK_DIR/MOK.priv" -out "$MOK_DIR/MOK.der" \
         -subj "/CN=$(hostname) Secure Boot Module Signature key/" || fail "Schlüssel anlegen fehlgeschlagen"
  fi
  sudo chmod 600 "$MOK_DIR/MOK.priv"
  ok "MOK angelegt"
fi

if sudo mokutil --test-key "$MOK_DIR/MOK.der" 2>&1 | grep -q "already enrolled"; then
  ok "MOK ist eingetragen. Fertig."
  exit 0
fi

echo "== MOK vormerken. Gleich wird zweimal ein Einmal-Passwort abgefragt (selbst ausdenken, beim Neustart nötig)."
sudo mokutil --import "$MOK_DIR/MOK.der" || fail "mokutil --import fehlgeschlagen"
ok "vorgemerkt"
echo
echo "  Jetzt neu starten. Im blauen Bildschirm 'MOK management' schnell eine Taste drücken, dann:"
echo "    Enroll MOK -> Continue -> Yes -> Passwort -> Reboot"
echo "  Danach dieses Skript noch einmal ausführen."
