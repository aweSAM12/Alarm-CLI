# Alarm CLI Tool

A lightweight, user-friendly CLI tool built in Python to manage alarms directly from your terminal. The tool runs a background daemon persistent across system restarts, showing desktop notifications and playing custom audio files.

---

## Features

- **Add Alarms**: Support for absolute time (e.g. `10:00`, `18:30`) and relative offsets (e.g. `30s`, `10min`, `2hrs`).
  ```bash
  alarm add "10min" "Coffee break"
  ```
- **List Active Alarms**: View scheduled alarms, countdowns, and background status.
  ```bash
  alarm list
  ```
- **Edit Alarms**: Change the time of an active alarm.
  ```bash
  alarm edit "Coffee break" "15min"
  ```
- **Snooze Alarms**: Postpone active/firing alarms (defaults to 5 minutes).
  ```bash
  alarm snooze "Coffee break" "5min"
  ```
- **Cancel Alarms**: Stop and remove active alarms.
  ```bash
  alarm cancel "Coffee break"
  ```
- **Background Daemon**: Manage the persistent daemon background process via Click subcommands.
  ```bash
  alarm daemon [start/stop/status]
  ```

---

## Installation

### 1. Prerequisites
- Python 3.10 or higher.

### 2. Setup Virtual Environment
In your project directory, set up and activate a Python virtual environment:
```bash
# Create the environment
python3 -m venv venv

# Activate it
source venv/bin/activate
```

### 3. Install the Tool
Install the dependencies and the CLI tool in editable mode:
```bash
pip install -e .
```

---

## How to Run

1. **Start the background alarm daemon**:
   ```bash
   alarm daemon start
   ```
   *Note: On macOS, this automatically registers a LaunchAgent (`~/Library/LaunchAgents/com.alarm-cli.daemon.plist`) so the daemon starts automatically when you log in or restart.*

2. **Add your first alarm**:
   ```bash
   alarm add "5m" "Take a walk"
   ```

3. **Check remaining time**:
   ```bash
   alarm list
   ```

4. **Snooze or Cancel**:
   If you want to cancel the alarm:
   ```bash
   alarm cancel "Take a walk"
   ```
   Or snooze a recently fired or active alarm:
   ```bash
   alarm snooze "Take a walk" "10m"
   ```

5. **Stop the daemon**:
   ```bash
   alarm daemon stop
   ```

---

## Audio Configuration
By default, the tool outputs terminal beeps (`BEEP!`) when an alarm triggers. 
If you want a custom sound, simply add any `.mp3` or `.wav` file into the project folder or the `~/.alarm-cli/` directory. The daemon will automatically detect and play it when an alarm fires.
