# Development

How the project came about, from the first inventory to the installed mixer.

| File | Contents |
|---|---|
| [`DEVELOPMENT.md`](DEVELOPMENT.md) | Full history: phase 1 (audio), 2a (decoding the protocol), 2b (mixer in 14 steps), channel groups, tests, rules, open items |
| [`mockups/`](mockups/) | Drafts of the web UI as HTML. Variant B was accepted (files with `2` in the name); `canvas.json` arranges them |

The detailed technical description of each part is not here but with the part itself:

- Driver: [`../driver/docs/DRIVER.md`](../driver/docs/DRIVER.md)
- USB protocol: [`../mixer/docs/USB-PROTOCOL.md`](../mixer/docs/USB-PROTOCOL.md)
- Mixer architecture: [`../mixer/docs/ARCHITECTURE.md`](../mixer/docs/ARCHITECTURE.md)

For any change: work on `develop`, add test cases in the part's `tests/` folder, extend `DEVELOPMENT.md` with the step.
