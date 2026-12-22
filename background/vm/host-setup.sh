#!/usr/bin/env bash
# Host preparation for the TASCAM US-20x20 analysis VM (part A of the guide).
# Usage:  sudo bash ~/Documents/host-setup.sh
# Can be run repeatedly: steps that are already done are skipped.
set -euo pipefail

USER_NAME="${SUDO_USER:-$USER}"
DATA="/home/$USER_NAME/tascam-data"

[ "$(id -u)" -eq 0 ] || { echo "Please run with sudo."; exit 1; }

echo "== 1. Packages: tshark (for analysis on the host)"
apt-get install -y tshark

echo "== 2. Create the wireshark group, allow dumpcap for non-root"
echo "wireshark-common wireshark-common/install-setuid boolean true" | debconf-set-selections
DEBIAN_FRONTEND=noninteractive dpkg-reconfigure -f noninteractive wireshark-common
getent group wireshark >/dev/null || groupadd --system wireshark
usermod -aG wireshark,libvirt "$USER_NAME"

echo "== 3. Load usbmon and set it up permanently"
modprobe usbmon
echo usbmon > /etc/modules-load.d/usbmon.conf
echo 'SUBSYSTEM=="usbmon", GROUP="wireshark", MODE="0640"' > /etc/udev/rules.d/99-usbmon.rules
udevadm control --reload
udevadm trigger --subsystem-match=usbmon

echo "== 4. libvirt: service and default network (virbr0, 192.168.122.0/24)"
systemctl enable --now libvirtd.socket libvirtd.service
virsh -c qemu:///system net-info default >/dev/null 2>&1 \
  || virsh -c qemu:///system net-define /usr/share/libvirt/networks/default.xml
virsh -c qemu:///system net-autostart default
virsh -c qemu:///system net-start default 2>/dev/null || true

echo "== 5. Samba share [tascam] -> $DATA"
install -d -o "$USER_NAME" -g "$USER_NAME" "$DATA"
if ! grep -q '^\[tascam\]' /etc/samba/smb.conf; then
  cp /etc/samba/smb.conf "/etc/samba/smb.conf.before-tascam.$(date +%F-%H%M%S)"
  cat >> /etc/samba/smb.conf <<EOF

[tascam]
   path = $DATA
   valid users = $USER_NAME
   read only = no
   browseable = yes
   # only the libvirt NAT network (VM) and the host itself
   hosts allow = 192.168.122.0/24 127.0.0.1
   hosts deny = ALL
EOF
fi
testparm -s >/dev/null
systemctl restart smbd
if ! pdbedit -L 2>/dev/null | grep -q "^$USER_NAME:"; then
  echo ">> Set the Samba password for $USER_NAME (needed in the VM for Z:):"
  smbpasswd -a "$USER_NAME"
fi

echo "== 6. Firewall (ufw): allow SMB only from virbr0"
if command -v ufw >/dev/null && ufw status | grep -q 'Status: active'; then
  ufw allow in on virbr0 to any port 445 proto tcp comment 'tascam-vm samba'
fi

echo
echo "Done. Now log out and back in once (new groups wireshark/libvirt)."
echo "Then check:  id | grep -o 'wireshark\|libvirt';  virsh -c qemu:///system net-list"
