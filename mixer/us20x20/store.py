"""Files of the app under ~/.config/us20x20/ (or US20X20_CONFIG):

  state.json         current mixer state, saved with a delay
  scenes/<name>.json saved scenes (older versions used the folder name "szenen"; it is renamed on first use)
  config.json        PIN hash, port, startup behavior

Files are always written through a temporary file and rename, so a crash never leaves a half-written file.
"""
from __future__ import annotations

import hashlib
import hmac
import json
import os
import pathlib
import re
import secrets
import threading
import time

from .state import MixerState

START_WRITE = "write"           # write the app state to the device after connecting
START_KEEP = "keep"         # leave the device unchanged
DEFAULT_CONFIG = {"port": 8020, "host": "0.0.0.0", "start": START_KEEP, "pin_hash": None}
SCENE_NAME = re.compile(r"^[\w äöüÄÖÜß.,()+-]{1,40}$")


def config_dir() -> pathlib.Path:
    env = os.environ.get("US20X20_CONFIG")
    if env:
        return pathlib.Path(env)
    base = os.environ.get("XDG_CONFIG_HOME") or pathlib.Path.home() / ".config"
    return pathlib.Path(base) / "us20x20"


def write_json(path: pathlib.Path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=1)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, path)


def read_json(path: pathlib.Path, default=None):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        return default


# --- PIN ---------------------------------------------------------------------------------------
def hash_pin(pin: str) -> str:
    if not re.fullmatch(r"\d{4,12}", pin):
        raise ValueError("PIN: 4 to 12 digits")
    salt = secrets.token_bytes(16)
    h = hashlib.scrypt(pin.encode(), salt=salt, n=2 ** 14, r=8, p=1)
    return f"scrypt${salt.hex()}${h.hex()}"


def check_pin(pin: str, stored: str | None) -> bool:
    if not stored or not isinstance(pin, str):
        return False
    try:
        algo, salt, h = stored.split("$")
    except ValueError:
        return False
    if algo != "scrypt":
        return False
    calc = hashlib.scrypt(pin.encode(), salt=bytes.fromhex(salt), n=2 ** 14, r=8, p=1)
    return hmac.compare_digest(calc.hex(), h)


# --- Storage -----------------------------------------------------------------------------------
class Store:
    def __init__(self, directory: pathlib.Path | None = None, delay: float = 1.0):
        self.dir = pathlib.Path(directory) if directory else config_dir()
        self.delay = delay
        self._timer: threading.Timer | None = None
        self._lock = threading.Lock()
        self._pending: MixerState | None = None

    @property
    def state_file(self):
        return self.dir / "state.json"

    @property
    def scene_dir(self):
        new, old = self.dir / "scenes", self.dir / "szenen"
        if old.is_dir() and not new.exists():        # folder name of older versions
            old.rename(new)
        return new

    # Configuration
    def load_config(self) -> dict:
        cfg = dict(DEFAULT_CONFIG)
        cfg.update(read_json(self.dir / "config.json", {}) or {})
        cfg["start"] = {"schreiben": START_WRITE, "unveraendert": START_KEEP}.get(cfg["start"], cfg["start"])  # stored by older versions
        return cfg

    def save_config(self, cfg: dict):
        write_json(self.dir / "config.json", cfg)

    def set_pin(self, pin: str):
        cfg = self.load_config()
        cfg["pin_hash"] = hash_pin(pin)
        self.save_config(cfg)

    # State
    def load_state(self) -> MixerState:
        obj = read_json(self.state_file)
        if obj is None:
            return MixerState()
        try:
            st = MixerState.from_json(obj.get("mixer", obj))
        except ValueError:
            bad = self.state_file.with_name(f"state.broken-{int(time.time())}.json")
            os.replace(self.state_file, bad)
            return MixerState()
        st.unsaved = bool(obj.get("unsaved", False))
        return st

    def save_state(self, st: MixerState):
        with self._lock:
            write_json(self.state_file, {"mixer": st.to_json(), "unsaved": st.unsaved})

    def save_state_later(self, st: MixerState):
        """Save with a delay: many fader moves result in one write."""
        with self._lock:
            self._pending = st
            if self._timer is None:
                self._timer = threading.Timer(self.delay, self._flush)
                self._timer.daemon = True
                self._timer.start()

    def _flush(self):
        with self._lock:
            st, self._pending, self._timer = self._pending, None, None
        if st is not None:
            self.save_state(st)

    def flush(self):
        with self._lock:
            t = self._timer
        if t:
            t.cancel()
        self._flush()

    # Scenes
    def _scene_path(self, name: str) -> pathlib.Path:
        if not isinstance(name, str) or not SCENE_NAME.match(name) or name.strip(". ") != name.strip():
            raise ValueError("scene name: 1–40 characters, letters, digits, spaces and .,()+-_")
        return self.scene_dir / f"{name.strip()}.json"

    def list_scenes(self) -> list[dict]:
        if not self.scene_dir.exists():
            return []
        out = []
        for p in sorted(self.scene_dir.glob("*.json")):
            out.append({"name": p.stem, "modified": int(p.stat().st_mtime)})
        return out

    def save_scene(self, name: str, st: MixerState):
        write_json(self._scene_path(name), {"mixer": st.to_json(), "saved": int(time.time())})

    def load_scene(self, name: str) -> MixerState:
        obj = read_json(self._scene_path(name))
        if obj is None:
            raise FileNotFoundError(name)
        return MixerState.from_json(obj["mixer"])

    def delete_scene(self, name: str):
        self._scene_path(name).unlink()
