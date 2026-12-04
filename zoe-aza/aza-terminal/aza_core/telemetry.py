"""
Non-blocking NextOS Telemetry Collector, GUI control, and Workspace Inventory.
"""

from __future__ import annotations

import asyncio
import glob
import os
import re
import shutil
import time
from pathlib import Path
from typing import Any

from . import (
    BadRequestError,
    build_subprocess_env,
    find_agy_config,
    find_nextos_bin,
    find_nextos_demo_bin,
    get_workspace_dir,
    strip_ansi,
)

# Memoized static OS metadata (never re-read on every poll)
def _load_os_name() -> str:
    try:
        for line in Path("/etc/os-release").read_text(errors="ignore").splitlines():
            if line.startswith("PRETTY_NAME="):
                return line.split("=", 1)[1].strip().strip('"') or "Linux"
    except OSError:
        pass
    return "Linux"


_OS_NAME = _load_os_name()
_UNAME = os.uname()
_PAGE_SIZE_KB = os.sysconf("SC_PAGE_SIZE") // 1024

_svc_cache: dict[str, Any] = {"ts": 0.0, "running": 0, "failed": 0}
_tel_cache: dict[str, Any] = {"ts": 0.0, "data": None}
_tel_lock = asyncio.Lock()

TELEMETRY_TTL_SEC = 1.5
SERVICE_TTL_SEC = 6.0


def _read_first_line(path: str, default: str = "") -> str:
    try:
        with open(path, "r", encoding="utf-8", errors="ignore") as f:
            return f.readline().strip()
    except OSError:
        return default


async def _get_systemd_counts() -> tuple[int, int]:
    now = time.monotonic()
    if now - _svc_cache["ts"] < SERVICE_TTL_SEC:
        return _svc_cache["running"], _svc_cache["failed"]
    try:
        p1 = await asyncio.create_subprocess_exec(
            "systemctl", "list-units", "--type=service", "--state=running", "--no-pager", "--no-legend",
            stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.DEVNULL,
        )
        out1, _ = await asyncio.wait_for(p1.communicate(), timeout=5)
        p2 = await asyncio.create_subprocess_exec(
            "systemctl", "--failed", "--no-pager", "--no-legend",
            stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.DEVNULL,
        )
        out2, _ = await asyncio.wait_for(p2.communicate(), timeout=5)
        running = len([l for l in out1.decode(errors="ignore").splitlines() if l.strip()])
        failed = len([l for l in out2.decode(errors="ignore").splitlines() if l.strip()])
        _svc_cache.update({"ts": now, "running": running, "failed": failed})
        return running, failed
    except Exception:
        return _svc_cache["running"], _svc_cache["failed"]


def collect_telemetry_sync(
    active_sessions: int = 0,
    svc_run: int = 0,
    svc_fail: int = 0,
) -> dict[str, Any]:
    load_parts = _read_first_line("/proc/loadavg", "0 0 0").split()[:3]
    try:
        uptime_secs = int(float(_read_first_line("/proc/uptime", "0").split()[0]))
    except (ValueError, IndexError):
        uptime_secs = 0
    days, rem = divmod(uptime_secs, 86400)
    hours, rem = divmod(rem, 3600)
    mins = rem // 60
    uptime_str = f"{days}d {hours}h {mins}m" if days else (f"{hours}h {mins}m" if hours else f"{mins}m")

    mem: dict[str, int] = {}
    try:
        for line in Path("/proc/meminfo").read_text(errors="ignore").splitlines():
            parts = line.split()
            if len(parts) >= 2:
                mem[parts[0].rstrip(":")] = int(parts[1])
    except (OSError, ValueError):
        pass
    mem_total_kb = mem.get("MemTotal", 1)
    mem_avail_kb = mem.get("MemAvailable", 0)
    mem_used_kb = max(0, mem_total_kb - mem_avail_kb)
    mem_pct = round(mem_used_kb * 100 / mem_total_kb, 1) if mem_total_kb else 0.0

    zram: dict[str, Any] = {
        "active": False,
        "label": "inactive",
        "ratio": 0.0,
        "orig_mb": 0.0,
        "compr_mb": 0.0,
    }
    mm_stat = _read_first_line("/sys/block/zram0/mm_stat")
    if mm_stat:
        parts = mm_stat.split()
        orig = int(parts[0])
        compr = int(parts[1]) if len(parts) > 1 else 0
        algo_raw = _read_first_line("/sys/block/zram0/comp_algorithm", "zram")
        m = re.search(r"\[([^\]]+)\]", algo_raw)
        algo = m.group(1) if m else "zram"
        ratio = round(orig / compr, 2) if compr > 0 else 0.0
        zram = {
            "active": True,
            "algo": algo,
            "orig_mb": round(orig / 1048576, 2),
            "compr_mb": round(compr / 1048576, 2),
            "ratio": ratio,
            "label": (
                f"{algo} {orig / 1048576:.1f} -> {compr / 1048576:.1f} MiB ({ratio:.1f}x)"
                if compr > 0
                else f"{algo} ready (0 MiB)"
            ),
        }

    st = os.statvfs("/")
    disk_total = st.f_blocks * st.f_frsize
    disk_free = st.f_bavail * st.f_frsize
    disk_used = max(0, disk_total - st.f_bfree * st.f_frsize)
    disk_pct = round(disk_used * 100 / disk_total, 1) if disk_total else 0.0

    tuning = {
        "swappiness": _read_first_line("/proc/sys/vm/swappiness", "?"),
        "page_cluster": _read_first_line("/proc/sys/vm/page-cluster", "?"),
        "vfs_cache_pressure": _read_first_line("/proc/sys/vm/vfs_cache_pressure", "?"),
        "tcp_cc": _read_first_line("/proc/sys/net/ipv4/tcp_congestion_control", "?"),
    }

    os_pss_kb = 0
    weston_on = False
    pulse_on = False
    zombies = 0
    procs: list[dict[str, Any]] = []

    for p in glob.glob("/proc/[0-9]*"):
        try:
            pid = int(p.rsplit("/", 1)[1])
            comm = _read_first_line(f"{p}/comm")
            if comm == "weston":
                weston_on = True
            elif comm == "pulseaudio":
                pulse_on = True

            stat_line = _read_first_line(f"{p}/stat")
            if stat_line:
                after = stat_line.rsplit(")", 1)[1].split()
                state = after[0]
                if state == "Z" and comm != "xdg-open":
                    zombies += 1
                rss_pages = int(after[21]) if len(after) > 21 else 0
                rss_mb = round(rss_pages * _PAGE_SIZE_KB / 1024, 1)
                if rss_mb >= 1.0:
                    procs.append({"pid": pid, "comm": comm, "rss_mb": rss_mb})

            if comm not in ("agy", "python3"):
                with open(f"{p}/smaps_rollup", "r", errors="ignore") as sf:
                    for line in sf:
                        if line.startswith("Pss:"):
                            os_pss_kb += int(line.split()[1])
                            break
        except Exception:
            continue

    procs.sort(key=lambda x: x["rss_mb"], reverse=True)

    return {
        "os": _OS_NAME,
        "arch": _UNAME.machine,
        "kernel": _UNAME.release,
        "uptime": uptime_str,
        "load": " ".join(load_parts),
        "ram": {
            "used_mb": round(mem_used_kb / 1024, 1),
            "total_mb": round(mem_total_kb / 1024, 1),
            "pct": mem_pct,
            "os_pss_mb": round(os_pss_kb / 1024, 1),
        },
        "zram": zram,
        "disk": {
            "used_gb": round(disk_used / (1024**3), 2),
            "total_gb": round(disk_total / (1024**3), 2),
            "free_gb": round(disk_free / (1024**3), 2),
            "pct": disk_pct,
        },
        "tuning": tuning,
        "services": {"running": svc_run, "failed": svc_fail, "zombies": zombies},
        "gui": {"weston": weston_on, "pulseaudio": pulse_on},
        "top_procs": procs[:6],
        "active_sessions": active_sessions,
        "timestamp": time.time(),
    }


def invalidate_telemetry_cache() -> None:
    _tel_cache["ts"] = 0.0
    _tel_cache["data"] = None


async def collect_telemetry(active_sessions: int = 0, force_refresh: bool = False) -> dict[str, Any]:
    async with _tel_lock:
        now = time.monotonic()
        cached = _tel_cache.get("data")
        if not force_refresh and cached is not None and (now - _tel_cache["ts"]) < TELEMETRY_TTL_SEC:
            snap = dict(cached)
            snap["active_sessions"] = active_sessions
            return snap

        svc_run, svc_fail = await _get_systemd_counts()
        data = await asyncio.to_thread(collect_telemetry_sync, active_sessions, svc_run, svc_fail)
        _tel_cache["ts"] = time.monotonic()
        _tel_cache["data"] = data
        return dict(data)


async def run_gui_action(action: str, active_sessions: int = 0) -> dict[str, Any]:
    if action not in ("on", "off", "status"):
        raise BadRequestError("Invalid action: expected on, off, or status")
    nextos_bin = find_nextos_bin()
    if not Path(nextos_bin).is_file() and not shutil.which(nextos_bin):
        invalidate_telemetry_cache()
        telemetry = await collect_telemetry(active_sessions=active_sessions, force_refresh=True)
        return {
            "action": action,
            "available": False,
            "output": f"nextos CLI not installed on this host ({nextos_bin})",
            "telemetry": telemetry,
        }
    proc = await asyncio.create_subprocess_exec(
        nextos_bin, "gui", action,
        env=build_subprocess_env(),
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.STDOUT,
    )
    out, _ = await asyncio.wait_for(proc.communicate(), timeout=20)
    invalidate_telemetry_cache()
    telemetry = await collect_telemetry(active_sessions=active_sessions, force_refresh=True)
    return {
        "action": action,
        "available": True,
        "output": strip_ansi(out.decode("utf-8", errors="replace")).strip(),
        "telemetry": telemetry,
    }


def collect_workspace_inventory_sync() -> dict[str, Any]:
    ws_dir = get_workspace_dir()
    projects: list[dict[str, Any]] = []
    if ws_dir.is_dir():
        try:
            entries = sorted(ws_dir.iterdir(), key=lambda p: p.name.lower())
        except OSError:
            entries = []
        for entry in entries:
            if entry.name.startswith(".") or not entry.is_dir():
                continue
            file_count = 0
            try:
                for root, dirs, files in os.walk(entry, followlinks=False):
                    dirs[:] = [d for d in dirs if not d.startswith(".") and d != "__pycache__"]
                    file_count += len([f for f in files if not f.startswith(".")])
                    if file_count > 10000:
                        break
            except OSError:
                pass
            projects.append({
                "name": entry.name,
                "path": str(entry),
                "files": file_count,
            })

    agy_bin, _ = find_agy_config()
    nextos_bin = find_nextos_bin()
    nextos_demo_bin = find_nextos_demo_bin()
    tools = {
        "agy": bool(Path(agy_bin).is_file() or shutil.which(agy_bin)),
        "nextos": bool(Path(nextos_bin).is_file() or shutil.which(nextos_bin)),
        "nextos_demo": bool(Path(nextos_demo_bin).is_file() or shutil.which(nextos_demo_bin)),
        "nextos_bench": Path("/usr/local/lib/nextos/nextos-bench").is_file(),
        "gcc": bool(shutil.which("gcc")),
    }
    return {
        "workspace": str(ws_dir),
        "projects": projects,
        "tools": tools,
    }


async def collect_workspace_inventory() -> dict[str, Any]:
    return await asyncio.to_thread(collect_workspace_inventory_sync)


__all__ = [
    "TELEMETRY_TTL_SEC",
    "collect_telemetry",
    "collect_telemetry_sync",
    "collect_workspace_inventory",
    "collect_workspace_inventory_sync",
    "invalidate_telemetry_cache",
    "run_gui_action",
]
