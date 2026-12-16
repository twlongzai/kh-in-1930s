"""Aggregate macOS load for the Blender queue. No app, window or media inspection."""
import ctypes as ct
import math
import os
import re
import subprocess
import time


def _read(*args):
    return subprocess.check_output(args, text=True, timeout=2,
                                   env={**os.environ, "LC_ALL": "C"})


def _memory():
    total, flag, swap = _read("/usr/sbin/sysctl", "-n", "hw.memsize",
                              "kern.memorystatus_vm_pressure_level", "vm.swapusage").splitlines()
    pressure = {"1": "normal", "2": "warning", "4": "critical"}.get(flag.strip())
    used = re.search(r"\bused\s*=\s*([0-9]+(?:\.[0-9]+)?)\s*([KMGT])\b", swap)
    if not pressure or not used or int(total) <= 0:
        raise ValueError("Missing or invalid memory pressure, capacity or swap usage")
    mib = float(used[1]) * 1024 ** ("KMGT".index(used[2]) - 1)
    stats = _read("/usr/bin/vm_stat")
    size = re.search(r"page size of (\d+) bytes", stats)
    if not size or int(size[1]) <= 0 or not math.isfinite(mib):
        raise ValueError("Invalid page size or swap usage")
    # Estimate resident use without the file cache. Keep purgeable anonymous
    # pages and count the compressor's physical size, not the pages stored in it.
    pages = 0
    for label in ("Anonymous pages", "Pages wired down", "Pages occupied by compressor"):
        match = re.search(rf"^{label}:\s*(\d+)\.?\s*$", stats, re.M)
        if not match:
            raise ValueError(f"Missing vm_stat field: {label}")
        pages += int(match[1])
    pct = 100 * pages * int(size[1]) / int(total)
    if not 0 < pct <= 100:
        raise ValueError("Inconsistent physical memory counters")
    return pressure, mib, pct


def _ticks():
    lib = ct.CDLL("/usr/lib/libSystem.B.dylib")
    task = ct.c_uint32.in_dll(lib, "mach_task_self_")
    try:
        read = lib.host_statistics
        release = lib.mach_port_deallocate
        host = lib.mach_host_self()
    except AttributeError as exc:
        raise OSError("Mach CPU counters unavailable") from exc
    values = (ct.c_uint32 * 4)()  # user, system, idle, nice
    count = ct.c_uint32(len(values))
    try:
        if read(host, 3, values, ct.byref(count)) or count.value != len(values):
            raise OSError("Cannot read HOST_CPU_LOAD_INFO")
        return tuple(values)
    finally:
        release(task, host)


def _gpu():
    data = _read("/usr/sbin/ioreg", "-r", "-c", "IOAccelerator", "-d", "1", "-l")
    values = re.findall(r'"Device Utilization %"\s*=\s*(\d+(?:\.\d+)?)(?=[,}\s]|$)', data)
    if not values or len(values) != data.count('"Device Utilization %"'):
        raise ValueError("Missing GPU utilization")
    peak = max(map(float, values))
    if peak > 100:
        raise ValueError("Invalid GPU utilization")
    return peak


def _awake():
    # Video can run for hours without any input. Protect every awake display.
    try:
        cg = ct.CDLL("/System/Library/Frameworks/CoreGraphics.framework/CoreGraphics")
        ids = (ct.c_uint32 * 32)()
        count = ct.c_uint32()
        error = cg.CGGetOnlineDisplayList(len(ids), ids, ct.byref(count))
        if error or not 0 < count.value < len(ids):
            return True
        return any(cg.CGDisplayIsAsleep(i) != 1 for i in ids[:count.value])
    except (AttributeError, OSError, ValueError, ct.ArgumentError):
        return True


class Monitor:
    def __init__(self):
        self.previous = None

    def sample(self):
        if self.previous is None:
            self.previous = _ticks()
            time.sleep(0.1)
        current = _ticks()
        # Mach may cache the same counters for nearly a second, especially
        # across consecutive Blender jobs. Wait for a fresh sample for up
        # to two seconds. Stale counters still prevent dispatch.
        for _ in range(10):
            if current != self.previous:
                break
            time.sleep(0.2)
            current = _ticks()
        delta = [(b - a) % (1 << 32) for a, b in zip(self.previous, current)]
        self.previous = current
        if not sum(delta):
            raise ValueError("No change in CPU ticks")
        busy = 100 * (sum(delta) - delta[2]) / sum(delta)
        pressure, swap, memory = _memory()
        return dict(pressure=pressure, swap_mib=swap, memory_pct=memory,
                    cpu_pct=busy, gpu_pct=_gpu(), awake=_awake())
