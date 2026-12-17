"""
Traffic history: saves a TomTom reading for every monitored road at a fixed
interval into SQLite, and answers "how congested is each hour of the day?".

History only grows while the backend is running.
"""
import os
import sqlite3
import threading
import time
from datetime import datetime

DB_PATH = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "data", "traffic_history.db"))
INTERVAL_MINUTES = 15

_db_lock = threading.Lock()
_collector_started = False


def _connect():
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    conn = sqlite3.connect(DB_PATH, timeout=10)
    conn.execute(
        """CREATE TABLE IF NOT EXISTS readings (
               ts REAL NOT NULL,
               hour INTEGER NOT NULL,
               weekday INTEGER NOT NULL,
               road TEXT NOT NULL,
               current_speed REAL,
               free_flow_speed REAL,
               speed_ratio REAL
           )"""
    )
    conn.execute("CREATE INDEX IF NOT EXISTS idx_readings_ts ON readings(ts)")
    return conn


def record(flow_data, when=None):
    """Store one reading per road from the /flow data. Returns rows written."""
    if not flow_data:
        return 0
    ts = when or time.time()
    local = datetime.fromtimestamp(ts)
    rows = [
        (ts, local.hour, local.weekday(), r["road"], r.get("currentSpeed"),
         r.get("freeFlowSpeed"), r.get("speedRatio"))
        for r in flow_data
    ]
    with _db_lock, _connect() as conn:
        conn.executemany("INSERT INTO readings VALUES (?, ?, ?, ?, ?, ?, ?)", rows)
    return len(rows)


def hourly_profile(days=7, road=None):
    """Average speed ratio and speed for each hour of the day over the last `days` days."""
    since = time.time() - days * 86400
    where, params = "ts >= ?", [since]
    if road:
        where += " AND road = ?"
        params.append(road)
    with _db_lock, _connect() as conn:
        by_hour = {
            hour: (ratio, speed, count)
            for hour, ratio, speed, count in conn.execute(
                f"""SELECT hour, AVG(speed_ratio), AVG(current_speed), COUNT(*)
                    FROM readings WHERE {where} GROUP BY hour""",
                params,
            )
        }
        total, first_ts, last_ts = conn.execute(
            f"SELECT COUNT(*), MIN(ts), MAX(ts) FROM readings WHERE {where}", params
        ).fetchone()
        roads = [r for (r,) in conn.execute("SELECT DISTINCT road FROM readings ORDER BY road")]

    hours = []
    for h in range(24):
        ratio, speed, count = by_hour.get(h, (None, None, 0))
        hours.append({
            "hour": h,
            "label": f"{h:02d}:00",
            # congestion % = how far below free-flow speed traffic is moving
            "congestion": round((1 - ratio) * 100, 1) if ratio is not None else None,
            "avg_speed": round(speed, 1) if speed is not None else None,
            "samples": count,
        })
    return {
        "days": days,
        "road": road or "",
        "interval_minutes": INTERVAL_MINUTES,
        "total_readings": total,
        "first_reading": first_ts,
        "last_reading": last_ts,
        "roads": roads,
        "hours": hours,
    }


def start_collector(fetch_flow, interval_minutes=INTERVAL_MINUTES):
    """Start a daemon thread that records fetch_flow() now and then every interval."""
    global _collector_started
    if _collector_started:
        return
    _collector_started = True

    def loop():
        while True:
            try:
                written = record(fetch_flow())
                print(f"[HISTORY] Saved {written} road readings")
            except Exception as exc:  # keep collecting even if one fetch fails
                print(f"[HISTORY] Reading failed: {exc}")
            time.sleep(interval_minutes * 60)

    threading.Thread(target=loop, name="traffic-history", daemon=True).start()
