import click
from datetime import datetime
import sys
from alarm.storage import (
    add_alarm,
    list_active_alarms,
    cancel_alarm,
    snooze_alarm,
    edit_alarm,
    parse_time_input
)
from alarm.daemon import (
    start_daemon_service,
    stop_daemon_service,
    is_daemon_running
)

@click.group()
def main():
    """Alarm CLI - Manage your alarms from the terminal."""
    pass

@main.command(name="add")
@click.argument("time_str")
@click.argument("name")
def add(time_str: str, name: str):
    """
    Add a new alarm.
    
    TIME_STR can be absolute (e.g. "10:00", "18:30") or relative (e.g. "10min", "2hrs").
    NAME is the description/label of the alarm.
    """
    try:
        alarm = add_alarm(time_str, name)
        fire_dt = datetime.fromisoformat(alarm["fire_at"])
        click.secho(f"⏰ Alarm '{name}' added successfully!", fg="green")
        click.secho(f"Scheduled to fire at: {fire_dt.strftime('%Y-%m-%d %H:%M:%S')}", fg="cyan")
        
        # Check if daemon is running
        if not is_daemon_running():
            click.secho("\n⚠️  Warning: The background alarm daemon is not running.", fg="yellow")
            click.secho("Alarms will not trigger unless the daemon is running. Start it with:", fg="yellow")
            click.secho("  alarm daemon start", fg="white", bold=True)
    except Exception as e:
        click.secho(f"Error: {e}", fg="red", err=True)
        sys.exit(1)

@main.command(name="list")
def list_alarms():
    """List all active alarms with countdown."""
    try:
        active = list_active_alarms()
        
        # Status header info
        daemon_ok = is_daemon_running()
        if daemon_ok:
            click.secho("🟢 Alarm daemon is running in the background.\n", fg="green")
        else:
            click.secho("🔴 Alarm daemon is NOT running in the background. (Run 'alarm daemon start' to start)\n", fg="red")

        if not active:
            click.echo("No active alarms scheduled.")
            return

        # Format output table
        header = f"{'Alarm Name':<25} | {'Fire Time':<19} | {'Time Remaining':<18} | {'Snoozes':<8}"
        click.secho(header, bold=True, underline=True)
        
        now = datetime.now()
        for alarm in active:
            fire_dt = datetime.fromisoformat(alarm["fire_at"])
            remaining = fire_dt - now
            
            # Format remaining time
            if remaining.total_seconds() <= 0:
                rem_str = "firing now!"
                rem_color = "red"
            else:
                total_secs = int(remaining.total_seconds())
                days = total_secs // 86400
                hours = (total_secs % 86400) // 3600
                minutes = (total_secs % 3600) // 60
                seconds = total_secs % 60
                
                parts = []
                if days > 0:
                    parts.append(f"{days}d")
                if hours > 0:
                    parts.append(f"{hours}h")
                if minutes > 0:
                    parts.append(f"{minutes}m")
                if seconds > 0 or not parts:
                    parts.append(f"{seconds}s")
                
                rem_str = " ".join(parts)
                rem_color = "cyan"
                
            name = alarm["name"]
            if len(name) > 23:
                name = name[:20] + "..."
                
            line = f"{name:<25} | {fire_dt.strftime('%Y-%m-%d %H:%M:%S'):<19} | "
            click.echo(line, nl=False)
            click.secho(f"{rem_str:<18}", fg=rem_color, nl=False)
            click.echo(f" | {alarm.get('snooze_count', 0):<8}")
            
    except Exception as e:
        click.secho(f"Error: {e}", fg="red", err=True)
        sys.exit(1)

@main.command(name="cancel")
@click.argument("name_or_id")
def cancel(name_or_id: str):
    """Cancel an active alarm by its name or ID."""
    try:
        alarm = cancel_alarm(name_or_id)
        if alarm:
            click.secho(f"🛑 Alarm '{alarm['name']}' has been cancelled.", fg="green")
        else:
            click.secho(f"Error: No active alarm found with name or ID '{name_or_id}'.", fg="red", err=True)
            sys.exit(1)
    except Exception as e:
        click.secho(f"Error: {e}", fg="red", err=True)
        sys.exit(1)

@main.command(name="snooze")
@click.argument("name_or_id")
@click.argument("duration_str", default="5min")
def snooze(name_or_id: str, duration_str: str):
    """
    Snooze an active or firing alarm.
    
    DURATION_STR defaults to "5min" (can be relative format e.g. "10min", "5m").
    """
    try:
        alarm = snooze_alarm(name_or_id, duration_str)
        if alarm:
            fire_dt = datetime.fromisoformat(alarm["fire_at"])
            click.secho(f"💤 Alarm '{alarm['name']}' snoozed until {fire_dt.strftime('%H:%M:%S')}.", fg="green")
        else:
            click.secho(f"Error: No active/firing alarm found with name or ID '{name_or_id}'.", fg="red", err=True)
            sys.exit(1)
    except Exception as e:
        click.secho(f"Error: {e}", fg="red", err=True)
        sys.exit(1)

@main.command(name="edit")
@click.argument("name_or_id")
@click.argument("new_time_str")
def edit(name_or_id: str, new_time_str: str):
    """Update the fire time of an active alarm."""
    try:
        alarm = edit_alarm(name_or_id, new_time_str)
        if alarm:
            fire_dt = datetime.fromisoformat(alarm["fire_at"])
            click.secho(f"✏️  Alarm '{alarm['name']}' updated successfully!", fg="green")
            click.secho(f"New time: {fire_dt.strftime('%Y-%m-%d %H:%M:%S')}", fg="cyan")
        else:
            click.secho(f"Error: No active alarm found with name or ID '{name_or_id}'.", fg="red", err=True)
            sys.exit(1)
    except Exception as e:
        click.secho(f"Error: {e}", fg="red", err=True)
        sys.exit(1)

@main.group(name="daemon")
def daemon_group():
    """Manage background alarm daemon."""
    pass

@daemon_group.command(name="start")
def daemon_start():
    """Start the background alarm daemon service."""
    click.echo("Starting alarm daemon...")
    if start_daemon_service():
        click.secho("🟢 Alarm daemon successfully started and registered with launchd (persistent across restarts).", fg="green")
    else:
        click.secho("🔴 Failed to start the alarm daemon. Check plist permissions.", fg="red", err=True)
        sys.exit(1)

@daemon_group.command(name="stop")
def daemon_stop():
    """Stop the background alarm daemon service."""
    click.echo("Stopping alarm daemon...")
    if stop_daemon_service():
        click.secho("🛑 Alarm daemon successfully stopped.", fg="green")
    else:
        click.secho("⚠️  Daemon was not running or could not be cleanly stopped via launchctl.", fg="yellow")

@daemon_group.command(name="status")
def daemon_status():
    """Check the background daemon status."""
    if is_daemon_running():
        click.secho("🟢 Alarm daemon is running.", fg="green")
    else:
        click.secho("🔴 Alarm daemon is NOT running.", fg="red")

if __name__ == "__main__":
    main()
