# US-20x20 Mixer – Installation

Dieser Ordner enthält alles, was zum Betrieb nötig ist: den Dienst `us20x20d` (Python), die Web-Oberfläche, die Dienst- und Starter-Dateien und die udev-Regel.

## Voraussetzungen

Linux mit systemd, Python ab 3.11, ein TASCAM US-20x20 am USB. Einmalig mit sudo (die Befehle zeigt auch `./install.sh --system`):

```sh
sudo apt install python3-usb python3-websockets qrencode
sudo cp contrib/70-us20x20.rules /etc/udev/rules.d/
sudo udevadm control --reload && sudo udevadm trigger
```

Danach das Gerät einmal ab- und wieder anstecken.

## Installieren und aktualisieren

```sh
./install.sh
```

- **Kopiert das Programm** nach `~/.local/share/us20x20-mixer`. Der Dienst läuft von dort, nicht aus diesem Ordner.
- **Richtet ein:**
  - den User-Dienst `us20x20d` (Port 8020, startet mit der Anmeldung)
  - den Starter „US-20x20 Mixer“ im Anwendungsmenü
- **PIN:** fragt beim ersten Mal nach einer PIN (4–12 Ziffern).
- **Aktualisieren:** Ein erneuter Aufruf mit einer neueren Fassung ersetzt das Programm und startet den Dienst neu. Zustand, Szenen und PIN in `~/.config/us20x20` bleiben.

Entfernen: `./install.sh --entfernen`

## Benutzen

- **Am Rechner:** Starter „US-20x20 Mixer“ oder http://localhost:8020/
- **Am Tablet:** Adresse und QR-Code stehen auf der Seite **Gerät** unter „Tablet verbinden“.

```sh
systemctl --user status us20x20d        # läuft der Dienst?
journalctl --user -u us20x20d -f        # Protokoll
systemctl --user stop us20x20d          # anhalten, z. B. für das Tascam-Panel in einer VM
```

- **Die PIN schützt vor versehentlichem Zugriff, nicht vor Angreifern im WLAN.** Den Dienst nicht ins Internet stellen.
- **„Im Gerät speichern“ und eine externe Clock** schalten erst nach einer Rückfrage.
