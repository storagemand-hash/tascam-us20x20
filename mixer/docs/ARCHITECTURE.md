# Mixer: architecture and WebSocket protocol

## Structure

```
              home network / localhost, port 8020
 Browser (computer) ─┐
                     ├── WebSocket (JSON) ──  us20x20d ── pyusb ── US-20x20
 Browser (tablet) ───┘   + HTTP for the page      │
                                                  └── ~/.config/us20x20/ (state, scenes, PIN)
```

The device does not report its mixer values (only status and meters). The service therefore keeps the complete mixer state itself; it is the only source. Every change goes to the device and as a message to all connected browsers.

| Module | Task |
|---|---|
| `us20x20/protocol.py` | Build and parse messages (TLV), value tables. No USB, no network. Based on `USB-PROTOCOL.md` |
| `us20x20/transport.py` | USB through pyusb in its own thread; checks every message before sending; fake device for tests |
| `us20x20/commands.py` | translate individual parameters into messages |
| `us20x20/poller.py` | poll meters, status and compressor gain reduction (about 36 rounds/s) |
| `us20x20/state.py` | Mixer state, channel groups, change → USB messages |
| `us20x20/store.py` | Files in `~/.config/us20x20`: state, scenes, settings, PIN hash, sign-ins |
| `us20x20/device.py` | Connection to the device, unplugging and plugging in, mode |
| `us20x20/server.py` | WebSocket and HTTP, PIN, broadcast to all clients, QR code |
| `us20x20/cli.py` | Command line: `status`, `meter`, `set` … |
| `web/` | HTML, CSS, JavaScript without a build step, stage 1280 × 900, scaled |

## Paths

Every value has a path that the service and the web UI use in the same way:

```
ch.<1–20>.name | fader | pan | mute | solo | phase          fader dB or null (−∞), pan −20 … 20
ch.<n>.eq.on                                                EQ on/off
ch.<n>.eq.<1–4>.gain | freq | q                             gain dB or null (Low Cut, band 1 only)
ch.<n>.comp.threshold | ratio | attack | release | gain | on
link.<1–19>                                                 link channel n with n+1 (not 10+11)
ch.<n>.aux.<1–4>.tap | level                                tap "off" | "pre" | "post"
master.fader | mute
aux.<1–4>.master
reverb.type | predelay | time | diffusion | return | on
route.<audio|mixer>.<1–20>                                  "pc:3" | "master:L" | "aux:2"
device.pc_stereo | bypass | coax | clock | optical_high | rate
```

**Channel groups:** Adjacent linked channels form a group. Compressor, mute and solo are shared; faders move together in dB; polarity, EQ, AUX and pan stay per channel. For the pairs 1+2, 3+4 … the service also switches the compressor link in the device.

## Messages

Client → service:

| Message | Purpose |
|---|---|
| `{"t":"hello","pin":"1234"}` or `{"t":"hello","token":"…"}` | sign in, within 10 s |
| `{"t":"set","p":"ch.9.fader","v":-10}` | change a value; `"single":true` moves a fader without its group |
| `{"t":"save","confirm":true}` | save to the device |
| `{"t":"write_all"}` | write the complete state to the device |
| `{"t":"scene.list"}`, `scene.save`, `scene.load`, `scene.delete` (with `"name"`) | scenes |
| `{"t":"ping","id":…,"rtt":ms}` | round-trip measurement, reply `pong` |
| `{"t":"config","start":"write"\|"keep"}` | startup behavior |
| `{"t":"pin.change","old":"1234","new":"5678"}` | change PIN, all sign-ins become invalid |

`set` on `device.clock` (external) or `device.optical_high` additionally needs `"confirm":true`.

Service → client:

| Message | Purpose |
|---|---|
| `{"t":"welcome","token":…,"snapshot":{…},"device":{…},"scenes":[…]}` | after sign-in |
| `{"t":"changed","c":[["ch.9.fader",-10], …]}` | changes, to all; with `"force":true` as a correction to the sender |
| `{"t":"device", …}` | connection, mode, clock, unsaved |
| `{"t":"meter","ch":[20],"m":[L,R],"gr":{"9":…}}` | meters, about 20 times per second |
| `{"t":"snapshot","snapshot":{…}}` | after loading a scene, to all |
| `{"t":"scenes","list":[…]}` | scene list |
| `{"t":"clients","list":[{"id","ip","agent","since","rtt"}]}` | connected devices |
| `{"t":"config","start":…,"addresses":[…]}` | startup behavior, addresses on the home network (QR code at `/qr/<i>.svg`) |
| `{"t":"pin.changed","token":…}` | new token after a PIN change |
| `{"t":"error","code":…,"msg":…}` | error |

## USB timeouts

The device sometimes does not answer a control transfer in time. The service then reconnects by itself (2–5 s). Changes that could not be sent stay pending and are sent again, with the latest value of each control. "Save to device" and an external clock are never repeated automatically; the browser gets an error instead.
If the device was really unplugged, pending changes are dropped and only stay in the service state, so that "Leave device unchanged" holds.

## Safety

- Only documented messages are sent; `transport.py` checks each one before sending.
- Saving to the device and external clock only with explicit confirmation (`"confirm":true`).
- PIN with lockout after 5 failed attempts (60 s). It protects against accidental access, not against attackers: the service does not belong on the internet.
