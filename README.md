# iBatteryAnalyzer

A small macOS command-line tool that logs your MacBook's battery level to a local SQLite database and tells you how fast it's draining.

```
$ python3 battery.py compare
Battery 80% → 70% (-10%) over 1h 0m  [-10.0%/h], ~7h 0m left at this rate
```

## Features

- **Record** the current battery level and charging state
- **Compare** the current level with the last saved reading
- **Monitor** at a fixed interval, with a desktop notification showing the drain rate (%/hour) and estimated time left
- **History** of recent readings with a simple bar chart
- No setup step: the database is created on first run

## Requirements

- macOS (reads battery info from `pmset`)
- Python 3.8+
- Optional: [`pync`](https://github.com/SeTeM/pync) for richer notifications. Without it, the built-in macOS notifications are used via `osascript`.

## Installation

```bash
git clone https://github.com/varunvd/iBatteryAnalyzer.git
cd iBatteryAnalyzer
pip3 install -r requirements.txt   # optional, installs pync
```

## Usage

Run with no arguments for an interactive menu:

```bash
python3 battery.py
```

```
1 - Add the current battery status
2 - Compare with the last saved reading
3 - Monitor every 10 minutes
4 - Show history
5 - Clear all readings
Any other key to exit:
```

Or call a command directly:

| Command | What it does |
| --- | --- |
| `python3 battery.py add` | Record the current level |
| `python3 battery.py compare` | Compare now with the last saved reading |
| `python3 battery.py monitor -i 10` | Record every 10 minutes and notify the drain rate (Ctrl+C to stop) |
| `python3 battery.py history -n 20` | Show the 20 most recent readings |
| `python3 battery.py clear` | Delete all readings (asks first; `-y` to skip) |

Example `history` output:

```
2026-12-16T09:00:00  100%  ████████████████████  charged
2026-12-16T10:00:00   91%  ██████████████████    discharging
2026-12-16T11:00:00   80%  ████████████████      discharging
```

## Data

Readings are stored in `~/.ibatteryanalyzer/battery.db`. Use `--db PATH` before the command to use a different file:

```bash
python3 battery.py --db ./work.db add
```

The `battery` table has one row per reading: `id`, `ts` (ISO timestamp), `percent` and `state`.
