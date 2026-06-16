import os
import sys
import time
import json
import subprocess
import signal
from datetime import datetime
from threading import Thread
from alarm.storage import load_data, save_data, DB_DIR
from alarm.notifier import notify_user, play_alarm_sound

PLIST_LABEL = "com.alarm-cli.daemon"
PLIST_PATH = os.path.expanduser(f"~/Library/LaunchAgents/{PLIST_LABEL}.plist")
PID_PATH = os.path.join(DB_DIR, "daemon.pid")
LOG_PATH = os.path.join(DB_DIR, "daemon.log")

def get_launchd_plist_content() -> str:
    # Get the python interpreter and the absolute path to this daemon file
    python_bin = sys.executable
    daemon_module = "alarm.daemon"
    
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
    <key>Label</key>
    <string>{PLIST_LABEL}</string>
    <key>ProgramArguments</key>
    <array>
        <string>{python_bin}</string>
        <string>-u</string>
        <string>-m</string>
        <string>{daemon_module}</string>
        <string>run</string>
    </array>
    <key>RunAtLoad</key>
    <true/>
    <key>KeepAlive</key>
    <true/>
    <key>StandardOutPath</key>
    <string>{LOG_PATH}</string>
    <key>StandardErrorPath</key>
    <string>{LOG_PATH}</string>
</dict>
</plist>
"""

def trigger_alarm_async(alarm: dict):
    # Set subtitle with the alarm time
    fire_dt = datetime.fromisoformat(alarm["fire_at"])
    subtitle = f"Scheduled for {fire_dt.strftime('%H:%M')}"
    
    # Run notification and play sound in background
    notify_user("Alarm CLI", subtitle, alarm["name"])
    # Play sound a few times or once
    for _ in range(3):
        play_alarm_sound()
        time.sleep(1)

def check_and_trigger_alarms():
    data = load_data()
    now = datetime.now()
    changed = False
    
    for alarm in data["alarms"]:
        if alarm["status"] == "active":
            fire_at = datetime.fromisoformat(alarm["fire_at"])
            if fire_at <= now:
                alarm["status"] = "fired"
                changed = True
                
                # Trigger the alarm asynchronously so we don't block the daemon check loop
                t = Thread(target=trigger_alarm_async, args=(alarm,))
                t.daemon = True
                t.start()
                
    if changed:
        save_data(data)

def run_daemon_loop():
    # Write current PID
    os.makedirs(DB_DIR, exist_ok=True)
    with open(PID_PATH, 'w') as f:
        f.write(str(os.getpid()))
        
    print(f"[{datetime.now()}] Alarm daemon started (PID {os.getpid()})...")
    
    # Loop checking alarms
    try:
        while True:
            check_and_trigger_alarms()
            time.sleep(5)
    except (KeyboardInterrupt, SystemExit):
        print(f"[{datetime.now()}] Daemon shutting down...")
    finally:
        if os.path.exists(PID_PATH):
            try:
                os.remove(PID_PATH)
            except Exception:
                pass

def get_uid() -> str:
    try:
        return subprocess.check_output(["id", "-u"]).decode().strip()
    except Exception:
        return "501"  # Default fallback if id command fails

def is_daemon_running() -> bool:
    if os.path.exists(PID_PATH):
        try:
            with open(PID_PATH, 'r') as f:
                pid = int(f.read().strip())
            # Check if PID is active
            os.kill(pid, 0)
            return True
        except (ValueError, OSError):
            return False
    return False

def start_daemon_service() -> bool:
    # 1. Ensure plist directory exists
    os.makedirs(os.path.dirname(PLIST_PATH), exist_ok=True)
    
    # 2. Write the plist file
    plist_content = get_launchd_plist_content()
    with open(PLIST_PATH, 'w') as f:
        f.write(plist_content)
        
    # 3. Load agent via launchctl
    uid = get_uid()
    # Big Sur/Monterey/Ventura/Sonoma launchctl bootstrap/bootout syntax
    try:
        # Unload first just in case
        subprocess.run(
            ["launchctl", "bootout", f"gui/{uid}", PLIST_PATH],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL
        )
    except Exception:
        pass
        
    try:
        res = subprocess.run(
            ["launchctl", "bootstrap", f"gui/{uid}", PLIST_PATH],
            capture_output=True,
            text=True
        )
        if res.returncode == 0:
            return True
        else:
            # Fallback to load/unload
            res2 = subprocess.run(["launchctl", "load", PLIST_PATH], capture_output=True, text=True)
            return res2.returncode == 0
    except Exception:
        # Fallback to load/unload
        try:
            subprocess.run(["launchctl", "unload", PLIST_PATH], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            res = subprocess.run(["launchctl", "load", PLIST_PATH], capture_output=True, text=True)
            return res.returncode == 0
        except Exception:
            return False

def stop_daemon_service() -> bool:
    uid = get_uid()
    success = False
    
    # Try bootout
    try:
        res = subprocess.run(
            ["launchctl", "bootout", f"gui/{uid}", PLIST_PATH],
            capture_output=True,
            text=True
        )
        if res.returncode == 0:
            success = True
    except Exception:
        pass
        
    # Try unload fallback
    if not success:
        try:
            res = subprocess.run(["launchctl", "unload", PLIST_PATH], capture_output=True, text=True)
            success = (res.returncode == 0)
        except Exception:
            pass
            
    # Clean up PLIST file and PID file if they exist
    if os.path.exists(PLIST_PATH):
        try:
            os.remove(PLIST_PATH)
        except Exception:
            pass
            
    if os.path.exists(PID_PATH):
        try:
            with open(PID_PATH, 'r') as f:
                pid = int(f.read().strip())
            os.kill(pid, signal.SIGTERM)
            os.remove(PID_PATH)
        except Exception:
            pass
            
    return success

if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "run":
        run_daemon_loop()
    else:
        # If run directly without args, default to loop
        run_daemon_loop()
