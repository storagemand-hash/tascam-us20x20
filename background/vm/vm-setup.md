# TASCAM US-20x20 – analysis setup with a Windows 10 VM

Goal: capture the complete control protocol of the TASCAM US-20x20. Claude Code runs **inside** the Windows VM, operates the Settings Panel and captures the USB traffic with USBPcap. The init sequence at boot is additionally recorded on the Ubuntu host with usbmon.

```
Ubuntu host (KVM/libvirt, usbmon, Samba share)
 └── Windows 10 VM
      ├── TASCAM driver + Settings Panel
      ├── Wireshark + USBPcap
      ├── Python (screenshots, clicks)
      └── Claude Code (works in C:\tascam)
 TASCAM US-20x20 ── USB passthrough ──► VM
```

**Basic rule:** The order below is chosen on purpose. Please do not move steps forward, especially do not install the TASCAM driver before Windows Update.

---

## Part A – Ubuntu host

### A1. Packages and permissions
```bash
sudo apt install qemu-kvm libvirt-daemon-system virt-manager wireshark samba
sudo usermod -aG libvirt,wireshark $USER        # then log out and back in
```
sudo apt install -y qemu-system-x86 libvirt-daemon-system libvirt-clients bridge-utils virt-manager
Group »wireshark« does not exist.




### A2. usbmon for init captures
```bash
sudo modprobe usbmon
echo usbmon | sudo tee /etc/modules-load.d/usbmon.conf
echo 'SUBSYSTEM=="usbmon", GROUP="wireshark", MODE="0640"' | sudo tee /etc/udev/rules.d/99-usbmon.rules
sudo udevadm control --reload && sudo udevadm trigger
```
You find the bus number of the device with `lsusb | grep 0644` (TEAC). The line there shows `Bus 00X`.

### A3. Storage folder outside the VM (important!)
Captures and results must **not** be stored in the VM. Reverting to a snapshot would otherwise delete them.
```bash
mkdir -p ~/tascam-data
sudo smbpasswd -a $USER
```
Append to the end of `/etc/samba/smb.conf`:
```
[tascam]
   path = /home/YOURNAME/tascam-data
   valid users = YOURNAME
   read only = no
   interfaces = virbr0
   bind interfaces only = yes
```
Then `sudo systemctl restart smbd`. With `interfaces = virbr0` the share is only reachable for VMs and not on the LAN.

### A4. Get the Windows 10 ISO and the virtio drivers
- Windows 10 ISO (22H2) from Microsoft; you need a valid license.
- `virtio-win.iso` from the Fedora project (stable). Only needed if you use virtio in A5.

### A5. Create the VM (virt-manager)
1. New VM → Windows 10 ISO → operating system "Microsoft Windows 10"
2. 4 GB RAM, 2 vCPUs, 60 GB disk
3. Check **"Customize configuration before install"**, then:
   - Overview: chipset **Q35**, firmware **BIOS**
   - CPU: **host-model** (so the VM can later move to another machine)
   - Disk: bus **virtio** (or SATA if you want to skip the virtio drivers)
   - Network: NAT (`default`), model **virtio** (or e1000)
   - Add a second CD drive with `virtio-win.iso`
   - USB controller: model **USB 3 (qemu-xhci)**
   - Add hardware → Input → **EvTouch USB Graphics Tablet** (if not already present)
   - **Do NOT add the TASCAM yet.** That comes in step B8.
4. Start the installation.

---

## Part B – In the Windows VM (keep the order)

### B1. Install Windows 10
- With a virtio disk: in the installer "Load driver" → virtio CD → `viostor\w10\amd64`
- Create a **local account** and do not use a Microsoft account. At the network prompt choose "I don't have internet".

### B2. virtio guest tools
virtio CD → install `virtio-win-guest-tools.exe`. Afterwards network and screen resolution work. Restart.

### B3. Windows Update – once, completely
Settings → Update → keep installing and restarting until nothing more comes. Then pause updates:
- Windows 10 Pro: `gpedit.msc` → Computer Configuration → Administrative Templates → Windows Components → Windows Update → "Configure Automatic Updates" → **Disabled**
- Windows 10 Home: pause updates in Settings for the maximum time

This way no later update changes the USB stack or pulls in a different TASCAM driver.

### B4. Display and power (important for operation by Claude)
- Resolution fixed at **1280×800** (or 1280×1024), scaling **100 %**
- Power options: turn off display **Never**, sleep **Never**
- Screen saver off, lock screen after inactivity off
- Set up automatic sign-in of the user (`netplwiz` → uncheck "Users must enter a user name and password to use this computer")

Claude can only operate what is on an unlocked, visible desktop.

### B5. Map the network drive
Explorer → "Map network drive" → drive **Z:** → `\\192.168.122.1\tascam` → check "Reconnect at sign-in". Use the Samba credentials from A3.

### B6. Install tools
In this order, each with the default options unless stated otherwise:

1. **Wireshark** (current Windows version, wireshark.org)
   - Check **USBPcap** in the installer. Npcap is not needed.
   - Then **restart** (USBPcap is a filter driver).
2. **Git for Windows** (git-scm.com). This gives Claude Code a Bash shell.
3. **Python 3** (python.org). Check **"Add python.exe to PATH"**.
   Then in PowerShell:
   ```powershell
   pip install pyautogui pillow pywinauto
   ```
   pyautogui handles screenshots and clicks. pywinauto checks whether the panel has standard controls.

### B7. Snapshot "basis" (on the host)
Shut down the VM, then:
```bash
virsh snapshot-create-as win10-tascam basis "Windows + tools, without TASCAM"
```

### B8. Connect the TASCAM and install the driver
1. On the host: in virt-manager → Add hardware → USB host device → **TEAC/TASCAM US-20x20**
2. Start the VM. The device should appear in Device Manager as an unknown device.
3. Install the TASCAM driver + Settings Panel from tascam.eu. **Write down the version number** in `Z:\versions.txt`.
4. If the installer offers a firmware update: **decline it for now** and discuss it with Claude. The firmware version is part of the analysis state.
5. Restart, open the Settings Panel and check whether the device is recognized.

### B9. Install Claude Code
PowerShell (not as administrator):
```powershell
irm https://claude.ai/install.ps1 | iex
```
Open a new PowerShell window, then:
```powershell
claude --version
mkdir C:\tascam
cd C:\tascam
claude
```
On first start, sign in with the **team account** in the browser.

### B10. Project rules for Claude
Create the file `C:\tascam\CLAUDE.md` with this content:
```markdown
# Project: TASCAM US-20x20 protocol analysis

- Goal: document the complete control of the US-20x20 (control → USB request → values)
- Always save results and captures to Z:\, never only to C:\
- Change exactly one control per action, log every action with a timestamp
- FORBIDDEN without explicit approval: firmware update, factory reset,
  driver uninstallation, sending own USB requests to the device,
  changing Windows settings
- For physical interventions (device off/on, button on the device) ask the user
```
We set the permissions (what Claude may do without asking) together at the first start. Until then Claude Code asks before every command.

### B11. Snapshot "clean" (on the host)
Shut down the VM:
```bash
virsh snapshot-create-as win10-tascam clean "TASCAM driver + Claude Code, initial state"
```

---

## Part C – Restrict the network (after B11)

Claude Code needs outgoing HTTPS to the API. The VM does not need anything else:
- Windows Update is already disabled (B3).
- Optionally you block everything except DNS, HTTPS and Samba for the VM on the host. We discuss this before it is set up.

---

## Part D – Init capture on the host (when needed)

The driver startup cannot be fully captured inside the VM. For that:
```bash
dumpcap -i usbmon<BUS> -w ~/tascam-data/init-$(date +%F-%H%M).pcapng
```
Then start the VM until the Settings Panel shows the device, and stop with Ctrl+C. The file automatically ends up in the share and is visible to Claude in the VM under Z:\.

---

## Checklist

- [ ] A1–A3 host prepared, share reachable
- [ ] A5 VM with Q35/BIOS/qemu-xhci/tablet
- [ ] B1–B3 Windows installed and updated, updates off
- [ ] B4 resolution fixed, no standby, autologin
- [ ] B5 Z: connected
- [ ] B6 Wireshark+USBPcap, Git, Python + packages
- [ ] B7 snapshot "basis"
- [ ] B8 TASCAM passed through, driver installed, version noted
- [ ] B9–B10 Claude Code signed in, CLAUDE.md created
- [ ] B11 snapshot "clean"
