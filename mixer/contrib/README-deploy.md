# US-20x20 Mixer – Installation

This folder contains everything needed to run the mixer: the service `us20x20d` (Python), the web UI, the service and launcher files, and the udev rule.

## Requirements

Linux with systemd, Python 3.11 or later, a TASCAM US-20x20 on USB. Once, with sudo (`./install.sh --system` shows these commands too):

```sh
sudo apt install python3-usb python3-websockets qrencode
sudo cp contrib/70-us20x20.rules /etc/udev/rules.d/
sudo udevadm control --reload && sudo udevadm trigger
```

Then unplug the device once and plug it back in.

## Install and update

```sh
./install.sh
```

- **Copies the program** to `~/.local/share/us20x20-mixer`. The service runs from there, not from this folder.
- **Sets up:**
  - the user service `us20x20d` (port 8020, starts at login)
  - the launcher "US-20x20 Mixer" in the application menu
- **PIN:** asks for a PIN (4–12 digits) the first time.
- **Update:** running it again with a newer version replaces the program and restarts the service. State, scenes and PIN in `~/.config/us20x20` are kept.

Remove: `./install.sh --remove`

## Usage

- **On the computer:** launcher "US-20x20 Mixer" or http://localhost:8020/
- **On a tablet:** address and QR code are on the **Device** page under "Connect tablet".

```sh
systemctl --user status us20x20d        # is the service running?
journalctl --user -u us20x20d -f        # log
systemctl --user stop us20x20d          # stop, e.g. for the Tascam panel in a VM
```

- **The PIN protects against accidental access, not against attackers on the Wi-Fi.** Do not expose the service to the internet.
- **"Save to device" and an external clock** only take effect after a confirmation prompt.
