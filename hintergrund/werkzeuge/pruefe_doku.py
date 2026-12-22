"""Prüft USB-SCHNITTSTELLE.md: Beispiele gegen echte Mitschnitte, Tags und Links auf Vollständigkeit."""
import glob, os, re, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
HIER = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HIER))
sys.path.insert(0, HIER)
import tascam_dekoder as D
DOKU = os.path.join(REPO, "mixer", "docs", "USB-SCHNITTSTELLE.md")
M = os.environ.get("MITSCHNITTE", os.path.join(os.path.dirname(REPO), "tascam-us20x20-archiv", "mitschnitte")) + "/"
TS = r"C:\Program Files\Wireshark\tshark.exe"
t = open(DOKU, encoding="utf-8").read()
bsp = []
for block in re.findall(r"```\n(.*?)```", t, re.S):
    for z in block.splitlines():
        m = re.match(r"((?:[0-9a-f]{2} +)*[0-9a-f]{2})(?=\s{3,}|$)", z)
        if m: bsp.append(m[1].replace(" ", ""))
bsp.append("310118011a011b017101c101")
def lies(f):
    r = subprocess.run([TS, "-r", f, "-Y", "usb.data_fragment || usb.control.Response", "-T", "fields",
                        "-e", "usb.data_fragment", "-e", "usb.control.Response"], capture_output=True, text=True)
    return {z.strip().replace(":", "") for z in r.stdout.splitlines()}
dateien = [f for f in glob.glob(M + "*.pcapng") + glob.glob(M + "fw200/*.pcapng") if os.path.getsize(f) < 3e6]
with ThreadPoolExecutor(2) as ex:
    alle = set().union(*ex.map(lies, dateien))
fehlt = [b for b in bsp if not any(b in h for h in alle)]
print(len(dateien), "Mitschnitte,", len(alle), "verschiedene Nachrichten,", len(bsp), "Beispiele; nicht gefunden:", fehlt)
tags = set()
for h in alle:
    if h.startswith("a1030100"):
        b, i = bytes.fromhex(h), 4
        while i + 1 < len(b) and b[i]:
            tag, typ = b[i], b[i + 1]; tags.add(tag)
            n = {1: 0, 2: 1, 3: 2, 4: 4}.get(typ, b[i + 2] + 1 if typ == 5 and i + 2 < len(b) else 999)
            i += 2 + n
    else:
        for x in D.parse(bytes.fromhex(h)) or []: tags.add(x[0])
teil = t[t.index("## 16. Alle Tags"):]
doku = set()
for a, b in re.findall(r"^\| `(\w\w)`(?:–`(\w\w)`)?", teil, re.M):
    doku |= set(range(int(a, 16), int(b or a, 16) + 1))
print("In Mitschnitten, nicht in Tabelle 16:", [hex(x) for x in sorted(tags - doku)])
print("In Tabelle 16, nie gesehen:", [hex(x) for x in sorted(doku - tags)])
anker = {re.sub(r"[^\w\- ]", "", z.lower()).replace(" ", "-") for z in re.findall(r"^#+ (.*)$", t, re.M)}
print("Tote Links:", [l for l in re.findall(r"\]\(#(.*?)\)", t) if l not in anker])
