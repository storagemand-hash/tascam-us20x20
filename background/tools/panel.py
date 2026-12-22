#!/usr/bin/env python3
"""
Operate the TASCAM Settings Panel with the mouse and have the host capture meanwhile.

All coordinates are relative to the top left corner of the panel window (1276 x 760).
Before every mouse action the script checks that the panel is in the foreground and no
other window (e.g. a dialog) lies in front of it. Otherwise the script aborts.

Manual: double-click on a fader = 0 dB, on the pan knob = center.
"""
import os, subprocess, sys, time, warnings
warnings.filterwarnings("ignore")
import pyautogui, win32api, win32con, win32gui

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from capture import start, wait, CAPTURES

IMAGES = r"C:\tascam\screens"
pyautogui.PAUSE = 0.05
LOG = os.path.join(os.path.dirname(os.path.abspath(__file__)), "protokoll.md")
DECODER = os.path.join(os.path.dirname(os.path.abspath(__file__)), "tascam_decoder.py")


def channel_x(k):
    """Center of channel strip k (1-20)."""
    return round(40 + (k - 1) * 59)


def window():
    hits = []
    win32gui.EnumWindows(lambda h, _: hits.append(h) if win32gui.IsWindowVisible(h)
                         and "US-20x20 Settings Panel" in win32gui.GetWindowText(h) else None, None)
    if len(hits) != 1:
        raise SystemExit(f"Panel window not unique: {len(hits)}")
    return hits[0]


def to_front():
    h = window()
    if win32gui.GetForegroundWindow() != h:
        # Tap the Alt key, otherwise Windows refuses the focus change
        win32api.keybd_event(win32con.VK_MENU, 0, 0, 0)
        try:
            win32gui.SetForegroundWindow(h)
        finally:
            win32api.keybd_event(win32con.VK_MENU, 0, win32con.KEYEVENTF_KEYUP, 0)
        time.sleep(0.6)
    if win32gui.GetForegroundWindow() != h:
        raise SystemExit("Panel is not in the foreground: " + win32gui.GetWindowText(win32gui.GetForegroundWindow()))
    return h


def point(x, y):
    h = to_front()
    l, t, _, _ = win32gui.GetWindowRect(h)
    p = (l + x, t + y)
    top = win32gui.GetAncestor(win32gui.WindowFromPoint(p), win32con.GA_ROOT)
    if top != h:
        raise SystemExit("Another window above the panel: " + win32gui.GetWindowText(top))
    return p


def click(x, y):
    pyautogui.click(*point(x, y))


def double_click(x, y):
    pyautogui.doubleClick(*point(x, y), interval=0.08)


def drag(x, y, dx, dy, duration=1.0, photo=None):
    """photo: name for an image taken while the button is held (the panel shows pan and AUX values only then)."""
    a = point(x, y)
    pyautogui.moveTo(*a)
    pyautogui.mouseDown()
    time.sleep(0.15)
    pyautogui.moveTo(a[0] + dx, a[1] + dy, duration=duration)
    time.sleep(0.15)
    if photo:
        l, t, r, b = win32gui.GetWindowRect(window())
        pyautogui.screenshot(os.path.join(IMAGES, photo + ".png"), region=(l, t, r - l, b - t))
    pyautogui.mouseUp()


def image(name, region=None, zoom=1):
    """Screenshot of the panel; region = (x, y, width, height) relative to the window."""
    h = to_front()
    l, t, r, b = win32gui.GetWindowRect(h)
    pyautogui.moveTo(l + 620, t + 5)   # mouse out of the way
    time.sleep(0.3)
    x, y, w, hh = region or (0, 0, r - l, b - t)
    im = pyautogui.screenshot(region=(l + x, t + y, w, hh))
    if zoom != 1:
        im = im.resize((w * zoom, hh * zoom))
    os.makedirs(IMAGES, exist_ok=True)
    p = os.path.join(IMAGES, name + ".png")
    im.save(p)
    return p


SOURCES = ["MASTER L", "MASTER R"] + [f"AUX {i}" for i in range(1, 5)] + [f"COMPUTER {i}" for i in range(1, 21)]


def route(output, source):
    """Page OUTPUT SETTING: set output 1-20 (LINE OUT 1-10, COAX L/R, OPT 1-8) to a source from SOURCES."""
    click(1108, 208 + round((output - 1) * 25))
    time.sleep(0.5)
    pyautogui.press("home")
    pyautogui.press("down", presses=SOURCES.index(source), interval=0.03)
    pyautogui.press("enter")
    time.sleep(0.3)

def experiment(name, action, note="", duration=14, region=None, zoom=1):
    """One capture with exactly one action, with before/after images and decoding."""
    image(name + "_vorher", region, zoom)
    start(name, duration)
    t0 = time.time()
    time.sleep(3)
    action()
    t1 = time.time() - t0
    if t1 > duration - 2:
        print(f"WARNING: action only finished after {t1:.1f} s")
    image(name + "_nachher", region, zoom)
    p = wait(name)
    def decode(*opt):
        r = subprocess.run([sys.executable, DECODER, p, *opt], capture_output=True, text=True,
                           encoding="utf-8", env={**os.environ, "PYTHONIOENCODING": "utf-8"})
        return r.stdout + r.stderr
    # --short omits elements of type 01 (routing, AUX source), so also include the full messages
    full = [z for z in decode().splitlines() if not z.endswith("b1?")]   # b1? = recurring query for the selected channel
    text = (decode("--short") or "(no values)\n") + f"-- {len(full)} messages, the last ones:\n" + "\n".join(full[-3:]) + "\n"
    print(f"== {name}\n{text}")
    with open(LOG, "a", encoding="utf-8", newline="\n") as f:
        f.write(f"\n## {name} ({time.strftime('%Y-%m-%d %H:%M:%S')})\n\n{note}\n\n```\n{text.rstrip()}\n```\n")
    return p


# Knobs on the MIXER page: name -> (knob x, y, center of the value field x, y)
KNOBS = {}
for _n, _y in (("HIGH", 111), ("HIGHMID", 137), ("LOWMID", 163), ("LOW", 189)):
    KNOBS[_n + "_GAIN"] = (245, _y, 273, _y + 6)
    KNOBS[_n + "_FREQ"] = (325, _y, 353, _y + 6)
    if "MID" in _n:
        KNOBS[_n + "_Q"] = (405, _y, 433, _y + 6)
KNOBS.update(THRESHOLD=(625, 131, 660, 128), RATIO=(706, 131, 740, 128), CGAIN=(786, 131, 821, 128),
             ATTACK=(625, 184, 660, 181), RELEASE=(706, 184, 740, 181))


REFERENCE = os.path.join(IMAGES, "40_zurueck.png")   # panel image with the initial values


def restore_initial(knob):
    """Knob to minimum, then turn up until the value field looks like in the reference image."""
    from PIL import Image
    x, y, fx, fy = KNOBS[knob]
    target = Image.open(REFERENCE).convert("RGB").crop((fx - 20, fy - 8, fx + 20, fy + 8)).tobytes()
    drag(x, y, 0, 260, 0.3)
    time.sleep(0.2)
    ax, ay = point(x, y)
    l, t, _, _ = win32gui.GetWindowRect(window())
    pyautogui.moveTo(ax, ay); pyautogui.mouseDown()
    try:
        for i in range(260):
            if i:
                pyautogui.moveTo(ax, max(1, ay - i), _pause=False)
            time.sleep(0.03)
            if pyautogui.screenshot(region=(l + fx - 20, t + fy - 8, 40, 16)).convert("RGB").tobytes() == target:
                print(f"{knob}: initial value restored ({i} px)")
                return
    finally:
        pyautogui.mouseUp()
    raise SystemExit(f"{knob}: initial value not found")

def ramp(name, knob, tag, steps, note, px=1, duration=22):
    """Knob to minimum, then step by step up during the capture, photographing every new display.
    Afterwards the initial value is restored. Images: NAME_werte.png"""
    from PIL import Image
    from tascam_decoder import states
    x, y, fx, fy = KNOBS[knob]
    drag(x, y, 0, 260, 0.4)
    fields = []

    def run():
        ax, ay = point(x, y)
        l, t, _, _ = win32gui.GetWindowRect(window())
        pyautogui.moveTo(ax, ay); pyautogui.mouseDown()
        try:
            for i in range(steps + 1):
                if i:
                    pyautogui.moveTo(ax, ay - i * px)
                time.sleep(0.03)
                im = pyautogui.screenshot(region=(l + fx - 20, t + fy - 8, 40, 16))
                if not fields or im.tobytes() != fields[-1].tobytes():
                    fields.append(im)
        finally:
            pyautogui.mouseUp()

    p = experiment(name, run, note, duration)
    restore_initial(knob)
    w = []
    for (blk, ch, tg), v in states(p).items():
        if tg == tag:
            w = [z for i, z in enumerate(v) if i == 0 or z != v[i - 1]]
    text = f"{knob}: {len(fields)} distinct displays (first = minimum, before the first send), {len(w)} sent values: {w}"
    print(text)
    with open(LOG, "a", encoding="utf-8", newline="\n") as f:
        f.write("\n" + text + "\n")
    sp = 8
    m = Image.new("RGB", (sp * 124, ((len(fields) + sp - 1) // sp) * 52))
    for i, im in enumerate(fields):
        m.paste(im.resize((120, 48)), ((i % sp) * 124, (i // sp) * 52))
    m.save(os.path.join(IMAGES, name + "_werte.png"))
