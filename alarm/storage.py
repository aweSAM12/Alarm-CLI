import os
import json
import uuid
from datetime import datetime, timedelta
import re
from typing import List, Dict, Optional

DB_DIR = os.path.expanduser("~/.alarm-cli")
DB_PATH = os.path.join(DB_DIR, "alarms.json")

def ensure_db_exists():
    if not os.path.exists(DB_DIR):
        os.makedirs(DB_DIR, exist_ok=True)
    if not os.path.exists(DB_PATH):
        with open(DB_PATH, 'w') as f:
            json.dump({"alarms": []}, f, indent=4)

def load_data() -> dict:
    ensure_db_exists()
    try:
        with open(DB_PATH, 'r') as f:
            return json.load(f)
    except Exception:
        return {"alarms": []}

def save_data(data: dict):
    ensure_db_exists()
    with open(DB_PATH, 'w') as f:
        json.dump(data, f, indent=4)

def parse_time_input(time_str: str) -> datetime:
    """
    Parses inputs like '10:00', '10min', '2hrs' and returns the target datetime.
    """
    time_str = time_str.strip().lower()
    now = datetime.now()

    # Match absolute HH:MM format
    hh_mm_match = re.match(r"^(\d{1,2}):(\d{2})$", time_str)
    if hh_mm_match:
        hour = int(hh_mm_match.group(1))
        minute = int(hh_mm_match.group(2))
        if not (0 <= hour <= 23 and 0 <= minute <= 59):
            raise ValueError("Invalid time: hours must be 0-23 and minutes 0-59.")
        
        target = now.replace(hour=hour, minute=minute, second=0, microsecond=0)
        if target <= now:
            # If the time has already passed today, set it for tomorrow
            target += timedelta(days=1)
        return target

    # Match relative minutes
    min_match = re.match(r"^(\d+)\s*(m|min|mins|minute|minutes)$", time_str)
    if min_match:
        minutes = int(min_match.group(1))
        return now + timedelta(minutes=minutes)

    # Match relative hours
    hour_match = re.match(r"^(\d+)\s*(h|hr|hrs|hour|hours)$", time_str)
    if hour_match:
        hours = int(hour_match.group(1))
        return now + timedelta(hours=hours)

    # Match relative seconds
    sec_match = re.match(r"^(\d+)\s*(s|sec|secs|second|seconds)$", time_str)
    if sec_match:
        seconds = int(sec_match.group(1))
        return now + timedelta(seconds=seconds)

    raise ValueError(
        "Invalid time format. Use absolute format (e.g. '10:00', '18:30') "
        "or relative format (e.g. '30s', '10min', '2hrs')."
    )

def add_alarm(time_str: str, name: str) -> dict:
    target_dt = parse_time_input(time_str)
    data = load_data()
    
    # Check if alarm with the same name already exists and is active
    for alarm in data["alarms"]:
        if alarm["name"].lower() == name.lower() and alarm["status"] == "active":
            raise ValueError(f"An active alarm with the name '{name}' already exists.")

    new_alarm = {
        "id": str(uuid.uuid4()),
        "name": name,
        "fire_at": target_dt.isoformat(),
        "status": "active",
        "snooze_count": 0,
        "created_at": datetime.now().isoformat()
    }
    
    data["alarms"].append(new_alarm)
    save_data(data)
    return new_alarm

def list_active_alarms() -> List[dict]:
    data = load_data()
    # Return active alarms, sorted by fire_at time
    active = [a for a in data["alarms"] if a["status"] == "active"]
    active.sort(key=lambda x: x["fire_at"])
    return active

def list_all_alarms() -> List[dict]:
    data = load_data()
    return data["alarms"]

def cancel_alarm(name_or_id: str) -> dict:
    data = load_data()
    found = None
    for alarm in data["alarms"]:
        if (alarm["id"] == name_or_id or alarm["name"].lower() == name_or_id.lower()) and alarm["status"] == "active":
            alarm["status"] = "cancelled"
            found = alarm
            break
            
    if found:
        save_data(data)
    return found

def snooze_alarm(name_or_id: str, duration_str: str) -> dict:
    target_dt = parse_time_input(duration_str)
    # The duration_str parses to absolute datetime from "now", so we calculate delta
    delta = target_dt - datetime.now()
    if delta.total_seconds() <= 0:
        raise ValueError("Snooze duration must be in the future.")

    data = load_data()
    found = None
    # We check active or recently fired alarms to allow snoozing a firing/recently fired alarm
    # To be flexible, we look for alarms with status "active" or "fired" matching name_or_id
    for alarm in data["alarms"]:
        if (alarm["id"] == name_or_id or alarm["name"].lower() == name_or_id.lower()) and alarm["status"] in ("active", "fired"):
            # Update alarm to be active again with new fire_at time
            new_fire_at = datetime.now() + delta
            alarm["fire_at"] = new_fire_at.isoformat()
            alarm["status"] = "active"
            alarm["snooze_count"] = alarm.get("snooze_count", 0) + 1
            found = alarm
            break
            
    if found:
        save_data(data)
    return found

def edit_alarm(name_or_id: str, new_time_str: str) -> dict:
    target_dt = parse_time_input(new_time_str)
    data = load_data()
    found = None
    for alarm in data["alarms"]:
        if (alarm["id"] == name_or_id or alarm["name"].lower() == name_or_id.lower()) and alarm["status"] == "active":
            alarm["fire_at"] = target_dt.isoformat()
            found = alarm
            break
            
    if found:
        save_data(data)
    return found
