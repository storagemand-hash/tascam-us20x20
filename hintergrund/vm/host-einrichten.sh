#!/usr/bin/env bash
# Host-Vorbereitung für die Tascam-US-20x20-Analyse-VM (Teil A der Anleitung).
# Aufruf:  sudo bash ~/Documents/host-einrichten.sh
# Mehrfach ausführbar: Schritte, die schon erledigt sind, werden übersprungen.
set -euo pipefail

NUTZER="${SUDO_USER:-$USER}"
DATEN="/home/$NUTZER/tascam-data"

[ "$(id -u)" -eq 0 ] || { echo "Bitte mit sudo starten."; exit 1; }

echo "== 1. Pakete: tshark (für Auswertungen auf dem Host)"
apt-get install -y tshark

echo "== 2. Wireshark-Gruppe anlegen, dumpcap für Nicht-Root freigeben"
echo "wireshark-common wireshark-common/install-setuid boolean true" | debconf-set-selections
DEBIAN_FRONTEND=noninteractive dpkg-reconfigure -f noninteractive wireshark-common
getent group wireshark >/dev/null || groupadd --system wireshark
usermod -aG wireshark,libvirt "$NUTZER"

echo "== 3. usbmon laden und dauerhaft einrichten"
modprobe usbmon
echo usbmon > /etc/modules-load.d/usbmon.conf
echo 'SUBSYSTEM=="usbmon", GROUP="wireshark", MODE="0640"' > /etc/udev/rules.d/99-usbmon.rules
udevadm control --reload
udevadm trigger --subsystem-match=usbmon

echo "== 4. libvirt: Dienst und Standardnetz (virbr0, 192.168.122.0/24)"
systemctl enable --now libvirtd.socket libvirtd.service
virsh -c qemu:///system net-info default >/dev/null 2>&1 \
  || virsh -c qemu:///system net-define /usr/share/libvirt/networks/default.xml
virsh -c qemu:///system net-autostart default
virsh -c qemu:///system net-start default 2>/dev/null || true

echo "== 5. Samba-Freigabe [tascam] -> $DATEN"
install -d -o "$NUTZER" -g "$NUTZER" "$DATEN"
if ! grep -q '^\[tascam\]' /etc/samba/smb.conf; then
  cp /etc/samba/smb.conf "/etc/samba/smb.conf.vor-tascam.$(date +%F-%H%M%S)"
  cat >> /etc/samba/smb.conf <<EOF

[tascam]
   path = $DATEN
   valid users = $NUTZER
   read only = no
   browseable = yes
   # nur das libvirt-NAT-Netz (VM) und der Host selbst
   hosts allow = 192.168.122.0/24 127.0.0.1
   hosts deny = ALL
EOF
fi
testparm -s >/dev/null
systemctl restart smbd
if ! pdbedit -L 2>/dev/null | grep -q "^$NUTZER:"; then
  echo ">> Samba-Passwort für $NUTZER festlegen (wird in der VM für Z: gebraucht):"
  smbpasswd -a "$NUTZER"
fi

echo "== 6. Firewall (ufw): SMB nur von virbr0 zulassen"
if command -v ufw >/dev/null && ufw status | grep -q 'Status: active'; then
  ufw allow in on virbr0 to any port 445 proto tcp comment 'tascam-vm samba'
fi

echo
echo "Fertig. Jetzt einmal ab- und wieder anmelden (neue Gruppen wireshark/libvirt)."
echo "Danach prüfen:  id | grep -o 'wireshark\|libvirt';  virsh -c qemu:///system net-list"
