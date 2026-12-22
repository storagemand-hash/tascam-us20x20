# Tascam US-20x20 – Analyse-Setup mit Windows-10-VM

Ziel: Das Steuerprotokoll des Tascam US-20x20 komplett erfassen. Claude Code läuft **in** der Windows-VM, bedient das Settings Panel und schneidet den USB-Verkehr mit USBPcap mit. Die Init-Sequenz beim Booten wird zusätzlich auf dem Ubuntu-Host mit usbmon aufgezeichnet.

```
Ubuntu-Host (KVM/libvirt, usbmon, Samba-Freigabe)
 └── Windows-10-VM
      ├── Tascam-Treiber + Settings Panel
      ├── Wireshark + USBPcap
      ├── Python (Screenshots, Klicks)
      └── Claude Code (arbeitet in C:\tascam)
 Tascam US-20x20 ── USB-Passthrough ──► VM
```

**Grundregel:** Die Reihenfolge unten ist absichtlich so gewählt. Bitte keine Schritte vorziehen, vor allem den Tascam-Treiber nicht vor Windows Update.

---

## Teil A – Ubuntu-Host

### A1. Pakete und Rechte
```bash
sudo apt install qemu-kvm libvirt-daemon-system virt-manager wireshark samba
sudo usermod -aG libvirt,wireshark $USER        # danach ab- und wieder anmelden
```
sudo apt install -y qemu-system-x86 libvirt-daemon-system libvirt-clients bridge-utils virt-manager
Gruppe »wireshark« existiert nicht.




### A2. usbmon für Init-Mitschnitte
```bash
sudo modprobe usbmon
echo usbmon | sudo tee /etc/modules-load.d/usbmon.conf
echo 'SUBSYSTEM=="usbmon", GROUP="wireshark", MODE="0640"' | sudo tee /etc/udev/rules.d/99-usbmon.rules
sudo udevadm control --reload && sudo udevadm trigger
```
Die Bus-Nummer des Geräts findest du mit `lsusb | grep 0644` (TEAC). Dort steht die Zeile mit `Bus 00X`.

### A3. Ablageordner außerhalb der VM (wichtig!)
Mitschnitte und Ergebnisse dürfen **nicht** in der VM liegen. Ein Zurücksetzen auf einen Snapshot würde sie sonst löschen.
```bash
mkdir -p ~/tascam-data
sudo smbpasswd -a $USER
```
Am Ende von `/etc/samba/smb.conf` anhängen:
```
[tascam]
   path = /home/DEINNAME/tascam-data
   valid users = DEINNAME
   read only = no
   interfaces = virbr0
   bind interfaces only = yes
```
Danach `sudo systemctl restart smbd`. Durch `interfaces = virbr0` ist die Freigabe nur für VMs erreichbar und nicht im LAN.

### A4. Windows-10-ISO und virtio-Treiber besorgen
- Windows-10-ISO (22H2) von Microsoft; du brauchst eine gültige Lizenz.
- `virtio-win.iso` aus dem Fedora-Projekt (stable). Nur nötig, wenn du in A5 virtio verwendest.

### A5. VM anlegen (virt-manager)
1. Neue VM → Windows-10-ISO → Betriebssystem „Microsoft Windows 10“
2. 4 GB RAM, 2 vCPUs, 60 GB Disk
3. Haken bei **„Konfiguration vor der Installation anpassen“**, dann:
   - Übersicht: Chipsatz **Q35**, Firmware **BIOS**
   - CPU: **host-model** (damit die VM später auf einen anderen Rechner umziehen kann)
   - Disk: Bus **virtio** (oder SATA, wenn du dir die virtio-Treiber sparen willst)
   - Netzwerk: NAT (`default`), Modell **virtio** (oder e1000)
   - Zweites CD-Laufwerk mit `virtio-win.iso` hinzufügen
   - Controller USB: Modell **USB 3 (qemu-xhci)**
   - Hardware hinzufügen → Eingabe → **EvTouch USB Graphics Tablet** (falls nicht schon vorhanden)
   - **Das Tascam noch NICHT hinzufügen.** Das kommt erst in Schritt B8.
4. Installation starten.

---

## Teil B – In der Windows-VM (Reihenfolge einhalten)

### B1. Windows 10 installieren
- Bei virtio-Disk: Im Installer „Treiber laden“ → virtio-CD → `viostor\w10\amd64`
- **Lokales Konto** anlegen und kein Microsoft-Konto verwenden. Bei Netzwerkabfrage „Ich habe kein Internet“ wählen.

### B2. virtio-Gasttools
virtio-CD → `virtio-win-guest-tools.exe` installieren. Danach funktionieren Netzwerk und Bildschirmauflösung. Neustart.

### B3. Windows Update – einmal komplett
Einstellungen → Update → so lange installieren und neu starten, bis nichts mehr kommt. Danach Updates pausieren:
- Windows 10 Pro: `gpedit.msc` → Computerkonfiguration → Administrative Vorlagen → Windows-Komponenten → Windows Update → „Automatische Updates konfigurieren“ → **Deaktiviert**
- Windows 10 Home: Updates in den Einstellungen maximal pausieren

Damit ändert später kein Update den USB-Stack oder holt einen anderen Tascam-Treiber.

### B4. Anzeige und Energie (wichtig für die Bedienung durch Claude)
- Auflösung fest auf **1280×800** (oder 1280×1024), Skalierung **100 %**
- Energieoptionen: Bildschirm ausschalten **Nie**, Energiesparmodus **Nie**
- Bildschirmschoner aus, Sperrbildschirm nach Inaktivität aus
- Automatische Anmeldung des Benutzers einrichten (`netplwiz` → Haken bei „Benutzer müssen Benutzernamen und Kennwort eingeben“ entfernen)

Claude kann nur bedienen, was auf einem entsperrten, sichtbaren Desktop liegt.

### B5. Netzlaufwerk verbinden
Explorer → „Netzlaufwerk verbinden“ → Laufwerk **Z:** → `\\192.168.122.1\tascam` → „Verbindung bei Anmeldung wiederherstellen“ anhaken. Dabei die Samba-Zugangsdaten aus A3 verwenden.

### B6. Werkzeuge installieren
In dieser Reihenfolge, jeweils mit den Standardoptionen, wenn nichts anderes steht:

1. **Wireshark** (aktuelle Windows-Version, wireshark.org)
   - Im Installer **USBPcap** anhaken. Npcap ist nicht nötig.
   - Danach **Neustart** (USBPcap ist ein Filtertreiber).
2. **Git for Windows** (git-scm.com). Damit bekommt Claude Code eine Bash-Shell.
3. **Python 3** (python.org). Haken bei **„Add python.exe to PATH“**.
   Danach in PowerShell:
   ```powershell
   pip install pyautogui pillow pywinauto
   ```
   pyautogui ist für Screenshots und Klicks zuständig. pywinauto prüft, ob das Panel Standard-Bedienelemente hat.

### B7. Snapshot „basis“ (auf dem Host)
VM herunterfahren, dann:
```bash
virsh snapshot-create-as win10-tascam basis "Windows + Tools, ohne Tascam"
```

### B8. Tascam anschließen und Treiber installieren
1. Auf dem Host: In virt-manager → Hardware hinzufügen → USB-Host-Gerät → **TEAC/Tascam US-20x20**
2. VM starten. Das Gerät sollte im Geräte-Manager als unbekanntes Gerät auftauchen.
3. Tascam-Treiber + Settings Panel von tascam.eu installieren. **Notiere die Versionsnummer** in `Z:\versionen.txt`.
4. Falls der Installer ein Firmware-Update anbietet: **Erst einmal ablehnen** und mit Claude besprechen. Die Firmware-Version gehört zum Analyse-Stand.
5. Neustart, Settings Panel öffnen und prüfen, ob das Gerät erkannt wird.

### B9. Claude Code installieren
PowerShell (nicht als Administrator):
```powershell
irm https://claude.ai/install.ps1 | iex
```
Neues PowerShell-Fenster öffnen, dann:
```powershell
claude --version
mkdir C:\tascam
cd C:\tascam
claude
```
Beim ersten Start mit dem **Team-Konto** im Browser anmelden.

### B10. Projektregeln für Claude
Datei `C:\tascam\CLAUDE.md` mit diesem Inhalt anlegen:
```markdown
# Projekt: Tascam US-20x20 Protokollanalyse

- Ziel: komplette Steuerung des US-20x20 dokumentieren (Element → USB-Request → Werte)
- Ergebnisse und Mitschnitte immer nach Z:\ speichern, nie nur in C:\
- Pro Aktion genau ein Bedienelement ändern, jede Aktion mit Zeitstempel protokollieren
- VERBOTEN ohne ausdrückliche Freigabe: Firmware-Update, Werksreset,
  Treiber-Deinstallation, eigene USB-Requests an das Gerät senden,
  Windows-Einstellungen ändern
- Bei physischen Eingriffen (Gerät aus/ein, Taste am Gerät) den Nutzer fragen
```
Die Berechtigungen (was Claude ohne Nachfrage darf) legen wir beim ersten Start gemeinsam fest. Bis dahin fragt Claude Code vor jedem Befehl.

### B11. Snapshot „clean“ (auf dem Host)
VM herunterfahren:
```bash
virsh snapshot-create-as win10-tascam clean "Tascam-Treiber + Claude Code, Ausgangszustand"
```

---

## Teil C – Netzwerk einschränken (nach B11)

Claude Code braucht ausgehendes HTTPS zur API. Alles andere kann die VM nicht brauchen:
- Windows Update ist bereits deaktiviert (B3).
- Optional sperrst du auf dem Host für die VM alles außer DNS, HTTPS und Samba. Das besprechen wir, bevor es eingerichtet wird.

---

## Teil D – Init-Mitschnitt auf dem Host (bei Bedarf)

Der Start des Treibers lässt sich in der VM nicht vollständig erfassen. Dafür:
```bash
dumpcap -i usbmon<BUS> -w ~/tascam-data/init-$(date +%F-%H%M).pcapng
```
Dann die VM starten, bis das Settings Panel das Gerät zeigt, und mit Strg+C beenden. Die Datei landet automatisch in der Freigabe und ist für Claude in der VM unter Z:\ sichtbar.

---

## Checkliste

- [ ] A1–A3 Host vorbereitet, Freigabe erreichbar
- [ ] A5 VM mit Q35/BIOS/qemu-xhci/Tablet
- [ ] B1–B3 Windows installiert und aktualisiert, Updates aus
- [ ] B4 Auflösung fest, kein Standby, Autologin
- [ ] B5 Z: verbunden
- [ ] B6 Wireshark+USBPcap, Git, Python + Pakete
- [ ] B7 Snapshot „basis“
- [ ] B8 Tascam durchgereicht, Treiber installiert, Version notiert
- [ ] B9–B10 Claude Code angemeldet, CLAUDE.md angelegt
- [ ] B11 Snapshot „clean“
