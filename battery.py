#!/usr/bin/env python3
"""iBatteryAnalyzer - log and analyze MacBook battery drain over time."""

import argparse
import re
import shutil
import sqlite3
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

DEFAULT_DB = Path.home() / ".ibatteryanalyzer" / "battery.db"
PMSET_RE = re.compile(r"(\d+)%;\s*([\w ]+?);\s*(\S+ remaining|\(no estimate\)|[^;\n]*)")


# --------------------------------------------------------------------------- #
# Battery reading
# --------------------------------------------------------------------------- #
def read_battery():
    """Return (percent:int, state:str) from `pmset -g batt`."""
    try:
        out = subprocess.run(
            ["pmset", "-g", "batt"], capture_output=True, text=True, check=True
        ).stdout
    except (FileNotFoundError, subprocess.CalledProcessError) as e:
        sys.exit(f"Could not run pmset (macOS only): {e}")

    m = PMSET_RE.search(out)
    if not m:
        sys.exit(f"No battery found in pmset output:\n{out}")
    return int(m.group(1)), m.group(2).strip()


# --------------------------------------------------------------------------- #
# Storage
# --------------------------------------------------------------------------- #
def connect(db_path):
    db_path = Path(db_path)
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(db_path)
    conn.execute(
        """CREATE TABLE IF NOT EXISTS battery (
               id      INTEGER PRIMARY KEY AUTOINCREMENT,
               ts      TEXT    NOT NULL,
               percent INTEGER NOT NULL,
               state   TEXT
           )"""
    )
    return conn


def record(conn):
    percent, state = read_battery()
    ts = datetime.now().isoformat(timespec="seconds")
    conn.execute(
        "INSERT INTO battery (ts, percent, state) VALUES (?, ?, ?)", (ts, percent, state)
    )
    conn.commit()
    return ts, percent, state


def last_reading(conn):
    return conn.execute(
        "SELECT ts, percent, state FROM battery ORDER BY id DESC LIMIT 1"
    ).fetchone()


# --------------------------------------------------------------------------- #
# Notifications
# --------------------------------------------------------------------------- #
def notify(message, title="iBatteryAnalyzer"):
    print(message)
    try:
        from pync import Notifier  # optional dependency

        Notifier.notify(message, title=title)
        return
    except ImportError:
        pass
    if shutil.which("osascript"):
        safe = message.replace('"', '\\"').replace("\n", " — ")
        subprocess.run(
            ["osascript", "-e", f'display notification "{safe}" with title "{title}"'],
            check=False,
        )


# --------------------------------------------------------------------------- #
# Analysis
# --------------------------------------------------------------------------- #
def fmt_delta(seconds):
    seconds = int(seconds)
    h, rem = divmod(seconds, 3600)
    m, s = divmod(rem, 60)
    return f"{h}h {m}m" if h else f"{m}m {s}s"


def describe_change(prev, now_percent, now_ts):
    prev_ts, prev_percent, _ = prev
    elapsed = (now_ts - datetime.fromisoformat(prev_ts)).total_seconds()
    diff = now_percent - prev_percent
    msg = f"Battery {prev_percent}% → {now_percent}% ({diff:+d}%) over {fmt_delta(elapsed)}"
    if elapsed >= 60 and diff != 0:
        rate = diff / (elapsed / 3600)
        msg += f"  [{rate:+.1f}%/h]"
        if rate < 0:
            msg += f", ~{fmt_delta(now_percent / -rate * 3600)} left at this rate"
    return msg


# --------------------------------------------------------------------------- #
# Commands
# --------------------------------------------------------------------------- #
def cmd_add(conn, _args):
    ts, percent, state = record(conn)
    print(f"Recorded {percent}% ({state}) at {ts}")


def cmd_compare(conn, _args):
    prev = last_reading(conn)
    if prev is None:
        notify("No saved readings to compare against. Run `add` first.")
        return
    percent, _ = read_battery()
    notify(describe_change(prev, percent, datetime.now()))


def cmd_monitor(conn, args):
    print(f"Monitoring every {args.interval} min. Ctrl+C to stop.")
    try:
        record(conn)
        while True:
            time.sleep(args.interval * 60)
            prev = last_reading(conn)          # compare against the PREVIOUS reading
            ts, percent, _ = record(conn)      # ...then store the new one
            notify(describe_change(prev, percent, datetime.fromisoformat(ts)))
    except KeyboardInterrupt:
        print("\nStopped.")


def cmd_history(conn, args):
    rows = conn.execute(
        "SELECT ts, percent, state FROM battery ORDER BY id DESC LIMIT ?", (args.limit,)
    ).fetchall()
    if not rows:
        print("No readings yet.")
        return
    for ts, percent, state in reversed(rows):
        bar = "█" * (percent // 5)
        print(f"{ts}  {percent:3d}%  {bar:<20}  {state or ''}")


def cmd_clear(conn, args):
    if not args.yes and input("Delete all readings? [y/N] ").lower() != "y":
        print("Cancelled.")
        return
    conn.execute("DELETE FROM battery")
    conn.commit()
    print("All readings deleted.")


def interactive(conn):
    menu = {
        "1": ("Add the current battery status", cmd_add),
        "2": ("Compare with the last saved reading", cmd_compare),
        "3": ("Monitor every 10 minutes", cmd_monitor),
        "4": ("Show history", cmd_history),
        "5": ("Clear all readings", cmd_clear),
    }
    for k, (label, _) in menu.items():
        print(f"{k} - {label}")
    choice = input("Any other key to exit: ").strip()
    if choice in menu:
        menu[choice][1](conn, argparse.Namespace(interval=10, limit=20, yes=False))


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--db", default=DEFAULT_DB, help=f"database path (default: {DEFAULT_DB})")
    sub = p.add_subparsers(dest="cmd")
    sub.add_parser("add", help="record the current battery level")
    sub.add_parser("compare", help="compare current level with the last saved reading")
    m = sub.add_parser("monitor", help="record periodically and report drain rate")
    m.add_argument("-i", "--interval", type=float, default=10, help="minutes (default 10)")
    h = sub.add_parser("history", help="show recent readings")
    h.add_argument("-n", "--limit", type=int, default=20)
    c = sub.add_parser("clear", help="delete all readings")
    c.add_argument("-y", "--yes", action="store_true", help="skip confirmation")
    args = p.parse_args(argv)

    commands = {
        "add": cmd_add, "compare": cmd_compare, "monitor": cmd_monitor,
        "history": cmd_history, "clear": cmd_clear,
    }
    conn = connect(args.db)
    try:
        if args.cmd:
            commands[args.cmd](conn, args)
        else:
            interactive(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
