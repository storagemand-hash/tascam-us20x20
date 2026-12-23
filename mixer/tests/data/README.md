# Test data from the USB captures

| File | Contents |
|---|---|
| `capture_out.txt` | every distinct message the Settings Panel sent: hex, how often, capture in which it first appeared |
| `capture_in.txt` | every distinct reply of the device: hex |

`test_protocol.py` and `test_poller.py` read these files. They are complete; **for running the tests nothing has to be generated.**

## Regenerating

Only useful with new captures. How to record them: [`background/protocol-evidence/README.md`](../../../background/protocol-evidence/README.md). `tshark` is required.

```bash
cd mixer
python3 tools/extract_captures.py ~/captures      # overwrites both files
git diff --stat tests/data
python3 -m unittest tests.test_protocol tests.test_poller
```

- The tool reads **all** `.pcapng` files including subfolders. The files here come from 91 captures; the capture of the first driver installation (`init-erstinstallation-….pcapng`) is **not** included. Without it, the original captures reproduce both files exactly.
- The tests expect a nearly complete set: more than 900 distinct sent messages, more than 2000 replies and a status reply of firmware 2.00. With only a few captures they fail. Then restore the files with `git checkout tests/data`.
