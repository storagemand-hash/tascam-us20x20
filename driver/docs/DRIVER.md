# TASCAM US-20x20 on Linux: building and loading the driver patches

This guide gets the TASCAM US-20x20 running reliably on an Ubuntu machine with Secure Boot.
To do this, the Linux audio driver `snd-usb-audio` is built with three small changes, signed and loaded.

Tested on 2026-12-19:

| Component | Version |
|---|---|
| Computer | ThinkPad T470s |
| System | Ubuntu, kernel `7.0.0-48-generic` (gcc 15.2) |
| Secure Boot | on |
| Connection | USB 3.0, additionally checked on USB 2.0 (via hub, High Speed) |
| Device | USB ID `0644:8053`, MODE button set to "AUDIO I/F" (only in this mode does it exchange audio with the computer) |

This does **not** make the device's DSP mixer (EQ, compressor, routing) controllable. It is only about audio input and output; MIDI works without a patch (section 5.5).

Files in the `driver/` folder of the repository:

| File | Content |
|---|---|
| `README.md` | short guide for everyday use |
| `setup.sh` | sets up everything at once: packages, Secure Boot key, application menu, build and load (sections 2–4) |
| `load-driver.sh` | loads the patched driver before use, rebuilds it by itself after a kernel update (section 4) |
| `unload-driver.sh` | back to the Ubuntu driver (section 4) |
| `build/build.sh` | gets the kernel source from the Ubuntu package `linux-source`, patches, builds and signs (section 3) |
| `build/setup-mok.sh` | creates and enrolls the Secure Boot key (section 2.3) |
| `build/patches/` | the two driver patches, **authoritative version** |
| `desktop/`, `icons/` | application menu group "TASCAM US-20x20" with "Load driver" and "Unload driver" |
| `tests/pw-test.sh`, `tests/jack-test.sh`, `tests/midi-test.sh` | automatic tests for PipeWire, JACK and MIDI (sections 5.3–5.5) |
| `logs/` | created when running: logs of setup, build, load, unload and tests (not in git) |

The expected behavior according to the manual and the USB descriptors is in `../background/device/`.


---

## 1. What does not work without the patch

The standard driver detects the device with 20 inputs and 20 outputs (24 bit, 44.1 to 192 kHz). But two things go wrong:

1. **High sample rates with 20 channels:** The device reports that 20 channels also work at 176.4 and 192 kHz. In fact it only manages 12 channels there.
   With 20 channels, playback is distorted and capture stalls.
   The reason is the packet size: per 125 µs an audio packet may be at most 1024 bytes.
   20 channels × 3 bytes × 24 samples at 192 kHz would be 1440 bytes.
2. **Capture without playback:** The device only delivers capture data while playback is running at the same time.
   A capture on its own (`arecord`) aborts after a few seconds with `Input/output error`.

The patches fix both points. In addition there is a general fix in the driver; without it, a playback with a different channel count cannot join a running capture.

| Patch | File in the kernel | Effect |
|---|---|---|
| `0001-ALSA-usb-audio-TASCAM-US-20x20-quirks.diff` | `sound/usb/format.c` | offer 20 channels only up to 96 kHz, above that automatically 12 channels |
| | `sound/usb/implicit.c` | with every capture, the playback connection to the device runs along and sends silence |
| `0002-ALSA-usb-audio-restrict-channels-to-altset-of-shared-EP.diff` | `sound/usb/pcm.c` | When a playback joins a running capture (or vice versa), the driver only offers the matching channel count. This lets `plughw`/PipeWire convert instead of aborting. |

The patch files are in the project folder under `driver/build/patches/`. Their content is also listed in the appendix.

---

## Quick way: everything with one script

Sections 2 to 4 are handled by a script that can be run as often as you like. It skips steps that are already done:

```bash
bash driver/setup.sh
```

1. It installs missing packages, but asks first.
2. If Secure Boot is on and no key is enrolled yet, it sets one up (`driver/build/setup-mok.sh`).
   Then reboot, confirm in the blue MOK screen (section 2.3) and run `setup.sh` once more.
3. It creates the application menu group **"TASCAM US-20x20"** with the entries "US-20x20: Load driver" and "US-20x20: Unload driver".
4. It builds and loads the driver.

After that, before each use, the application menu entry "US-20x20: Load driver" or `bash driver/load-driver.sh` is enough.
Logs are in `driver/logs/`.

The following sections describe the same steps by hand, to follow along or when there are problems.

---

## 2. Preparation

### 2.1 Find the kernel's compiler version

```bash
cat /proc/version
```

The output shows the gcc version the kernel was built with, e.g. `x86_64-linux-gnu-gcc (Ubuntu 15.2.0-…) 15.2.0`.
Exactly this version must be installed (here `gcc-15`):

```bash
x86_64-linux-gnu-gcc-15 --version
```

### 2.2 Install packages

```bash
KV=$(uname -r | cut -d- -f1)      # e.g. 7.0.0
sudo apt update
SRC=$(dpkg-query -W -f='${Version}' linux-image-$(uname -r))   # e.g. 7.0.0-48.48
sudo apt install -y --allow-downgrades build-essential gcc-15 linux-headers-$(uname -r) linux-source-$KV=$SRC mokutil shim-signed
```

`linux-source-$KV` is one package for all builds of a kernel version: without `=$SRC` apt installs the newest,
which can be newer than the running kernel, and `build.sh` then refuses to build. `setup.sh` pins the version itself.
If apt does not find `linux-source-$KV`, `apt search linux-source` shows the right package name.

The build uses the Ubuntu source code, not upstream Linux. That way the module matches the running kernel exactly.

### 2.3 Set up the Secure Boot key (MOK) – once

With Secure Boot active, the kernel only loads signed modules. This requires a key of your own (Machine Owner Key).
The script `driver/build/setup-mok.sh` does the following steps. It creates the key if needed and queues it for enrollment, then reboot and confirm as below.
After the reboot, run the script once more; it then reports "enrolled".

```bash
mokutil --sb-state                                        # "SecureBoot enabled"? Then do this section
sudo update-secureboot-policy --new-key                   # creates /var/lib/shim-signed/mok/MOK.der and MOK.priv
sudo ls -la /var/lib/shim-signed/mok/                     # both files must be there
sudo mokutil --import /var/lib/shim-signed/mok/MOK.der    # asks for a one-time password
sudo reboot
```

During the reboot a blue screen appears (**MOK Manager**). It waits only briefly, so press a key right away. Then:
**Enroll MOK → Continue → Yes →** enter the password **→ Reboot**.

After the reboot, check:

```bash
sudo mokutil --test-key /var/lib/shim-signed/mok/MOK.der  # expected: "is already enrolled"
```

Notes:

- `update-secureboot-policy --enroll-key` is not suitable here. Without installed DKMS modules it does nothing.
- The kernel loads modules signed with this key without asking. `MOK.priv` belongs to root only and must not leave the machine.

---

## 3. Build the driver

**With the script:** `bash driver/build/build.sh` performs all steps of this section. It unpacks the source fresh,
applies the patches from `driver/build/patches/`, builds and signs. The log is in `driver/logs/build.log`. Beforehand it checks whether the headers and the Ubuntu source package
match the running kernel. Normally you do not need to call it yourself; `load-driver.sh` does that when needed.

### 3.1 Unpack the source and apply the patches

```bash
KV=$(uname -r | cut -d- -f1)
mkdir -p ~/us20x20-build && cd ~/us20x20-build
tar xjf /usr/src/linux-source-$KV/linux-source-$KV.tar.bz2 --wildcards '*/sound/usb/*'
cd linux-source-$KV

P=driver/build/patches     # folder with the two .diff files
patch -p1 < $P/0001-ALSA-usb-audio-TASCAM-US-20x20-quirks.diff
patch -p1 < $P/0002-ALSA-usb-audio-restrict-channels-to-altset-of-shared-EP.diff
```

`patch` must report three files: `format.c`, `implicit.c` and `pcm.c`.

- Messages like "offset" or "fuzz" are harmless.
- "FAILED" means that the Ubuntu source differs at this point. Then the patch has to be adapted.

### 3.2 Build

```bash
cd ~/us20x20-build/linux-source-$KV
make -C /lib/modules/$(uname -r)/build M=$PWD/sound/usb modules -j$(nproc)
ls -la sound/usb/snd-usb-audio.ko sound/usb/snd-usbmidi-lib.ko
```

Messages like "Skipping BTF generation … unavailability of vmlinux" are harmless.
Modules for other USB audio devices are built as well. Only the two listed above are needed.

### 3.3 Sign

Repeat after every build:

```bash
for k in sound/usb/snd-usb-audio.ko sound/usb/snd-usbmidi-lib.ko; do
  sudo /usr/src/linux-headers-$(uname -r)/scripts/sign-file sha512 \
       /var/lib/shim-signed/mok/MOK.priv /var/lib/shim-signed/mok/MOK.der $k
done
modinfo -F signer sound/usb/snd-usb-audio.ko    # expected: "<hostname> Secure Boot Module Signature key"
```

---

## 4. Load the driver

The swap lasts until the next reboot. After that the normal driver runs again.

```bash
cd ~/us20x20-build/linux-source-$KV

# PipeWire keeps the sound card open, so stop it
systemctl --user stop pipewire.socket pipewire-pulse.socket pipewire pipewire-pulse wireplumber

# Unload the normal driver
sudo modprobe -r snd_usb_audio
lsmod | grep snd_usb                          # must be empty

# Load dependencies (except snd-usbmidi-lib, which comes from our own build)
for m in $(modinfo -F depends sound/usb/snd-usb-audio.ko sound/usb/snd-usbmidi-lib.ko | tr ',' ' '); do
  case $m in snd-usbmidi-lib|snd_usbmidi_lib) ;; *) sudo modprobe $m ;; esac
done

# Load our own modules
sudo insmod sound/usb/snd-usbmidi-lib.ko
sudo insmod sound/usb/snd-usb-audio.ko

# Start PipeWire again
systemctl --user start pipewire.socket pipewire-pulse.socket wireplumber
```

"Key was rejected by service" on `insmod` means: the signature is not accepted. Then check sections 2.3 and 3.3.

**Short way before use:** The application menu entry **"US-20x20: Load driver"** or the script `driver/load-driver.sh` performs all steps of this section.
The log is in `driver/logs/driver.log`.

```bash
bash driver/load-driver.sh       # -f: reload even if already loaded; -b: force rebuild
```

- If no build matches the running kernel (first start or **after a kernel update**), it first calls `build.sh` (1–2 minutes, sudo for signing).
- Afterwards it checks whether the quirk is active and PipeWire sees the device.
- It recognizes which driver is running by `/sys/module/snd_usb_audio/srcversion`. Another self-built driver, e.g. the one for the
  Eleven Rack from the neighboring project, is therefore replaced correctly and not mistaken for this one.

**Only one device at a time:** The Eleven Rack has its own, separate driver build (project `eleven-rack/`, there `load-driver.sh`).
But there is only one `snd-usb-audio`. So only one of the two is loaded at any time, and you load the matching one before use.

### Back to the normal driver

Application menu entry **"US-20x20: Unload driver"** or:

```bash
bash driver/unload-driver.sh
```

By hand: `sudo rmmod snd_usb_audio snd_usbmidi_lib && sudo modprobe snd_usb_audio` (stop PipeWire first). A reboot does the same.

---

## 5. Checks

### 5.1 Is our own driver running?

```bash
cat /sys/module/snd_usb_audio/taint             # "O" = self-built, signed module
cat /proc/asound/cards                          # US20x20 as a card, here no. 1
grep -A8 "Altset 1" /proc/asound/card1/stream0 | grep Rates
```

Expected is `Rates: 44100, 48000, 88200, 96000` twice, without 176400 and 192000.

### 5.2 Functional tests

Beforehand, **AUDIO I/F** must be lit at the MODE button. In MIC PRE and MIXER, capture is exactly silent and playback does not arrive (expected behavior).

Adjust the card number `1` if needed.
If commands abort with "Device or resource busy", stop PipeWire first (see section 4).

```bash
# Capture only, without running playback (previously "Input/output error")
arecord -D hw:1 -c 20 -r 48000  -f S24_3LE -d 5 a48.wav
arecord -D hw:1 -c 20 -r 96000  -f S24_3LE -d 5 a96.wav
arecord -D hw:1 -c 12 -r 192000 -f S24_3LE -d 5 a192.wav

# 20 channels at 192 kHz are now downgraded to 96 kHz (warning "rate is not accurate")
arecord -D hw:1 -c 20 -r 192000 -f S24_3LE -d 1 x.wav

# Playback: noise on output 1 or 2 (audible on PHONES 1; turn the volume down first!)
speaker-test -D hw:1 -c 20 -r 48000  -F S24_3LE -t pink -l 1 -s 1
speaker-test -D hw:1 -c 12 -r 192000 -F S24_3LE -t pink -l 1 -s 2

# Capture is running, stereo playback with a different rate joins (previously "Unable to install hw params")
arecord -D hw:1 -c 20 -r 48000 -f S24_3LE -d 8 b.wav &
sleep 2; speaker-test -D plughw:1 -c 2 -r 44100 -t pink -l 1 -s 1; wait
```

Result on the test machine: all commands run through.
The captures have the full length, and input 1 contains the connected signal.
With 20 channels, channels 11 to 20 are silent as long as nothing is connected to ADAT or S/PDIF.

### 5.3 Operation with PipeWire

With its default profile "Multichannel Duplex", PipeWire opens only **12** of the 20 channels. For all 20 channels choose the profile **"Pro Audio"**.
This can be done in the sound settings, in `pavucontrol` under "Configuration", or in the terminal:

```bash
pactl set-card-profile alsa_card.usb-TASCAM_US-20x20_no_serial_number-00 pro-audio
pactl list short sinks   | grep US-20x20      # ...pro-output-0
pactl list short sources | grep US-20x20      # ...pro-input-0
```

WirePlumber remembers the choice in `~/.local/state/wireplumber/default-profile`. Check:

```bash
grep US-20x20 ~/.local/state/wireplumber/default-profile    # expected: …US-20x20_no_serial_number-00=pro-audio
```

Whether the choice survives a reboot including reloading the driver is not confirmed yet. After the reboot, check with
`pactl list cards | grep -A40 US-20x20 | grep -i "active profile"`.

Result on the test machine with PipeWire 1.6.2 and profile "Pro Audio":

- Input and output run with 20 channels, 24 bit, 48 kHz.
- Playback, capture and both at once run without errors, also when one direction joins the other one that is already running.
- The error counter in `pw-top` (column ERR) stays at 0.
- The signal on input 1 arrives on channel 1 (`aux0`).

The automatic test script `driver/tests/pw-test.sh` (start on the host as a normal user) checks all of this:

```bash
bash driver/tests/pw-test.sh pro-audio     # log: driver/logs/pw-test.log
```

### 5.4 Operation with JACK

For low latency, JACK needs real-time privileges, to be set up once:

```bash
sudo apt install jackd2 jack-example-tools pipewire-jack
cat /etc/security/limits.d/audio.conf        # must contain "@audio - rtprio 95" and "@audio - memlock unlimited",
                                             # otherwise: sudo dpkg-reconfigure -p high jackd2
groups | grep -w audio || sudo usermod -aG audio $USER     # then log out and back in
ulimit -r -l                                 # expected: 95 and unlimited
```

**Real jackd directly on the device** (stop PipeWire first, see section 4):

```bash
jackd -R -d alsa -d hw:US20x20 -r 48000 -p 128 -n 2 -i 20 -o 20
```

**JACK via PipeWire:** start programs with `pw-jack`, e.g. `pw-jack ardour`. Choose the profile "Pro Audio" (5.3).
The buffer can be fixed with `pw-metadata -n settings 0 clock.force-quantum 128` and released again with `0`.
Under PipeWire, JACK programs initially connect to the default output. So connect the inputs and outputs of the US-20x20 in the program or with `qpwgraph`.

Result on the test machine (48 kHz, 20 inputs and 20 outputs, load: sine on output 1/2 and capture from input 1/2):

| Variant | Buffer | Dropouts |
|---|---|---|
| jackd directly | 256 / 128 / 64 samples (10.7 / 5.3 / 2.7 ms) | 0 / 0 / 0 |
| pw-jack | 128 samples | 30 s continuous operation: 0, at startup at most 1 |

The automatic test script `driver/tests/jack-test.sh` checks all of this (`… jack-test.sh B` tests only the variant via PipeWire).

### 5.5 MIDI

MIDI runs with the standard USB MIDI class; the patches do not change it. The device reports two ports:

| Port | Use |
|---|---|
| `hw:US20x20,0,0` "MIDI IN" / "MIDI OUT" | the MIDI jacks on the device |
| `hw:US20x20,0,1` "MIDI 2" | purpose unknown, not tested; nothing should be sent there |

**Misleading port name:** Linux combines the two jacks into one port for both directions and gives it only one name. `amidi -l` shows it as "US-20x20 MIDI IN", `aconnect -l` as "US-20x20 MIDI OUT".
REAPER also lists "US-20x20 MIDI OUT" under the MIDI **inputs**. This is the right entry: it delivers what arrives at the MIDI IN jack.

For the test, connect MIDI OUT to MIDI IN on the device with one MIDI cable:

```bash
bash driver/tests/midi-test.sh     # about 45 s, log: driver/logs/midi-test.log
```

Result on 2026-12-23 (ThinkPad X1 Yoga Gen 6, kernel `7.0.0-56-generic`, USB 3.0), the same with the Ubuntu driver and with the patched driver:

- All message types, SysEx of 4 kB and back-to-back clock messages arrive without errors, as do notes for 5 s at 3000 bytes/s (the cable manages 3125).
- Round trip OUT → IN: median 1.2 to 1.4 ms, maximum about 2 ms.
- Running audio (20 channels in and out, 48 kHz) makes no difference.

**Limit for large transfers:** The device accepts MIDI data faster than the cable can send it, and does not slow the computer down. If more than about 7 kB is waiting, the rest is lost without an error message (7050 bytes at once arrived completely, 7500 did not). MIDI continues to work normally afterwards.
This matters only for large SysEx dumps: set a pause between the blocks or a limited rate in the program.

**USB MIDI adapters as the other end:** With a no-name adapter (USB ID `fc02:0101`), bytes were lost or changed when both directions were active, and some back-to-back clock messages were missing. With the direct cable these errors do not occur, so they come from the adapter. Therefore always test with the direct cable.

---

## 6. Known limitations

- **One sample rate for everything:** The device has only one clock. When capture and playback run at the same time, they must use the same sample rate, buffer size and channel variant (20 or 12).
  With `hw:` you otherwise get an error message. `plughw:` and PipeWire convert automatically.
- **Occasional underruns when joining:** When a playback joins a capture that is already running, the playback sometimes reported 1 to 3 underruns in the first test series after loading the driver.
  In all later series this did not happen again (19 of 19 runs clean). The capture always continued without a gap.
  The cause is still unknown. Under PipeWire it did not occur in the test.
- **MODE button:** Only in **AUDIO I/F** mode does the device exchange audio with the computer.
  In MIC PRE and MIXER the USB streams keep running without errors but are silent (capture exactly 0, playback inaudible). This is the expected behavior according to the manual, see `background/device/device-info.md`.
- **No direct monitoring without Windows/Mac:** Routing, DSP mixer and clock source can only be set with the manufacturer's Settings Panel and saved in the device.
  Under Linux the last saved state applies. Factory default: playback 1–10 goes to LINE OUT 1–10, and the mixer faders are at −∞.
- **PipeWire default profile:** With "Multichannel Duplex" only 12 channels, see 5.3.
- **pw-jack:** At startup there is occasionally 1 dropout on the input, none in continuous operation.
- **Not tested:** PipeWire and JACK with sample rates other than 48 kHz.
- **DSP mixer:** No control. Linux shows no controls (`amixer -c 1 contents` stays empty).
- **Not permanent:** The module is not installed and must be loaded before use (section 4). After a kernel update
  `load-driver.sh` rebuilds it automatically. For that, the Ubuntu source package must match the new kernel version
  (`sudo apt install --only-upgrade linux-source-7.0.0`, the script tells you). With a new major kernel version the patches may need adapting.
- **One device at a time:** With the Eleven Rack driver loaded, the US-20x20 runs without its fixes, and vice versa (section 4).

---

## Appendix: patch contents

For reference. To apply them, better use the original files from `driver/build/patches/`.
Copying from the browser loses tabs. In that case use `patch -p1 -l`; `-l` ignores whitespace.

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
