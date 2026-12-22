#!/bin/bash
# Set up the Secure Boot key (MOK) so that the kernel loads the self-built driver. Once per machine.
# Only needed if Secure Boot is on. Run on the machine as a normal user (asks for sudo):
#   bash setup-mok.sh
#
# Procedure:
#   1. If a MOK already exists in /var/lib/shim-signed/mok (e.g. from NVIDIA/VirtualBox via DKMS), it is used.
#      Otherwise one is created. The private key MOK.priv belongs to root only and never leaves the machine.
#   2. If it is not enrolled yet, it is queued for enrollment. mokutil asks for a ONE-TIME password (remember it).
#   3. Reboot. During startup a blue screen "MOK management" appears and waits only briefly for a key:
#        Enroll MOK -> Continue -> Yes -> enter password -> Reboot
#      Missed the screen? Run this script once more and reboot.
#   4. Then run this script once more: it then reports "enrolled".

MOK_DIR=/var/lib/shim-signed/mok
ok()   { echo "  [ok]     $*"; }
fail() { echo "  [ERROR] $*"; exit 1; }

mokutil --sb-state 2>/dev/null | grep -q enabled || { ok "Secure Boot is off, no MOK needed."; exit 0; }
command -v mokutil >/dev/null || fail "mokutil missing: sudo apt install mokutil shim-signed"
sudo -v || fail "sudo not possible"

if sudo test -f "$MOK_DIR/MOK.priv" && sudo test -f "$MOK_DIR/MOK.der"; then
  ok "MOK present in $MOK_DIR"
else
  echo "== No MOK present, creating one"
  sudo update-secureboot-policy --new-key 2>/dev/null
  if ! sudo test -f "$MOK_DIR/MOK.priv"; then
    sudo mkdir -p "$MOK_DIR"
    sudo openssl req -new -x509 -newkey rsa:2048 -nodes -days 36500 -outform DER \
         -keyout "$MOK_DIR/MOK.priv" -out "$MOK_DIR/MOK.der" \
         -subj "/CN=$(hostname) Secure Boot Module Signature key/" || fail "Creating the key failed"
  fi
  sudo chmod 600 "$MOK_DIR/MOK.priv"
  ok "MOK created"
fi

if sudo mokutil --test-key "$MOK_DIR/MOK.der" 2>&1 | grep -q "already enrolled"; then
  ok "MOK is enrolled. Done."
  exit 0
fi

echo "== Queue MOK for enrollment. You will be asked twice for a one-time password (make one up, needed at reboot)."
sudo mokutil --import "$MOK_DIR/MOK.der" || fail "mokutil --import failed"
ok "queued"
echo
echo "  Now reboot. In the blue 'MOK management' screen press a key quickly, then:"
echo "    Enroll MOK -> Continue -> Yes -> password -> Reboot"
echo "  Then run this script once more."
