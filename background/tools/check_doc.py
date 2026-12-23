"""Checks USB-PROTOCOL.md: examples against real captures, tags and links for completeness.

  CAPTURES=FOLDER python3 check_doc.py      needs tshark; captures: see ../protocol-evidence/README.md
"""
import glob, os, re, shutil, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
import tascam_decoder as D
DOC = os.path.join(REPO, "mixer", "docs", "USB-PROTOCOL.md")
M = os.environ.get("CAPTURES", os.path.join(os.path.dirname(REPO), "tascam-us20x20-archiv", "mitschnitte")) + "/"
TS = shutil.which("tshark") or r"C:\Program Files\Wireshark\tshark.exe"
t = open(DOC, encoding="utf-8").read()
examples = []
for block in re.findall(r"```\n(.*?)```", t, re.S):
    for line in block.splitlines():
        m = re.match(r"((?:[0-9a-f]{2} +)*[0-9a-f]{2})(?=\s{3,}|$)", line)
        if m: examples.append(m[1].replace(" ", ""))
examples.append("310118011a011b017101c101")
def read_capture(f):
    r = subprocess.run([TS, "-r", f, "-Y", "usb.data_fragment || usb.control.Response", "-T", "fields",
                        "-e", "usb.data_fragment", "-e", "usb.control.Response"], capture_output=True, text=True)
    return {line.strip().replace(":", "") for line in r.stdout.splitlines()}
files = [f for f in glob.glob(M + "*.pcapng") + glob.glob(M + "fw200/*.pcapng") if os.path.getsize(f) < 3e6]
if not files:
    sys.exit(f"No captures in {M}\nThey are not published. How to create them: background/protocol-evidence/README.md")
if not os.path.exists(TS):
    sys.exit("tshark not found (Ubuntu: sudo apt install tshark)")
with ThreadPoolExecutor(2) as ex:
    seen = set().union(*ex.map(read_capture, files))
missing = [b for b in examples if not any(b in h for h in seen)]
print(len(files), "captures,", len(seen), "distinct messages,", len(examples), "examples; not found:", missing)
tags = set()
for h in seen:
    if h.startswith("a1030100"):
        b, i = bytes.fromhex(h), 4
        while i + 1 < len(b) and b[i]:
            tag, typ = b[i], b[i + 1]; tags.add(tag)
            n = {1: 0, 2: 1, 3: 2, 4: 4}.get(typ, b[i + 2] + 1 if typ == 5 and i + 2 < len(b) else 999)
            i += 2 + n
    else:
        for x in D.parse(bytes.fromhex(h)) or []: tags.add(x[0])
section = t[re.search(r"^## 16\. ", t, re.M).start():]   # section 16, the table of all tags
documented = set()
for a, b in re.findall(r"^\| `(\w\w)`(?:–`(\w\w)`)?", section, re.M):
    documented |= set(range(int(a, 16), int(b or a, 16) + 1))
print("In captures, not in table 16:", [hex(x) for x in sorted(tags - documented)])
print("In table 16, never seen:", [hex(x) for x in sorted(documented - tags)])
anchors = {re.sub(r"[^\w\- ]", "", line.lower()).replace(" ", "-") for line in re.findall(r"^#+ (.*)$", t, re.M)}
print("Dead links:", [l for l in re.findall(r"\]\(#(.*?)\)", t) if l not in anchors])
