# Smart Parcel Management System
### Queue-Based Smart Scheduling Engine | Campus Parcel Centre

---

## Project Structure

```
parcel_system/
├── parcel_engine.cpp    ← C++ core (DSA engine)
├── parcel_engine        ← compiled binary (after build)
├── parcel_system.py     ← Python UI + subprocess integration
└── README.md
```

---

## How to Compile & Run

### Step 1 — Compile the C++ Engine

```bash
g++ -std=c++17 -O2 -o parcel_engine parcel_engine.cpp
```

> Requires: `g++` (any modern version, C++11 or higher)

### Step 2 — Run the Python Interface

```bash
python3 parcel_system.py
```

> Requires: Python 3.7+ | No external libraries needed

Both files must be in the **same directory**.

---

## Menu Options

```
1. Add New Parcel        → Register a parcel, get a token + pickup slot
2. Serve Next Parcel     → Serve the next in queue (urgent first)
3. View Queue Status     → See counts, ETA, peak hour info
4. Mark Token as No-Show → Flag a student who didn't show up
5. View Today's Log      → See all registrations + statuses
6. Exit
```

---

## Example Session

```
  Enter choice: 1

── Add New Parcel ──
  Student Name   : Yash Patel
  Phone Number   : 9988776655
  Arrival Time   : 17:10
  Priority (1/2) : 1   ← Normal

=============================================
         PARCEL COLLECTION TICKET
=============================================
  Token Number  :  #100
  Name          :  Yash Patel
  Priority      :  NORMAL
  Est. Wait     :  0 minute(s)
  Pickup Time   :  17:10
  Counter       :  Counter #2
=============================================

~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
  📱 SMS sent to 9988776655
  Hello Yash Patel, your parcel is ready.
  Token #100. Please collect it at 17:10
  from Counter 2. Estimated wait: 0 minute(s).
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

  Enter choice: 1

── Add New Parcel ──
  Student Name   : Sneha Roy
  Phone Number   : 9871234567
  Arrival Time   : 17:11
  Priority (1/2) : 2   ← Urgent

  Token #101 | URGENT | Wait: 0min | Counter: 1

  Enter choice: 3

── Queue Status ──
  🔴 Urgent Parcels  : 1
  🟢 Normal Parcels  : 1
  📦 Total in Queue  : 2
  ⏱️  Est. Clear Time : ~4 minute(s)
  🕐 Peak Hour       : No

  Enter choice: 2

── Serving Next Parcel ──
  ✅ Now serving: Sneha Roy | Token #101 | URGENT   ← urgent goes first!
```

---

## DSA Concepts Used

| Concept              | Where used                                      |
|----------------------|-------------------------------------------------|
| `std::queue`         | FIFO queue for normal parcels                   |
| `std::priority_queue`| Urgent parcels served before normal ones        |
| `struct` (Parcel)    | Data encapsulation for each parcel              |
| Custom `operator<`   | Controls priority ordering (urgent > normal)    |
| Modular functions    | `addParcel`, `serveNext`, `viewQueue`, etc.     |

---

## Data-Driven Logic

| Logic                   | Detail                                        |
|-------------------------|-----------------------------------------------|
| Avg service time        | 2 min/parcel (normal hours), 2.5 min (peak)  |
| Peak hours              | 10:00–12:00 and 16:00–18:00                  |
| Wait time estimation    | `position_in_queue × avg_service_time`        |
| Pickup time             | Arrival time + estimated wait                 |
| Counter assignment      | Counter 1 = urgent, 2 = normal, 3 = overflow |

---

## Bonus Features Implemented

- ✅ No-show marking (flag tokens + log update)
- ✅ Dynamic counter assignment (based on priority + queue load)
- ✅ Peak-hour detection with adjusted service time
- ✅ Persistent C++ subprocess (no repeated process spawning)
- ✅ Today's parcel log with live status tracking

---

## Communication Architecture

```
Python UI (parcel_system.py)
        │
        │  subprocess (stdin/stdout)
        │  Commands: ADD / SERVE / VIEW / NOSHOW / EXIT
        ▼
C++ Engine (parcel_engine)
        │
        │  Structured key=value output
        │  e.g. TOKEN=100\nWAIT_MINUTES=4\nEND
        ▼
Python parses and displays nicely + sends SMS simulation
```

---

## Notes

- The C++ binary must be named `parcel_engine` (no `.exe`) on Linux/Mac.
- On Windows: compile with `g++ -o parcel_engine.exe parcel_engine.cpp`
  and update `CPP_BINARY` in `parcel_system.py` accordingly.
- Token numbers auto-start at 100 and increment per session.
