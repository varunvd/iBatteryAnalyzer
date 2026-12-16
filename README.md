# iBatteryAnalyzer

A small macOS command-line tool that logs your MacBook's battery level to a local SQLite database and reports how fast it's draining.

![screen shot 2016-07-14 at 9 11 48 pm](https://cloud.githubusercontent.com/assets/13330779/16846039/9390aca4-4a08-11e6-8499-dbcf137ad5f2.png)

## Requirements

- macOS (uses `pmset`)
- Python 3.8+
- Optional: `pip install pync` for richer notifications (falls back to `osascript` otherwise)

## Usage

```bash
python3 battery.py              # interactive menu
python3 battery.py add          # record the current level
python3 battery.py compare      # compare now vs. last saved reading
python3 battery.py monitor -i 10  # record every 10 min, notify drain rate + time left
python3 battery.py history -n 20  # show recent readings
python3 battery.py clear        # delete all readings (asks first; -y to skip)
```

Readings are stored in `~/.ibatteryanalyzer/battery.db` (override with `--db PATH`). The database is created automatically.
