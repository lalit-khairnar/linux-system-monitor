#!/usr/bin/env python3
"""
Linux System Monitor
====================
Tracks CPU, memory, disk usage, and running processes.
Logs data to a file and alerts when thresholds are breached.

Author : Lalit Khairnar
Use    : python system_monitor.py [--interval 60] [--logfile monitor.log] [--once]
"""

import os
import sys
import time
import argparse
import logging
import subprocess
from datetime import datetime

# ── Try importing psutil, fall back to /proc parsing ──────────────────────────
try:
    import psutil
    PSUTIL = True
except ImportError:
    PSUTIL = False


# ── Thresholds (%) ─────────────────────────────────────────────────────────────
THRESHOLDS = {
    "cpu":    85.0,
    "memory": 80.0,
    "disk":   90.0,
}


# ── Data Collection ────────────────────────────────────────────────────────────

def get_cpu_usage() -> float:
    """Return CPU usage percentage."""
    if PSUTIL:
        return psutil.cpu_percent(interval=1)
    # Fallback: read /proc/stat
    def read_cpu():
        with open("/proc/stat") as f:
            parts = f.readline().split()
        idle = int(parts[4])
        total = sum(int(x) for x in parts[1:])
        return idle, total

    idle1, total1 = read_cpu()
    time.sleep(1)
    idle2, total2 = read_cpu()
    idle_delta  = idle2  - idle1
    total_delta = total2 - total1
    return round((1 - idle_delta / total_delta) * 100, 2) if total_delta else 0.0


def get_memory_usage() -> dict:
    """Return memory stats as a dict."""
    if PSUTIL:
        m = psutil.virtual_memory()
        return {
            "total_mb":  round(m.total / 1024 / 1024, 1),
            "used_mb":   round(m.used  / 1024 / 1024, 1),
            "free_mb":   round(m.available / 1024 / 1024, 1),
            "percent":   m.percent,
        }
    # Fallback: /proc/meminfo
    info = {}
    with open("/proc/meminfo") as f:
        for line in f:
            parts = line.split()
            if parts[0] in ("MemTotal:", "MemAvailable:", "MemFree:"):
                info[parts[0]] = int(parts[1])
    total = info.get("MemTotal:", 0)
    avail = info.get("MemAvailable:", info.get("MemFree:", 0))
    used  = total - avail
    return {
        "total_mb":  round(total / 1024, 1),
        "used_mb":   round(used  / 1024, 1),
        "free_mb":   round(avail / 1024, 1),
        "percent":   round(used / total * 100, 2) if total else 0,
    }


def get_disk_usage(path: str = "/") -> dict:
    """Return disk usage stats for the given path."""
    if PSUTIL:
        d = psutil.disk_usage(path)
        return {
            "path":      path,
            "total_gb":  round(d.total / 1024**3, 2),
            "used_gb":   round(d.used  / 1024**3, 2),
            "free_gb":   round(d.free  / 1024**3, 2),
            "percent":   d.percent,
        }
    # Fallback: df command
    result = subprocess.run(["df", "-B1", path], capture_output=True, text=True)
    parts  = result.stdout.splitlines()[1].split()
    total  = int(parts[1]); used = int(parts[2]); free = int(parts[3])
    return {
        "path":      path,
        "total_gb":  round(total / 1024**3, 2),
        "used_gb":   round(used  / 1024**3, 2),
        "free_gb":   round(free  / 1024**3, 2),
        "percent":   round(used / total * 100, 2) if total else 0,
    }


def get_top_processes(n: int = 5) -> list[dict]:
    """Return top N processes by CPU usage."""
    if PSUTIL:
        procs = []
        for p in psutil.process_iter(["pid", "name", "cpu_percent", "memory_percent"]):
            try:
                procs.append(p.info)
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                pass
        return sorted(procs, key=lambda x: x["cpu_percent"] or 0, reverse=True)[:n]
    # Fallback: ps command
    result = subprocess.run(
        ["ps", "aux", "--sort=-%cpu"],
        capture_output=True, text=True
    )
    lines = result.stdout.splitlines()[1:n+1]
    procs = []
    for line in lines:
        parts = line.split(None, 10)
        if len(parts) >= 11:
            procs.append({
                "pid":            int(parts[1]),
                "name":           parts[10][:30],
                "cpu_percent":    float(parts[2]),
                "memory_percent": float(parts[3]),
            })
    return procs


# ── Alert ──────────────────────────────────────────────────────────────────────

def check_alerts(cpu: float, mem: dict, disk: dict) -> list[str]:
    alerts = []
    if cpu >= THRESHOLDS["cpu"]:
        alerts.append(f"[ALERT] CPU usage critical: {cpu}% (threshold: {THRESHOLDS['cpu']}%)")
    if mem["percent"] >= THRESHOLDS["memory"]:
        alerts.append(f"[ALERT] Memory usage critical: {mem['percent']}% (threshold: {THRESHOLDS['memory']}%)")
    if disk["percent"] >= THRESHOLDS["disk"]:
        alerts.append(f"[ALERT] Disk usage critical: {disk['percent']}% (threshold: {THRESHOLDS['disk']}%)")
    return alerts


# ── Report ─────────────────────────────────────────────────────────────────────

def build_snapshot(cpu: float, mem: dict, disk: dict, procs: list) -> str:
    ts  = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    sep = "-" * 60
    lines = [
        f"\n{'=' * 60}",
        f"  SYSTEM SNAPSHOT  —  {ts}",
        f"{'=' * 60}",
        f"  CPU Usage    : {cpu}%"
        + (" ⚠ ALERT" if cpu >= THRESHOLDS["cpu"] else ""),
        sep,
        f"  Memory       : {mem['used_mb']} MB used / {mem['total_mb']} MB total  ({mem['percent']}%)"
        + (" ⚠ ALERT" if mem['percent'] >= THRESHOLDS['memory'] else ""),
        f"  Free Memory  : {mem['free_mb']} MB",
        sep,
        f"  Disk ({disk['path']})  : {disk['used_gb']} GB used / {disk['total_gb']} GB total  ({disk['percent']}%)"
        + (" ⚠ ALERT" if disk['percent'] >= THRESHOLDS['disk'] else ""),
        f"  Free Disk    : {disk['free_gb']} GB",
        sep,
        "  TOP PROCESSES BY CPU",
    ]
    for p in procs:
        lines.append(
            f"    PID {str(p.get('pid','?')):<7} "
            f"CPU: {str(p.get('cpu_percent', 0)):<6}%  "
            f"MEM: {str(round(p.get('memory_percent', 0), 1)):<5}%  "
            f"{str(p.get('name','unknown'))[:35]}"
        )
    return "\n".join(lines)


# ── Main ───────────────────────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(description="Linux System Monitor")
    parser.add_argument("--interval", type=int,   default=60,            help="Check interval in seconds (default: 60)")
    parser.add_argument("--logfile",  type=str,   default="monitor.log", help="Log file path")
    parser.add_argument("--once",     action="store_true",                help="Run once and exit")
    args = parser.parse_args()

    logging.basicConfig(
        filename=args.logfile,
        level=logging.INFO,
        format="%(asctime)s %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    print(f"[*] Linux System Monitor started")
    print(f"[*] Log file : {args.logfile}")
    print(f"[*] Interval : {args.interval}s  |  psutil: {'yes' if PSUTIL else 'no (using /proc fallback)'}")
    print(f"[*] Thresholds — CPU: {THRESHOLDS['cpu']}%  MEM: {THRESHOLDS['memory']}%  DISK: {THRESHOLDS['disk']}%")
    print("[*] Press Ctrl+C to stop\n")

    try:
        while True:
            cpu   = get_cpu_usage()
            mem   = get_memory_usage()
            disk  = get_disk_usage("/")
            procs = get_top_processes(5)

            snapshot = build_snapshot(cpu, mem, disk, procs)
            alerts   = check_alerts(cpu, mem, disk)

            print(snapshot)
            logging.info(snapshot)

            for alert in alerts:
                print(alert)
                logging.warning(alert)

            if args.once:
                break
            time.sleep(args.interval)

    except KeyboardInterrupt:
        print("\n[*] Monitor stopped.")


if __name__ == "__main__":
    main()
 