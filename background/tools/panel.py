#!/usr/bin/env python3
"""
TASCAM Settings Panel per Maus bedienen und dabei auf dem Host mitschneiden lassen.

Alle Koordinaten sind relativ zur linken oberen Ecke des Panel-Fensters (1276 x 760).
Vor jeder Mausaktion wird geprüft, dass das Panel im Vordergrund ist und kein
anderes Fenster (z. B. ein Dialog) davor liegt. Sonst bricht das Skript ab.

Handbuch: Doppelklick auf einen Fader = 0 dB, auf den Pan-Regler = Mitte.
"""
import os, subprocess, sys, time, warnings
warnings.filterwarnings("ignore")
import pyautogui, win32api, win32con, win32gui

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mitschnitt import start, warte, MITSCHNITTE

BILDER = r"C:\tascam\screens"
pyautogui.PAUSE = 0.05
LOG = os.path.join(os.path.dirname(os.path.abspath(__file__)), "protokoll.md")
DEKODER = os.path.join(os.path.dirname(os.path.abspath(__file__)), "tascam_decoder.py")


def kanal_x(k):
    """Mitte des Kanalzugs k (1-20)."""
    return round(40 + (k - 1) * 59)


def fenster():
    treffer = []
    win32gui.EnumWindows(lambda h, _: treffer.append(h) if win32gui.IsWindowVisible(h)
                         and "US-20x20 Settings Panel" in win32gui.GetWindowText(h) else None, None)
    if len(treffer) != 1:
        raise SystemExit(f"Panel-Fenster nicht eindeutig: {len(treffer)}")
    return treffer[0]


def vorn():
    h = fenster()
    if win32gui.GetForegroundWindow() != h:
        # Alt-Taste antippen, sonst verweigert Windows den Fokuswechsel
        win32api.keybd_event(win32con.VK_MENU, 0, 0, 0)
        try:
            win32gui.SetForegroundWindow(h)
        finally:
            win32api.keybd_event(win32con.VK_MENU, 0, win32con.KEYEVENTF_KEYUP, 0)
        time.sleep(0.6)
    if win32gui.GetForegroundWindow() != h:
        raise SystemExit("Panel ist nicht im Vordergrund: " + win32gui.GetWindowText(win32gui.GetForegroundWindow()))
    return h


def punkt(x, y):
    h = vorn()
    l, t, _, _ = win32gui.GetWindowRect(h)
    p = (l + x, t + y)
    oben = win32gui.GetAncestor(win32gui.WindowFromPoint(p), win32con.GA_ROOT)
    if oben != h:
        raise SystemExit("Anderes Fenster über dem Panel: " + win32gui.GetWindowText(oben))
    return p


def klick(x, y):
    pyautogui.click(*punkt(x, y))


def doppelklick(x, y):
    pyautogui.doubleClick(*punkt(x, y), interval=0.08)


def ziehen(x, y, dx, dy, dauer=1.0, foto=None):
    """foto: Name für ein Bild bei gedrückter Taste (das Panel zeigt Pan- und AUX-Werte nur dann)."""
    a = punkt(x, y)
    pyautogui.moveTo(*a)
    pyautogui.mouseDown()
    time.sleep(0.15)
    pyautogui.moveTo(a[0] + dx, a[1] + dy, duration=dauer)
    time.sleep(0.15)
    if foto:
        l, t, r, b = win32gui.GetWindowRect(fenster())
        pyautogui.screenshot(os.path.join(BILDER, foto + ".png"), region=(l, t, r - l, b - t))
    pyautogui.mouseUp()


def bild(name, ausschnitt=None, zoom=1):
    """Bildschirmfoto des Panels; ausschnitt = (x, y, breite, höhe) relativ zum Fenster."""
    h = vorn()
    l, t, r, b = win32gui.GetWindowRect(h)
    pyautogui.moveTo(l + 620, t + 5)   # Maus aus dem Weg
    time.sleep(0.3)
    x, y, w, hh = ausschnitt or (0, 0, r - l, b - t)
    im = pyautogui.screenshot(region=(l + x, t + y, w, hh))
    if zoom != 1:
        im = im.resize((w * zoom, hh * zoom))
    os.makedirs(BILDER, exist_ok=True)
    p = os.path.join(BILDER, name + ".png")
    im.save(p)
    return p


QUELLEN = ["MASTER L", "MASTER R"] + [f"AUX {i}" for i in range(1, 5)] + [f"COMPUTER {i}" for i in range(1, 21)]


def route(ausgang, quelle):
    """Seite OUTPUT SETTING: Ausgang 1-20 (LINE OUT 1-10, COAX L/R, OPT 1-8) auf eine Quelle aus QUELLEN stellen."""
    klick(1108, 208 + round((ausgang - 1) * 25))
    time.sleep(0.5)
    pyautogui.press("home")
    pyautogui.press("down", presses=QUELLEN.index(quelle), interval=0.03)
    pyautogui.press("enter")
    time.sleep(0.3)

def experiment(name, aktion, notiz="", dauer=14, ausschnitt=None, zoom=1):
    """Ein Mitschnitt mit genau einer Aktion, mit Bild vorher/nachher und Dekodierung."""
    bild(name + "_vorher", ausschnitt, zoom)
    start(name, dauer)
    t0 = time.time()
    time.sleep(3)
    aktion()
    t1 = time.time() - t0
    if t1 > dauer - 2:
        print(f"WARNUNG: Aktion endete erst nach {t1:.1f} s")
    bild(name + "_nachher", ausschnitt, zoom)
    p = warte(name)
    def dekodiere(*opt):
        r = subprocess.run([sys.executable, DEKODER, p, *opt], capture_output=True, text=True,
                           encoding="utf-8", env={**os.environ, "PYTHONIOENCODING": "utf-8"})
        return r.stdout + r.stderr
    # --kurz lässt Elemente vom Typ 01 weg (Routing, AUX-Quelle), deshalb zusätzlich die vollen Nachrichten
    voll = [z for z in dekodiere().splitlines() if not z.endswith("b1?")]   # b1? = laufende Abfrage zum gewählten Kanal
    text = (dekodiere("--kurz") or "(keine Werte)\n") + f"-- {len(voll)} Nachrichten, die letzten:\n" + "\n".join(voll[-3:]) + "\n"
    print(f"== {name}\n{text}")
    with open(LOG, "a", encoding="utf-8", newline="\n") as f:
        f.write(f"\n## {name} ({time.strftime('%d.%m.%Y %H:%M:%S')})\n\n{notiz}\n\n```\n{text.rstrip()}\n```\n")
    return p


# Regler der Seite MIXER: Name -> (Knopf x, y, Mitte des Wertfelds x, y)
REGLER = {}
for _n, _y in (("HIGH", 111), ("HIGHMID", 137), ("LOWMID", 163), ("LOW", 189)):
    REGLER[_n + "_GAIN"] = (245, _y, 273, _y + 6)
    REGLER[_n + "_FREQ"] = (325, _y, 353, _y + 6)
    if "MID" in _n:
        REGLER[_n + "_Q"] = (405, _y, 433, _y + 6)
REGLER.update(THRESHOLD=(625, 131, 660, 128), RATIO=(706, 131, 740, 128), CGAIN=(786, 131, 821, 128),
              ATTACK=(625, 184, 660, 181), RELEASE=(706, 184, 740, 181))


REFERENZ = os.path.join(BILDER, "40_zurueck.png")   # Panelbild mit den Ausgangswerten


def ausgangswert(regler):
    """Regler auf Minimum, dann hochdrehen, bis das Wertfeld aussieht wie im Referenzbild."""
    from PIL import Image
    x, y, fx, fy = REGLER[regler]
    soll = Image.open(REFERENZ).convert("RGB").crop((fx - 20, fy - 8, fx + 20, fy + 8)).tobytes()
    ziehen(x, y, 0, 260, 0.3)
    time.sleep(0.2)
    ax, ay = punkt(x, y)
    l, t, _, _ = win32gui.GetWindowRect(fenster())
    pyautogui.moveTo(ax, ay); pyautogui.mouseDown()
    try:
        for i in range(260):
            if i:
                pyautogui.moveTo(ax, max(1, ay - i), _pause=False)
            time.sleep(0.03)
            if pyautogui.screenshot(region=(l + fx - 20, t + fy - 8, 40, 16)).convert("RGB").tobytes() == soll:
                print(f"{regler}: Ausgangswert wieder eingestellt ({i} px)")
                return
    finally:
        pyautogui.mouseUp()
    raise SystemExit(f"{regler}: Ausgangswert nicht gefunden")

def rampe(name, regler, tag, schritte, notiz, px=1, dauer=22):
    """Regler auf Minimum, dann im Mitschnitt Schritt für Schritt hoch, jede neue Anzeige fotografieren.
    Danach wird der Ausgangswert wiederhergestellt. Bilder: NAME_werte.png"""
    from PIL import Image
    from tascam_decoder import zustaende
    x, y, fx, fy = REGLER[regler]
    ziehen(x, y, 0, 260, 0.4)
    felder = []

    def lauf():
        ax, ay = punkt(x, y)
        l, t, _, _ = win32gui.GetWindowRect(fenster())
        pyautogui.moveTo(ax, ay); pyautogui.mouseDown()
        try:
            for i in range(schritte + 1):
                if i:
                    pyautogui.moveTo(ax, ay - i * px)
                time.sleep(0.03)
                im = pyautogui.screenshot(region=(l + fx - 20, t + fy - 8, 40, 16))
                if not felder or im.tobytes() != felder[-1].tobytes():
                    felder.append(im)
        finally:
            pyautogui.mouseUp()

    p = experiment(name, lauf, notiz, dauer)
    ausgangswert(regler)
    w = []
    for (blk, ch, tg), v in zustaende(p).items():
        if tg == tag:
            w = [z for i, z in enumerate(v) if i == 0 or z != v[i - 1]]
    text = f"{regler}: {len(felder)} verschiedene Anzeigen (erste = Minimum, vor dem ersten Senden), {len(w)} gesendete Werte: {w}"
    print(text)
    with open(LOG, "a", encoding="utf-8", newline="\n") as f:
        f.write("\n" + text + "\n")
    sp = 8
    m = Image.new("RGB", (sp * 124, ((len(felder) + sp - 1) // sp) * 52))
    for i, im in enumerate(felder):
        m.paste(im.resize((120, 48)), ((i % sp) * 124, (i // sp) * 52))
    m.save(os.path.join(BILDER, name + "_werte.png"))
