"""Tiny helper the LPR scripts use to report progress to the backend."""
import json
import os
import time


def write_progress(path, stage, percent, **extra):
    """Atomically write {"stage", "percent", "updated", ...extra} to path (no-op if path is empty)."""
    if not path:
        return
    payload = {"stage": stage, "percent": round(float(percent), 1), "updated": time.time(), **extra}
    tmp = f"{path}.tmp"
    try:
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(payload, f)
        os.replace(tmp, path)
    except OSError:
        pass  # progress is best-effort; never fail the job because of it
