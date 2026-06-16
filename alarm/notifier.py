import subprocess
import os
import platform
import glob
from typing import Optional

def get_alarm_sound_path() -> Optional[str]:
    """Looks for any .mp3 or .wav file in the project folder or ~/.alarm-cli/"""
    project_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    home_dir = os.path.expanduser("~/.alarm-cli")
    
    # Search patterns
    patterns = [
        os.path.join(project_dir, "*.mp3"),
        os.path.join(project_dir, "*.wav"),
        os.path.join(home_dir, "*.mp3"),
        os.path.join(home_dir, "*.wav"),
    ]
    
    for pattern in patterns:
        files = glob.glob(pattern)
        if files:
            return files[0]
    return None

def write_to_all_user_ttys(message: str):
    """Writes a message directly to all active terminal (TTY) devices owned by the current user."""
    system = platform.system()
    if system in ("Darwin", "Linux"):
        try:
            import getpass
            import pwd
            user = getpass.getuser()
            
            devs = []
            if os.path.exists("/dev"):
                for entry in os.listdir("/dev"):
                    if entry.startswith("ttys"):
                        devs.append(os.path.join("/dev", entry))
                if os.path.exists("/dev/pts"):
                    for entry in os.listdir("/dev/pts"):
                        if entry.isdigit():
                            devs.append(os.path.join("/dev/pts", entry))
                            
            for dev in devs:
                try:
                    stat = os.stat(dev)
                    owner = pwd.getpwuid(stat.st_uid).pw_name
                    if owner == user:
                        # Write to the terminal device
                        with open(dev, "w") as f:
                            f.write(message + "\n")
                except Exception:
                    pass
        except Exception:
            pass

def notify_user(title: str, subtitle: str, message: str):
    """Sends a desktop notification based on the OS and writes to terminal."""
    system = platform.system()
    display_msg = f"\n🔔  [{title}] {subtitle} - {message}  🔔\n"
    
    # Write to local stdout/stderr
    print(display_msg, flush=True)
    
    # Write directly to all active terminal devices so user sees it in active shell
    write_to_all_user_ttys(display_msg)
    
    if system == "Darwin": # macOS
        apple_script = f'display notification "{message}" with title "{title}" subtitle "{subtitle}" sound name "Glass"'
        try:
            subprocess.run(["osascript", "-e", apple_script], check=True)
        except Exception:
            pass
    elif system == "Linux":
        try:
            subprocess.run(["notify-send", f"{title} - {subtitle}", message], check=True)
        except Exception:
            pass
    elif system == "Windows":
        # Windows Powershell notification balloon
        ps_script = (
            f"[void] [System.Reflection.Assembly]::LoadWithPartialName('System.Windows.Forms'); "
            f"$objNotifyIcon = New-Object System.Windows.Forms.NotifyIcon; "
            f"$objNotifyIcon.Icon = [System.Drawing.SystemIcons]::Information; "
            f"$objNotifyIcon.BalloonTipIcon = 'Info'; "
            f"$objNotifyIcon.BalloonTipTitle = '{title}'; "
            f"$objNotifyIcon.BalloonTipText = '{subtitle}: {message}'; "
            f"$objNotifyIcon.Visible = $True; "
            f"$objNotifyIcon.ShowBalloonTip(10000)"
        )
        try:
            subprocess.run(["powershell", "-Command", ps_script], check=True)
        except Exception:
            pass

def play_alarm_sound():
    """Plays an alarm sound if an mp3 or wav is present, else outputs terminal beeps."""
    sound_path = get_alarm_sound_path()
    system = platform.system()
    
    if sound_path and os.path.exists(sound_path):
        try:
            if system == "Darwin":
                subprocess.run(["afplay", sound_path], check=True)
            elif system == "Linux":
                # Check for standard audio tools
                for player in [["paplay"], ["aplay"], ["mpg123"], ["ffplay", "-nodisp", "-autoexit"], ["play"]]:
                    try:
                        subprocess.run(player + [sound_path], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                        return
                    except Exception:
                        continue
            elif system == "Windows":
                # For WAV file
                if sound_path.lower().endswith(".wav"):
                    ps_command = f"(New-Object System.Media.SoundPlayer '{sound_path}').PlaySync()"
                    subprocess.run(["powershell", "-Command", ps_command], check=True)
                else:
                    # Generic open for mp3 on Windows
                    os.startfile(sound_path)
            return
        except Exception:
            pass

    # Default fallback: Terminal Beep
    print("\a", end="", flush=True)  # System bell beep
    write_to_all_user_ttys("\a")
    
    import time
    time_to_sleep = 0.5
    for _ in range(3):
        msg = "BEEP!"
        print(msg, flush=True)
        write_to_all_user_ttys(msg)
        time.sleep(time_to_sleep)
