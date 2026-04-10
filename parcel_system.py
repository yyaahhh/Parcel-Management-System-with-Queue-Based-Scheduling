#!/usr/bin/env python3
"""
Smart Parcel Management System - Python Interface
Talks to the C++ engine via subprocess (stdin/stdout).
Simulates SMS notifications and provides a clean CLI.
"""

import subprocess
import sys
import os
import datetime
from textwrap import dedent

# ---------- Configuration ----------

CPP_BINARY = os.path.join(os.path.dirname(__file__), "parcel_engine")

# Track no-show tokens locally
no_show_tokens = set()

# Simple in-memory log of added parcels for display purposes
parcel_log = []   # list of dicts

# ---------- Engine Communication ----------

# We keep one persistent C++ process running for the session
_engine_process = None

def start_engine():
    global _engine_process
    if not os.path.exists(CPP_BINARY):
        print(f"\n[ERROR] C++ binary not found at: {CPP_BINARY}")
        print("Please compile first:  g++ -o parcel_engine parcel_engine.cpp")
        sys.exit(1)

    _engine_process = subprocess.Popen(
        [CPP_BINARY],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        bufsize=1   # line-buffered
    )

def send_command(command: str) -> dict:
    """Send a command to C++ engine and parse key=value response."""
    _engine_process.stdin.write(command + "\n")
    _engine_process.stdin.flush()

    result = {}
    while True:
        line = _engine_process.stdout.readline().strip()
        if line == "END" or line == "":
            break
        if "=" in line:
            key, _, value = line.partition("=")
            result[key.strip()] = value.strip()

    return result

def stop_engine():
    if _engine_process:
        try:
            _engine_process.stdin.write("EXIT\n")
            _engine_process.stdin.flush()
            _engine_process.terminate()
        except Exception:
            pass

# ---------- SMS Simulation ----------

def simulate_sms(name: str, phone: str, token: str, pickup_time: str,
                 counter: str, wait: str, priority: str):
    """Print a simulated SMS notification to the terminal."""
    urgency_note = " [URGENT - Priority Service]" if priority == "URGENT" else ""
    msg = (
        f"Hello {name}, your parcel is ready.{urgency_note} "
        f"Token #{token}. Please collect it at {pickup_time} "
        f"from Counter {counter}. Estimated wait: {wait} minute(s). "
        f"Contact: 1800-PARCEL | Campus Parcel Centre"
    )
    print("\n" + "~" * 60)
    print(f"  📱 SMS sent to {phone}")
    print(f"  {msg}")
    print("~" * 60)

# ---------- Display Helpers ----------

def print_banner():
    print("""
╔══════════════════════════════════════════════════════════╗
║       SMART PARCEL MANAGEMENT SYSTEM - Campus Hub        ║
║           Queue-Based Smart Scheduling Engine            ║
╚══════════════════════════════════════════════════════════╝
""")

def print_menu():
    print("""
  ┌─────────────────────────────────┐
  │  1. Add New Parcel              │
  │  2. Serve Next Parcel           │
  │  3. View Queue Status           │
  │  4. Mark Token as No-Show       │
  │  5. View Today's Parcel Log     │
  │  6. Exit                        │
  └─────────────────────────────────┘""")

def print_ticket(data: dict):
    print("\n" + "=" * 45)
    print("         PARCEL COLLECTION TICKET")
    print("=" * 45)
    print(f"  Token Number  :  #{data.get('TOKEN', '?')}")
    print(f"  Name          :  {data.get('NAME', '?')}")
    print(f"  Priority      :  {data.get('PRIORITY', '?')}")
    print(f"  Est. Wait     :  {data.get('WAIT_MINUTES', '0')} minute(s)")
    print(f"  Pickup Time   :  {data.get('PICKUP_TIME', '?')}")
    print(f"  Counter       :  Counter #{data.get('COUNTER', '?')}")
    peak = data.get("PEAK_HOUR", "NO")
    if peak == "YES":
        print("  ⚠️  Peak Hour  :  Expect slight delays")
    print("=" * 45)

def print_queue_status(data: dict):
    total = int(data.get("TOTAL", 0))
    urgent = int(data.get("URGENT_COUNT", 0))
    normal = int(data.get("NORMAL_COUNT", 0))
    eta    = data.get("EST_CLEAR_MINUTES", "0")
    peak   = data.get("PEAK_HOUR", "NO")

    print("\n" + "─" * 40)
    print("       LIVE QUEUE STATUS")
    print("─" * 40)
    print(f"  🔴 Urgent Parcels  : {urgent}")
    print(f"  🟢 Normal Parcels  : {normal}")
    print(f"  📦 Total in Queue  : {total}")
    print(f"  ⏱️  Est. Clear Time : ~{eta} minute(s)")
    print(f"  🕐 Peak Hour       : {'YES ⚠️' if peak == 'YES' else 'No'}")
    print("─" * 40)

# ---------- Feature Functions ----------

def add_parcel():
    print("\n── Add New Parcel ──")
    name    = input("  Student Name   : ").strip()
    phone   = input("  Phone Number   : ").strip()
    arrival = input("  Arrival Time (HH:MM, 24h) [leave blank = now]: ").strip()

    if not arrival:
        now = datetime.datetime.now()
        arrival = now.strftime("%H:%M")

    print("  Priority: [1] Normal  [2] Urgent")
    prio_input = input("  Choose (1/2)   : ").strip()
    priority = 1 if prio_input == "2" else 0

    # Names can't have spaces in the command — sanitize lightly
    safe_name = name.replace(" ", "_") if name else "Unknown"

    command = f"ADD {safe_name} {phone} {arrival} {priority}"
    data = send_command(command)

    if "ERROR" in data:
        print(f"\n  [!] Error from engine: {data['ERROR']}")
        return

    # Restore the display name
    data["NAME"] = name

    print_ticket(data)

    # Store in local log
    parcel_log.append({
        "token":    data.get("TOKEN"),
        "name":     name,
        "phone":    phone,
        "priority": data.get("PRIORITY"),
        "pickup":   data.get("PICKUP_TIME"),
        "counter":  data.get("COUNTER"),
        "wait":     data.get("WAIT_MINUTES"),
        "status":   "PENDING"
    })

    # Simulate SMS
    simulate_sms(
        name, phone,
        data.get("TOKEN", "?"),
        data.get("PICKUP_TIME", "?"),
        data.get("COUNTER", "?"),
        data.get("WAIT_MINUTES", "0"),
        data.get("PRIORITY", "NORMAL")
    )

def serve_next():
    print("\n── Serving Next Parcel ──")
    data = send_command("SERVE")

    if "QUEUE_EMPTY" in data:
        print("  ✅ Queue is empty. No parcels to serve.")
        return

    token = data.get("SERVED_TOKEN", "?")
    name  = data.get("SERVED_NAME", "?").replace("_", " ")
    prio  = data.get("SERVED_PRIORITY", "NORMAL")

    print(f"\n  ✅ Now serving: {name.replace('_',' ')} | Token #{token} | {prio}")

    # Update log
    for entry in parcel_log:
        if str(entry["token"]) == str(token):
            entry["status"] = "SERVED"
            break

def view_queue():
    data = send_command("VIEW")
    print_queue_status(data)

def mark_no_show():
    print("\n── Mark No-Show ──")
    token_str = input("  Enter Token Number: ").strip()
    try:
        token = int(token_str)
    except ValueError:
        print("  [!] Invalid token number.")
        return

    data = send_command(f"NOSHOW {token}")
    no_show_tokens.add(token)

    # Update log
    for entry in parcel_log:
        if str(entry["token"]) == str(token):
            entry["status"] = "NO-SHOW"
            break

    print(f"\n  ⚠️  Token #{token} marked as No-Show.")
    print("  The slot will be freed. Please contact the student to reschedule.")

def view_log():
    print("\n── Today's Parcel Log ──")
    if not parcel_log:
        print("  No parcels registered yet.")
        return

    print(f"\n  {'TOKEN':<8} {'NAME':<18} {'PRIORITY':<10} {'PICKUP':<8} {'CTR':<5} {'STATUS'}")
    print("  " + "-" * 62)
    for p in parcel_log:
        status_icon = {"PENDING": "🕐", "SERVED": "✅", "NO-SHOW": "❌"}.get(p["status"], "?")
        name_display = p["name"][:16]
        print(f"  #{p['token']:<7} {name_display:<18} {p['priority']:<10} "
              f"{p['pickup']:<8} #{p['counter']:<4} {status_icon} {p['status']}")

# ---------- Main Loop ----------

def main():
    print_banner()
    start_engine()
    print("  Engine started. C++ core is ready.\n")

    try:
        while True:
            print_menu()
            choice = input("\n  Enter choice: ").strip()

            if choice == "1":
                add_parcel()
            elif choice == "2":
                serve_next()
            elif choice == "3":
                view_queue()
            elif choice == "4":
                mark_no_show()
            elif choice == "5":
                view_log()
            elif choice == "6":
                print("\n  Goodbye! Shutting down engine...\n")
                break
            else:
                print("  [!] Invalid option. Please choose 1–6.")

    except KeyboardInterrupt:
        print("\n\n  Interrupted. Exiting...")

    finally:
        stop_engine()

if __name__ == "__main__":
    main()
