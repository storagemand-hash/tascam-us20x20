#!/usr/bin/env python3
"""Dauerlauf gegen einen laufenden us20x20d: mehrere Clients, Fader-Bewegungen, Meterrate, CPU und Speicher.

Beispiel: python3 tools/dauerlauf.py --pin 4711 --minuten 30 --clients 2 --pfad ch.20.fader

Bewegt nur den angegebenen Pfad (Standard ch.20.fader = OPT 8) und stellt ihn am Ende auf den Ausgangswert zurück.
"""
import argparse
import asyncio
import json
import os
import subprocess
import time

from websockets.asyncio.client import connect


def proc_stats(pid):
    with open(f"/proc/{pid}/stat") as f:
        parts = f.read().rsplit(")", 1)[1].split()
    ticks = int(parts[11]) + int(parts[12])           # utime + stime
    rss_kb = 0
    with open(f"/proc/{pid}/status") as f:
        for line in f:
            if line.startswith("VmRSS:"):
                rss_kb = int(line.split()[1])
    return ticks / os.sysconf("SC_CLK_TCK"), rss_kb


def find_pid(port):
    out = subprocess.run(["ss", "-ltnpH", f"sport = :{port}"], capture_output=True, text=True).stdout
    for tok in out.split("pid=")[1:]:
        return int(tok.split(",")[0])
    raise SystemExit(f"kein Dienst auf Port {port}")


class Client:
    def __init__(self, name):
        self.name = name
        self.meters = 0
        self.changed = 0
        self.errors = []
        self.rtts = []
        self.last = {}


async def run_client(c, url, pin, stop, mover, path, values):
    ws = await connect(url)
    await ws.send(json.dumps({"t": "hello", "pin": pin}))
    w = json.loads(await ws.recv())
    if w["t"] != "welcome":
        raise SystemExit(f"{c.name}: Anmeldung fehlgeschlagen: {w}")
    start_value = w["snapshot"]
    for k in path.split("."):
        start_value = start_value[k]
    pings = {}

    async def reader():
        async for raw in ws:
            m = json.loads(raw)
            t = m["t"]
            if t == "meter":
                c.meters += 1
            elif t == "changed":
                c.changed += 1
                for p, v in m["c"]:
                    c.last[p] = v
            elif t == "pong" and m["id"] in pings:
                c.rtts.append((time.perf_counter() - pings.pop(m["id"])) * 1000)
            elif t == "error":
                c.errors.append(m)

    async def writer():
        i = 0
        while not stop.is_set():
            i += 1
            pings[i] = time.perf_counter()
            await ws.send(json.dumps({"t": "ping", "id": i}))
            if mover:
                # eine Fader-Fahrt: 30 Werte in einer Sekunde
                for v in values:
                    await ws.send(json.dumps({"t": "set", "p": path, "v": v}))
                    await asyncio.sleep(1 / 30)
            try:
                await asyncio.wait_for(stop.wait(), 3)
            except asyncio.TimeoutError:
                pass
        if mover:
            await ws.send(json.dumps({"t": "set", "p": path, "v": start_value}))
            await asyncio.sleep(0.5)

    rt = asyncio.create_task(reader())
    await writer()
    await ws.close()
    rt.cancel()
    return start_value


async def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--url", default="ws://127.0.0.1:18020/ws")
    ap.add_argument("--port", type=int, default=18020)
    ap.add_argument("--pin", required=True)
    ap.add_argument("--minuten", type=float, default=30)
    ap.add_argument("--clients", type=int, default=2)
    ap.add_argument("--pfad", default="ch.20.fader")
    a = ap.parse_args()

    pid = find_pid(a.port)
    values = [round(-40 + 40 * abs((k % 30) - 15) / 15) for k in range(30)]
    stop = asyncio.Event()
    clients = [Client(f"client{i + 1}") for i in range(a.clients)]
    tasks = [asyncio.create_task(run_client(c, a.url, a.pin, stop, i == 0, a.pfad, values)) for i, c in enumerate(clients)]
    cpu0, rss0 = proc_stats(pid)
    t0 = time.time()
    samples = []
    end = t0 + a.minuten * 60
    while time.time() < end:
        await asyncio.sleep(min(60, max(1, end - time.time())))
        cpu, rss = proc_stats(pid)
        el = time.time() - t0
        samples.append((el, cpu - cpu0, rss))
        print(f"{el / 60:5.1f} min  CPU {100 * (cpu - cpu0) / el:5.1f} %  RSS {rss / 1024:6.1f} MB  "
              + "  ".join(f"{c.name}: {c.meters / el:4.1f} Meter/s" for c in clients), flush=True)
    stop.set()
    starts = await asyncio.gather(*tasks)
    el = time.time() - t0
    cpu, rss = proc_stats(pid)
    print("\nErgebnis")
    print(f"  Dauer {el / 60:.1f} min, CPU des Dienstes im Mittel {100 * (cpu - cpu0) / el:.1f} % eines Kerns")
    print(f"  Speicher {rss0 / 1024:.1f} → {rss / 1024:.1f} MB")
    for c in clients:
        r = sorted(c.rtts)
        med = r[len(r) // 2] if r else float("nan")
        print(f"  {c.name}: {c.meters / el:.1f} Meter/s, {c.changed} changed-Nachrichten, ping Median {med:.1f} ms, "
              f"max {max(r) if r else float('nan'):.1f} ms, Fehler {len(c.errors)}")
    print(f"  {a.pfad} zurückgestellt auf {starts[0]}")


if __name__ == "__main__":
    asyncio.run(main())
