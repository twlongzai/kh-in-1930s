#!/usr/bin/env python3
"""One per-user queue for Takao. Only workers of the same render may overlap."""
from contextlib import ExitStack
from datetime import datetime
import fcntl
import itertools
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time

from blender_load import Monitor

QUEUE = Path("/tmp") / f"kh-in-1930s-blender-{os.getuid()}"
INTERVAL = 5
STABLE_SECONDS = 60
DEFAULT_BIN = "/Applications/Blender.app/Contents/MacOS/Blender"
SAMPLE_ERRORS = (OSError, ValueError, subprocess.SubprocessError)


def headroom(load):
    return (load["pressure"] == "normal" and load["memory_pct"] < 75
            and load["cpu_pct"] < 75 and load["gpu_pct"] < 80)


def active_jobs():
    """Run under the dispatch lock. Blender inherits its lease if the launcher dies."""
    active = {}
    for path in QUEUE.glob("*.job"):
        with path.open("r") as slot:
            try:
                fcntl.flock(slot, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError:
                active[path.name] = slot.read()
            else:
                path.unlink()
    return active


def admit(group, limit, record, monitor, recovering=False):
    """Check and reserve atomically. Never sleep holding the dispatch lock."""
    previous = since = members = None
    while True:
        with (QUEUE / "dispatch").open("a") as dispatch:
            fcntl.flock(dispatch, fcntl.LOCK_EX)
            active = active_jobs()
            load = monitor.sample()
            now = time.monotonic()
            cooldown = QUEUE / "recover"
            if cooldown.exists() and not recovering:
                recovering = True
                since = None
            if members != active:
                since = None
                members = active
            growing = previous is not None and load["swap_mib"] > previous
            previous = load["swap_mib"]
            free = len(active) < limit and all(owner == group for owner in active.values())
            eligible = (free and not growing and headroom(load)
                        and not (active and load["awake"]))
            if not eligible:
                since = None
            elif since is None:
                since = now
            stable = 0 if since is None else now - since
            record("probe", **load, active=len(active), stable_seconds=round(stable, 1))
            wait = STABLE_SECONDS if active or recovering else 2 * INTERVAL
            if eligible and stable >= wait:
                cooldown.unlink(missing_ok=True)
                slot = (QUEUE / f"{os.getpid()}.job").open("x")
                fcntl.flock(slot, fcntl.LOCK_EX)
                slot.write(group)
                slot.flush()
                return slot, len(active) + 1, previous
        time.sleep(INTERVAL)


class Guard:
    """Release memory on retirement. Brief CPU/GPU contention can idle in place."""
    def __init__(self, rank, swap):
        self.rank = rank
        self.swap = swap
        self.rises = self.busy = self.warnings = 0
        self.memory_wait = 0
        self.paused = False
        self.since = None

    def action(self, load, now):
        self.rises = self.rises + 1 if load["swap_mib"] > self.swap else 0
        self.swap = load["swap_mib"]
        self.warnings = self.warnings + 1 if load["pressure"] != "normal" else 0
        saturated = load["cpu_pct"] >= 90 or load["gpu_pct"] >= 95
        self.busy = self.busy + 1 if saturated else 0
        if (load["memory_pct"] >= 90 or load["pressure"] == "critical"
                or self.warnings >= 3 or self.rises >= 3):
            return "retire"
        if self.rank > 1 and (load["awake"] or self.warnings or self.rises or self.busy >= 3):
            return "retire"
        # A single renderer can saturate an otherwise idle GPU. Keep it running
        # with the displays asleep. When awake, give the foreground a quiet window.
        if self.busy >= 3 and load["awake"]:
            self.paused = True
        if self.paused:
            # The idle scene may itself prevent memory from dropping below 75%.
            self.memory_wait = self.memory_wait + 1 if load["memory_pct"] >= 75 else 0
            if self.memory_wait >= 3:
                return "retire"
            if self.rises or not headroom(load):
                self.since = None
            elif self.since is None:
                self.since = now
            elif now - self.since >= STABLE_SECONDS:
                self.paused = False
                self.since = None
        return "pause" if self.paused else "run"


def remaining_args(args, pending):
    """Retain the original arguments and only reissue unfinished intervals."""
    command = args[:args.index("--") + 3]
    for _, run in itertools.groupby(enumerate(sorted(pending)), key=lambda pair: pair[1] - pair[0]):
        frames = [n for _, n in run]
        command.append(f"{frames[0]}-{frames[-1]}")
    return command


def main():
    args = sys.argv[1:]
    binary = os.environ.get("TAKAO_BLENDER_BIN") or DEFAULT_BIN
    if Path(binary).resolve().name == Path(__file__).name:
        raise SystemExit("TAKAO_BLENDER_BIN must point to Blender")
    script = Path(args[args.index("-P") + 1]).name if "-P" in args else "blender"
    params = args[args.index("--") + 1:] if "--" in args else []
    production = script == "render.py" and params[:1] == ["frames"]
    limit = int(os.environ.get("TAKAO_PRODUCTION_LIMIT", "1")) if production else 1
    if not 1 <= limit <= 3:
        raise SystemExit("TAKAO_PRODUCTION_LIMIT must be 1, 2 or 3")
    group = json.dumps([os.getppid(), str(Path.cwd()), script, limit])
    task = "production" if production else script
    if script == "render.py" and not production:
        task = "preview" if params[:1] == ["preview"] else "trial"
    job = dict(batch=str(Path.cwd()), task=task,
               launcher=os.getpid(), controller=os.getppid())
    logs = Path("logs")
    logs.mkdir(exist_ok=True)

    def record(event, **details):
        entry = dict(job, time=datetime.now().astimezone().isoformat(), event=event, **details)
        with (logs / "blender-queue.jsonl").open("a") as out:
            out.write(json.dumps(entry, ensure_ascii=False) + "\n")

    def blocked(message):
        record("blocked", error=message)
        print(message, file=sys.stderr, flush=True)
        raise SystemExit(os.EX_TEMPFAIL)

    pending = set()
    if production:
        sys.path.insert(0, str(Path.cwd() / "src"))
        if "TAKAO_FRAME_GATE" not in Path(args[args.index("-P") + 1]).read_text():
            blocked("This batch lacks frame-boundary control. Do not mix render versions.")
        from production import complete, source_stamp
        original = os.environ.get("TAKAO_SOURCE_STAMP") or source_stamp()
        for span in params[2:]:
            first, last = map(int, span.split("-"))
            pending.update(range(first, last + 1))

    QUEUE.mkdir(mode=0o700, exist_ok=True)
    if QUEUE.is_symlink() or QUEUE.stat().st_uid != os.getuid() or QUEUE.stat().st_mode & 0o077:
        raise SystemExit(f"Expected private user queue: {QUEUE}")
    monitor = Monitor()
    recovering = False
    no_progress = 0
    while True:
        job.pop("pid", None)
        record("queued", arguments=args)
        try:
            slot, rank, swap = admit(group, limit, record, monitor, recovering)
        except SAMPLE_ERRORS as exc:
            blocked(f"Cannot confirm system load. Blender not started: {exc}")
        with slot, tempfile.TemporaryDirectory(dir=QUEUE) as folder, ExitStack() as files:
            if production and original != source_stamp():
                blocked("Render inputs changed while queued. Verify the batch before resuming.")
            before = len(pending)
            gate = Path(folder)
            env = os.environ.copy()
            output = None
            if production:
                env["TAKAO_FRAME_GATE"] = str(gate)
                worker = env.pop("TAKAO_CYCLES_WORKER", None)
                if worker is not None:
                    output = files.enter_context((logs / f"cycles-{int(worker)}.log").open("a"))
                    print(datetime.now().isoformat(), binary, *args, file=output, flush=True)
            guard = Guard(rank, swap)
            action = "run"
            error = None
            try:
                child = subprocess.Popen([binary, *args], pass_fds=(slot.fileno(),), env=env,
                                         stdout=output, stderr=subprocess.STDOUT if output else None)
            except OSError as exc:
                record("launch-error", error=str(exc))
                raise
            with child:
                job["pid"] = child.pid
                record("start", rank=rank)
                while True:
                    try:
                        child.wait(timeout=INTERVAL)
                    except subprocess.TimeoutExpired:
                        pass
                    try:
                        load = monitor.sample()
                        if production and original != source_stamp():
                            error = "Render inputs changed during production"
                    except SAMPLE_ERRORS as exc:
                        error = str(exc)
                        record("telemetry-error", error=error)
                        load = {}
                    if production and child.poll() is None and action != "retire":
                        decision = "retire" if error else guard.action(load, time.monotonic())
                        if decision != action:
                            action = decision
                            if action == "run":
                                (gate / "pause").unlink(missing_ok=True)
                            else:
                                if action == "retire":
                                    with (QUEUE / "dispatch").open("a") as dispatch:
                                        fcntl.flock(dispatch, fcntl.LOCK_EX)
                                        (QUEUE / "recover").touch()
                                (gate / action).touch()
                            record(action, **load)
                    closed = sorted(n for n in pending if complete(n))
                    pending.difference_update(closed)
                    record("checkpoint", closed_frames=closed, **load)
                    if child.returncode is not None:
                        break
                record("end", returncode=child.returncode)
            if error:
                blocked(f"Check the queue before resuming: {error}")
            if child.returncode or not pending or not (gate / "yielded").is_file():
                return child.returncode
            no_progress = no_progress + 1 if len(pending) == before else 0
            if no_progress >= 3:
                blocked("Three consecutive yields without a completed frame. Check the load before retrying.")
            args = remaining_args(args, pending)
            recovering = True


if __name__ == "__main__":
    sys.exit(main())
