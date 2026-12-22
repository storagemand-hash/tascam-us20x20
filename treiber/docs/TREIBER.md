# TASCAM US-20x20 unter Linux: Treiber-Patches bauen und laden

Diese Anleitung bringt das TASCAM US-20x20 auf einem Ubuntu-Rechner mit Secure Boot zuverlässig zum Laufen.
Dazu wird der Linux-Audiotreiber `snd-usb-audio` mit drei kleinen Änderungen gebaut, signiert und geladen.

Getestet am 19.12.2026:

| Komponente | Version |
|---|---|
| Rechner | ThinkPad T470s |
| System | Ubuntu, Kernel `7.0.0-48-generic` (gcc 15.2) |
| Secure Boot | an |
| Anschluss | USB 3.0, zusätzlich geprüft an USB 2.0 (über Hub, High Speed) |
| Gerät | USB-ID `0644:8053`, Mode-Taste auf „AUDIO I/F“ (nur in diesem Modus tauscht es Audio mit dem Computer aus) |

Der DSP-Mixer des Geräts (EQ, Kompressor, Routing) ist damit **nicht** steuerbar. Es geht nur um Audio-Ein- und -Ausgabe.

Dateien im Ordner `treiber/` des Repositorys:

| Datei | Inhalt |
|---|---|
| `README.md` | Kurzanleitung für die Nutzung |
| `einrichten.sh` | richtet alles auf einmal ein: Pakete, Secure-Boot-Schlüssel, Startmenü, Bauen und Laden (Abschnitte 2–4) |
| `treiber-laden.sh` | lädt den gepatchten Treiber vor der Nutzung, baut ihn nach einem Kernel-Update selbst neu (Abschnitt 4) |
| `treiber-entladen.sh` | zurück zum Ubuntu-Treiber (Abschnitt 4) |
| `bau/bauen.sh` | holt den Kernel-Quellcode aus dem Ubuntu-Paket `linux-source`, patcht, baut und signiert (Abschnitt 3) |
| `bau/mok-einrichten.sh` | Secure-Boot-Schlüssel anlegen und eintragen (Abschnitt 2.3) |
| `bau/patches/` | die beiden Treiber-Patches, **maßgebliche Fassung** |
| `desktop/`, `icons/` | Startmenü-Gruppe „TASCAM US-20x20“ mit „Treiber laden“ und „Treiber entladen“ |
| `tests/pw-test.sh`, `tests/jack-test.sh` | automatische Tests für PipeWire und JACK (Abschnitte 5.3/5.4) |
| `logs/` | entsteht beim Ausführen: Protokolle von Einrichten, Bauen, Laden, Entladen und Tests (nicht in git) |

Sollverhalten laut Handbuch und USB-Deskriptoren stehen in `../hintergrund/geraet/`.


---

## 1. Was ohne Patch nicht funktioniert

Der Standardtreiber erkennt das Gerät mit 20 Ein- und 20 Ausgängen (24 Bit, 44,1 bis 192 kHz). Zwei Dinge gehen aber schief:

1. **Hohe Sampleraten mit 20 Kanälen:** Das Gerät meldet, dass 20 Kanäle auch bei 176,4 und 192 kHz gehen. Tatsächlich schafft es dort nur 12 Kanäle.
   Mit 20 Kanälen ist die Wiedergabe gestört, und die Aufnahme bricht ab.
   Der Grund ist die Paketgröße: Pro 125 µs darf ein Audiopaket höchstens 1024 Bytes groß sein.
   20 Kanäle × 3 Bytes × 24 Samples bei 192 kHz wären 1440 Bytes.
2. **Aufnahme ohne Wiedergabe:** Das Gerät liefert nur Aufnahmedaten, solange gleichzeitig eine Wiedergabe läuft.
   Eine reine Aufnahme (`arecord`) bricht nach einigen Sekunden mit `Input/output error` ab.

Die Patches beheben beide Punkte. Dazu kommt eine allgemeine Korrektur im Treiber, ohne die eine Wiedergabe mit anderer Kanalzahl nicht zu einer laufenden Aufnahme dazukommen kann.

| Patch | Datei im Kernel | Wirkung |
|---|---|---|
| `0001-ALSA-usb-audio-TASCAM-US-20x20-quirks.diff` | `sound/usb/format.c` | 20 Kanäle nur bis 96 kHz anbieten, darüber automatisch 12 Kanäle |
| | `sound/usb/implicit.c` | Bei jeder Aufnahme läuft die Wiedergabe-Verbindung zum Gerät mit und sendet Stille |
| `0002-ALSA-usb-audio-restrict-channels-to-altset-of-shared-EP.diff` | `sound/usb/pcm.c` | Kommt eine Wiedergabe zu einer laufenden Aufnahme dazu (oder umgekehrt), bietet der Treiber nur noch die passende Kanalzahl an. So kann `plughw`/PipeWire umrechnen, statt abzubrechen. |

Die Patch-Dateien liegen im Projektordner unter `treiber/bau/patches/`. Ihr Inhalt steht zusätzlich im Anhang.

---

## Schnellweg: alles mit einem Skript

Die Abschnitte 2 bis 4 erledigt ein Skript, das man beliebig oft ausführen kann. Erledigte Schritte überspringt es:

```bash
bash treiber/einrichten.sh
```

1. Es installiert fehlende Pakete, fragt aber vorher.
2. Ist Secure Boot an und noch kein Schlüssel eingetragen, richtet es ihn ein (`treiber/mok-einrichten.sh`).
   Danach neu starten, im blauen MOK-Bildschirm bestätigen (Abschnitt 2.3) und `einrichten.sh` noch einmal ausführen.
3. Es legt die Startmenü-Gruppe **„TASCAM US-20x20“** an, mit den Einträgen „US-20x20: Treiber laden“ und „US-20x20: Treiber entladen“.
4. Es baut und lädt den Treiber.

Danach reicht vor jeder Nutzung der Startmenü-Eintrag „US-20x20: Treiber laden“ oder `bash treiber/treiber-laden.sh`.
Protokolle stehen in `treiber/logs/`.

Die folgenden Abschnitte beschreiben dieselben Schritte von Hand, zum Nachvollziehen oder bei Problemen.

---

## 2. Vorbereitung

### 2.1 Compiler-Version des Kernels ermitteln

```bash
cat /proc/version
```

In der Ausgabe steht die gcc-Version, mit der der Kernel gebaut wurde, z. B. `x86_64-linux-gnu-gcc (Ubuntu 15.2.0-…) 15.2.0`.
Genau diese Version muss installiert sein (hier `gcc-15`):

```bash
x86_64-linux-gnu-gcc-15 --version
```

### 2.2 Pakete installieren

```bash
KV=$(uname -r | cut -d- -f1)      # z. B. 7.0.0
sudo apt update
sudo apt install -y build-essential gcc-15 linux-headers-$(uname -r) linux-source-$KV mokutil shim-signed
```

Findet apt `linux-source-$KV` nicht, zeigt `apt search linux-source` den richtigen Paketnamen.

Gebaut wird aus dem Ubuntu-Quellcode, nicht aus dem Original-Linux. So passt das Modul genau zum laufenden Kernel.

### 2.3 Secure-Boot-Schlüssel (MOK) einrichten – einmalig

Bei aktivem Secure Boot lädt der Kernel nur signierte Module. Dafür braucht es einen eigenen Schlüssel (Machine Owner Key).
Das Skript `treiber/bau/mok-einrichten.sh` erledigt die folgenden Schritte. Es legt den Schlüssel bei Bedarf an und merkt ihn vor, danach Neustart und Bestätigung wie unten.
Nach dem Neustart das Skript noch einmal ausführen, es meldet dann „eingetragen“.

```bash
mokutil --sb-state                                        # "SecureBoot enabled"? Dann diesen Abschnitt ausführen
sudo update-secureboot-policy --new-key                   # legt /var/lib/shim-signed/mok/MOK.der und MOK.priv an
sudo ls -la /var/lib/shim-signed/mok/                     # beide Dateien müssen da sein
sudo mokutil --import /var/lib/shim-signed/mok/MOK.der    # fragt nach einem Einmal-Passwort
sudo reboot
```

Beim Neustart erscheint ein blauer Bildschirm (**MOK Manager**). Er wartet nur kurz, also gleich eine Taste drücken. Dann:
**Enroll MOK → Continue → Yes →** Passwort eingeben **→ Reboot**.

Nach dem Neustart prüfen:

```bash
sudo mokutil --test-key /var/lib/shim-signed/mok/MOK.der  # erwartet: "is already enrolled"
```

Hinweise:

- `update-secureboot-policy --enroll-key` ist hier ungeeignet. Ohne installierte DKMS-Module tut es nichts.
- Mit diesem Schlüssel signierte Module lädt der Kernel ohne Rückfrage. `MOK.priv` gehört nur root und darf den Rechner nicht verlassen.

---

## 3. Treiber bauen

**Mit Skript:** `bash treiber/bau/bauen.sh` führt alle Schritte dieses Abschnitts aus. Es packt die Quelle frisch aus,
wendet die Patches aus `treiber/bau/patches/` an, baut und signiert. Das Protokoll steht in `treiber/logs/bauen.log`. Vorher prüft es, ob Header und Ubuntu-Quellpaket
zum laufenden Kernel passen. Normalerweise muss man es nicht selbst aufrufen, `treiber-laden.sh` tut das bei Bedarf.

### 3.1 Quellcode auspacken und Patches anwenden

```bash
KV=$(uname -r | cut -d- -f1)
mkdir -p ~/us20x20-build && cd ~/us20x20-build
tar xjf /usr/src/linux-source-$KV/linux-source-$KV.tar.bz2 --wildcards '*/sound/usb/*'
cd linux-source-$KV

P=treiber/bau/patches     # Ordner mit den beiden .diff-Dateien
patch -p1 < $P/0001-ALSA-usb-audio-TASCAM-US-20x20-quirks.diff
patch -p1 < $P/0002-ALSA-usb-audio-restrict-channels-to-altset-of-shared-EP.diff
```

`patch` muss drei Dateien melden: `format.c`, `implicit.c` und `pcm.c`.

- Meldungen wie „offset“ oder „fuzz“ sind unkritisch.
- „FAILED“ bedeutet, dass der Ubuntu-Quellcode an dieser Stelle abweicht. Dann muss der Patch angepasst werden.

### 3.2 Bauen

```bash
cd ~/us20x20-build/linux-source-$KV
make -C /lib/modules/$(uname -r)/build M=$PWD/sound/usb modules -j$(nproc)
ls -la sound/usb/snd-usb-audio.ko sound/usb/snd-usbmidi-lib.ko
```

Meldungen wie „Skipping BTF generation … unavailability of vmlinux“ sind harmlos.
Es entstehen auch Module für andere USB-Audiogeräte. Gebraucht werden nur die beiden oben gelisteten.

### 3.3 Signieren

Nach jedem Build wiederholen:

```bash
for k in sound/usb/snd-usb-audio.ko sound/usb/snd-usbmidi-lib.ko; do
  sudo /usr/src/linux-headers-$(uname -r)/scripts/sign-file sha512 \
       /var/lib/shim-signed/mok/MOK.priv /var/lib/shim-signed/mok/MOK.der $k
done
modinfo -F signer sound/usb/snd-usb-audio.ko    # erwartet: "<Rechnername> Secure Boot Module Signature key"
```

---

## 4. Treiber laden

Der Tausch gilt bis zum nächsten Neustart. Danach läuft wieder der normale Treiber.

```bash
cd ~/us20x20-build/linux-source-$KV

# PipeWire hält die Soundkarte offen, deshalb anhalten
systemctl --user stop pipewire.socket pipewire-pulse.socket pipewire pipewire-pulse wireplumber

# Normalen Treiber entladen
sudo modprobe -r snd_usb_audio
lsmod | grep snd_usb                          # muss leer sein

# Abhängigkeiten laden (außer snd-usbmidi-lib, das kommt aus dem eigenen Build)
for m in $(modinfo -F depends sound/usb/snd-usb-audio.ko sound/usb/snd-usbmidi-lib.ko | tr ',' ' '); do
  case $m in snd-usbmidi-lib|snd_usbmidi_lib) ;; *) sudo modprobe $m ;; esac
done

# Eigene Module laden
sudo insmod sound/usb/snd-usbmidi-lib.ko
sudo insmod sound/usb/snd-usb-audio.ko

# PipeWire wieder starten
systemctl --user start pipewire.socket pipewire-pulse.socket wireplumber
```

„Key was rejected by service“ beim `insmod` heißt: Die Signatur wird nicht akzeptiert. Dann Abschnitt 2.3 und 3.3 prüfen.

**Kurzweg vor der Nutzung:** Der Startmenü-Eintrag **„US-20x20: Treiber laden“** oder das Skript `treiber/treiber-laden.sh` erledigt alle Schritte dieses Abschnitts.
Das Protokoll steht in `treiber/logs/treiber.log`.

```bash
bash treiber/treiber-laden.sh       # -f: auch neu laden, wenn schon geladen; -b: neu bauen erzwingen
```

- Passt kein Build zum laufenden Kernel (erster Start oder **nach einem Kernel-Update**), ruft es zuerst `bauen.sh` auf (1–2 Minuten, sudo zum Signieren).
- Danach kontrolliert es, ob der Quirk wirkt und PipeWire das Gerät sieht.
- Welcher Treiber läuft, erkennt es an `/sys/module/snd_usb_audio/srcversion`. Ein anderer selbst gebauter Treiber, z. B. der für das
  Eleven Rack aus dem Nachbarprojekt, wird also korrekt ersetzt und nicht für den eigenen gehalten.

**Nur ein Gerät zur Zeit:** Das Eleven Rack hat einen eigenen, getrennten Treiber-Build (Projekt `eleven-rack/`, dort `treiber-laden.sh`).
Es gibt aber nur ein `snd-usb-audio`. Geladen ist also immer nur einer der beiden, und man lädt vor der Nutzung den passenden.

### Zurück zum normalen Treiber

Startmenü-Eintrag **„US-20x20: Treiber entladen“** oder:

```bash
bash treiber/treiber-entladen.sh
```

Von Hand: `sudo rmmod snd_usb_audio snd_usbmidi_lib && sudo modprobe snd_usb_audio` (PipeWire vorher anhalten). Ein Neustart erledigt das ebenfalls.

---

## 5. Prüfen

### 5.1 Läuft der eigene Treiber?

```bash
cat /sys/module/snd_usb_audio/taint             # "O" = selbst gebautes, signiertes Modul
cat /proc/asound/cards                          # US20x20 als Karte, hier Nr. 1
grep -A8 "Altset 1" /proc/asound/card1/stream0 | grep Rates
```

Erwartet ist zweimal `Rates: 44100, 48000, 88200, 96000`, ohne 176400 und 192000.

### 5.2 Funktionstests

Vorher muss an der Mode-Taste **AUDIO I/F** leuchten. In MIC PRE und MIXER ist die Aufnahme exakt still, und die Wiedergabe kommt nicht an (Sollverhalten).

Die Kartennummer `1` gegebenenfalls anpassen.
Brechen Befehle mit „Device or resource busy“ ab, PipeWire vorher anhalten (siehe Abschnitt 4).

```bash
# Nur Aufnahme, ohne laufende Wiedergabe (war vorher "Input/output error")
arecord -D hw:1 -c 20 -r 48000  -f S24_3LE -d 5 a48.wav
arecord -D hw:1 -c 20 -r 96000  -f S24_3LE -d 5 a96.wav
arecord -D hw:1 -c 12 -r 192000 -f S24_3LE -d 5 a192.wav

# 20 Kanäle bei 192 kHz werden jetzt auf 96 kHz zurückgestuft (Warnung "rate is not accurate")
arecord -D hw:1 -c 20 -r 192000 -f S24_3LE -d 1 x.wav

# Wiedergabe: Rauschen auf Ausgang 1 bzw. 2 (an PHONES 1 hörbar; Lautstärke vorher runter!)
speaker-test -D hw:1 -c 20 -r 48000  -F S24_3LE -t pink -l 1 -s 1
speaker-test -D hw:1 -c 12 -r 192000 -F S24_3LE -t pink -l 1 -s 2

# Aufnahme läuft, Stereo-Wiedergabe mit anderer Rate kommt dazu (war vorher "Unable to install hw params")
arecord -D hw:1 -c 20 -r 48000 -f S24_3LE -d 8 b.wav &
sleep 2; speaker-test -D plughw:1 -c 2 -r 44100 -t pink -l 1 -s 1; wait
```

Ergebnis am Testrechner: Alle Befehle laufen durch.
Die Aufnahmen haben die volle Länge, und Eingang 1 enthält das angeschlossene Signal.
Die Kanäle 11 bis 20 sind bei 20 Kanälen still, solange an ADAT bzw. S/PDIF nichts angeschlossen ist.

### 5.3 Betrieb mit PipeWire

Mit seinem Standardprofil „Mehrkanal-Duplex“ öffnet PipeWire nur **12** der 20 Kanäle. Für alle 20 Kanäle das Profil **„Pro Audio“** wählen.
Das geht in den Toneinstellungen, in `pavucontrol` unter „Konfiguration“ oder im Terminal:

```bash
pactl set-card-profile alsa_card.usb-TASCAM_US-20x20_no_serial_number-00 pro-audio
pactl list short sinks   | grep US-20x20      # ...pro-output-0
pactl list short sources | grep US-20x20      # ...pro-input-0
```

WirePlumber merkt sich die Wahl in `~/.local/state/wireplumber/default-profile`. Prüfen:

```bash
grep US-20x20 ~/.local/state/wireplumber/default-profile    # erwartet: …US-20x20_no_serial_number-00=pro-audio
```

Ob die Wahl einen Neustart samt Neuladen des Treibers übersteht, ist noch nicht bestätigt. Nach dem Neustart mit
`pactl list cards | grep -A40 US-20x20 | grep -i "aktives profil"` kontrollieren.

Ergebnis am Testrechner mit PipeWire 1.6.2 und Profil „Pro Audio“:

- Ein- und Ausgang laufen mit 20 Kanälen, 24 Bit, 48 kHz.
- Wiedergabe, Aufnahme und beide gleichzeitig laufen ohne Fehler, auch wenn die eine Richtung zur bereits laufenden anderen dazukommt.
- Der Fehlerzähler in `pw-top` (Spalte ERR) bleibt bei 0.
- Das Signal an Eingang 1 kommt auf Kanal 1 (`aux0`) an.

Das automatische Testskript `treiber/tests/pw-test.sh` (auf dem Host als normaler Benutzer starten) prüft das alles:

```bash
bash treiber/tests/pw-test.sh pro-audio     # Protokoll: treiber/logs/pw-test.log
```

### 5.4 Betrieb mit JACK

Für niedrige Latenz braucht JACK Echtzeit-Rechte, einmalig einzurichten:

```bash
sudo apt install jackd2 jack-example-tools pipewire-jack
cat /etc/security/limits.d/audio.conf        # muss "@audio - rtprio 95" und "@audio - memlock unlimited" enthalten,
                                             # sonst: sudo dpkg-reconfigure -p high jackd2
groups | grep -w audio || sudo usermod -aG audio $USER     # danach ab- und wieder anmelden
ulimit -r -l                                 # erwartet: 95 und unlimited
```

**Echtes jackd direkt am Gerät** (PipeWire vorher anhalten, siehe Abschnitt 4):

```bash
jackd -R -d alsa -d hw:US20x20 -r 48000 -p 128 -n 2 -i 20 -o 20
```

**JACK über PipeWire:** Programme mit `pw-jack` starten, z. B. `pw-jack ardour`. Profil „Pro Audio“ wählen (5.3).
Der Puffer lässt sich mit `pw-metadata -n settings 0 clock.force-quantum 128` festlegen, mit `0` wieder freigeben.
Unter PipeWire verbinden sich JACK-Programme zunächst mit dem Standard-Ausgang. Deshalb Ein- und Ausgänge des US-20x20 im Programm oder mit `qpwgraph` verbinden.

Ergebnis am Testrechner (48 kHz, 20 Ein- und 20 Ausgänge, Last: Sinus auf Ausgang 1/2 und Aufnahme von Eingang 1/2):

| Variante | Puffer | Aussetzer |
|---|---|---|
| jackd direkt | 256 / 128 / 64 Samples (10,7 / 5,3 / 2,7 ms) | 0 / 0 / 0 |
| pw-jack | 128 Samples | Dauerbetrieb 30 s: 0, beim Start höchstens 1 |

Das automatische Testskript `treiber/tests/jack-test.sh` prüft das alles (`… jack-test.sh B` testet nur die Variante über PipeWire).

---

## 6. Bekannte Einschränkungen

- **Eine Samplerate für alles:** Das Gerät hat nur einen Takt. Laufen Aufnahme und Wiedergabe gleichzeitig, müssen sie dieselbe Samplerate, Puffergröße und Kanal-Variante (20 oder 12) verwenden.
  Mit `hw:` gibt es sonst eine Fehlermeldung. `plughw:` und PipeWire rechnen automatisch um.
- **Gelegentliche Underruns beim Zuschalten:** Kommt eine Wiedergabe zu einer schon laufenden Aufnahme dazu, meldete die Wiedergabe in der ersten Testserie nach dem Laden des Treibers manchmal 1 bis 3 Underruns.
  In allen späteren Serien kam das nicht mehr vor (19 von 19 Läufen sauber). Die Aufnahme lief immer ohne Lücke weiter.
  Die Ursache ist noch ungeklärt. Unter PipeWire trat das im Test nicht auf.
- **Mode-Taste:** Nur im Modus **AUDIO I/F** tauscht das Gerät Audio mit dem Computer aus.
  In MIC PRE und MIXER laufen die USB-Streams fehlerfrei weiter, sind aber stumm (Aufnahme exakt 0, Wiedergabe unhörbar). Das ist Sollverhalten laut Handbuch, siehe `hintergrund/geraet/geraeteinfo.md`.
- **Kein Direct Monitoring ohne Windows/Mac:** Routing, DSP-Mixer und Clock-Quelle stellt man nur mit dem Settings Panel des Herstellers ein und speichert sie im Gerät.
  Unter Linux gilt der zuletzt gespeicherte Stand. Ab Werk geht Wiedergabe 1–10 auf LINE OUT 1–10, und die Mixer-Fader stehen auf −∞.
- **PipeWire-Standardprofil:** Bei „Mehrkanal-Duplex“ nur 12 Kanäle, siehe 5.3.
- **pw-jack:** Beim Start entsteht gelegentlich 1 Aussetzer auf dem Eingang, im Dauerbetrieb keiner.
- **Nicht getestet:** PipeWire und JACK mit anderen Sampleraten als 48 kHz.
- **DSP-Mixer:** Ohne Steuerung. Linux zeigt keine Regler (`amixer -c 1 contents` bleibt leer).
- **Nicht dauerhaft:** Das Modul ist nicht installiert und muss vor der Nutzung geladen werden (Abschnitt 4). Nach einem Kernel-Update
  baut `treiber-laden.sh` es automatisch neu. Das Ubuntu-Quellpaket muss dafür zur neuen Kernel-Version passen
  (`sudo apt install --only-upgrade linux-source-7.0.0`, das Skript sagt es). Bei einer neuen Kernel-Hauptversion können die Patches Anpassung brauchen.
- **Ein Gerät zur Zeit:** Mit dem Eleven-Rack-Treiber geladen läuft das US-20x20 ohne seine Korrekturen und umgekehrt (Abschnitt 4).

---

## Anhang: Patch-Inhalte

Zum Nachvollziehen. Zum Anwenden besser die Originaldateien aus `treiber/bau/patches/` verwenden.
Beim Kopieren aus dem Browser gehen Tabulatoren verloren. Dann `patch -p1 -l` verwenden, `-l` ignoriert Leerraum.

### 0001-ALSA-usb-audio-TASCAM-US-20x20-quirks.diff

```diff
diff --git a/sound/usb/format.c b/sound/usb/format.c
--- a/sound/usb/format.c
+++ b/sound/usb/format.c
@@ -304,6 +304,23 @@ static bool s1810c_valid_sample_rate(struct audioformat *fp,
 	return false;
 }
 
+/*
+ * TASCAM US-20x20 offers two altsettings on both streaming interfaces:
+ * altset 1 with 20 channels and altset 2 with 12 channels, and reports
+ * 44.1 to 192 kHz for both. With 20 channels the device only works up
+ * to 96 kHz: at 176.4/192 kHz playback is distorted and capture stalls.
+ * This matches the endpoint size: wMaxPacketSize is 1024 bytes per
+ * microframe, but 20 ch x 3 bytes x 24 frames at 192 kHz needs 1440.
+ * Hide the high rates on altset 1 so that they end up on altset 2.
+ */
+static bool us20x20_valid_sample_rate(struct audioformat *fp,
+				      unsigned int rate)
+{
+	if (fp->altsetting == 1)
+		return rate <= 96000;
+	return true;
+}
+
 /*
  * Focusrite devices use rate pairs: 44100/48000, 88200/96000, and
  * 176400/192000. Return true if rate is in the pair for max_rate.
@@ -456,6 +473,11 @@ static int parse_uac2_sample_rate_range(struct snd_usb_audio *chip,
 			    !s1810c_valid_sample_rate(fp, rate))
 				goto skip_rate;
 
+			/* Filter out invalid rates on TASCAM US-20x20 */
+			if (chip->usb_id == USB_ID(0x0644, 0x8053) &&
+			    !us20x20_valid_sample_rate(fp, rate))
+				goto skip_rate;
+
 			/* Filter out invalid rates on Focusrite devices */
 			if (USB_ID_VENDOR(chip->usb_id) == 0x1235 &&
 			    !focusrite_valid_sample_rate(chip, fp, rate))
diff --git a/sound/usb/implicit.c b/sound/usb/implicit.c
--- a/sound/usb/implicit.c
+++ b/sound/usb/implicit.c
@@ -199,6 +199,31 @@ static int add_roland_capture_quirk(struct snd_usb_audio *chip,
 				       alts->desc.bInterfaceNumber, alts);
 }
 
+/*
+ * TASCAM US-20x20: the device delivers capture data only while the
+ * playback endpoint is streaming. Like for Roland/BOSS, tie the capture
+ * stream to the playback data EP on the next interface (same altset,
+ * i.e. same channel count), so that it always runs in full-duplex and
+ * silence is sent when nothing is played.
+ */
+static int add_us20x20_capture_quirk(struct snd_usb_audio *chip,
+				     struct audioformat *fmt,
+				     struct usb_host_interface *alts)
+{
+	struct usb_endpoint_descriptor *epd;
+
+	alts = snd_usb_get_host_interface(chip,
+					  alts->desc.bInterfaceNumber + 1,
+					  alts->desc.bAlternateSetting);
+	if (!alts || alts->desc.bNumEndpoints < 1)
+		return 0;
+	epd = get_endpoint(alts, 0);
+	if (!usb_endpoint_is_isoc_out(epd))
+		return 0;
+	return add_implicit_fb_sync_ep(chip, fmt, epd->bEndpointAddress, 0,
+				       alts->desc.bInterfaceNumber, alts);
+}
+
 /* Playback and capture EPs on Pioneer devices share the same iface/altset
  * for the implicit feedback operation
  */
@@ -375,6 +400,12 @@ static int audioformat_capture_quirk(struct snd_usb_audio *chip,
 			return 1;
 	}
 
+	/* TASCAM US-20x20 captures only while playback is running */
+	if (chip->usb_id == USB_ID(0x0644, 0x8053)) {
+		if (add_us20x20_capture_quirk(chip, fmt, alts) > 0)
+			return 1;
+	}
+
 	if (is_pioneer_implicit_fb(chip, alts))
 		return 1; /* skip the quirk, also don't handle generic sync EP */
 	return 0;
```

### 0002-ALSA-usb-audio-restrict-channels-to-altset-of-shared-EP.diff

```diff
diff --git a/sound/usb/pcm.c b/sound/usb/pcm.c
--- a/sound/usb/pcm.c
+++ b/sound/usb/pcm.c
@@ -911,6 +911,8 @@ static int hw_rule_channels(struct snd_pcm_hw_params *params,
 			    struct snd_pcm_hw_rule *rule)
 {
 	struct snd_usb_substream *subs = rule->private;
+	struct snd_usb_audio *chip = subs->stream->chip;
+	const struct snd_usb_endpoint *ep;
 	const struct audioformat *fp;
 	struct snd_interval *it = hw_param_interval(params, SNDRV_PCM_HW_PARAM_CHANNELS);
 	unsigned int rmin, rmax;
@@ -921,6 +923,30 @@ static int hw_rule_channels(struct snd_pcm_hw_params *params,
 	list_for_each_entry(fp, &subs->fmt_list, list) {
 		if (!hw_check_valid_format(subs, params, fp))
 			continue;
+
+		/*
+		 * If the data or the implicit fb sync EP is already in use by
+		 * another stream, only the audioformat (altset) it was set up
+		 * for can be opened; snd_usb_endpoint_open() would reject the
+		 * others later.
+		 */
+		ep = get_endpoint_in_use(chip, fp->endpoint,
+					 subs->data_endpoint);
+		if (ep && ep->cur_audiofmt != fp) {
+			hwc_debug("skip altset %d: ep#%x in use\n",
+				  fp->altsetting, fp->endpoint);
+			continue;
+		}
+		if (fp->implicit_fb) {
+			ep = get_endpoint_in_use(chip, fp->sync_ep,
+						 subs->sync_endpoint);
+			if (ep && (ep->iface != fp->sync_iface ||
+				   ep->altsetting != fp->sync_altsetting)) {
+				hwc_debug("skip altset %d: sync_ep#%x in use\n",
+					  fp->altsetting, fp->sync_ep);
+				continue;
+			}
+		}
 		rmin = min(rmin, fp->channels);
 		rmax = max(rmax, fp->channels);
 	}
```
