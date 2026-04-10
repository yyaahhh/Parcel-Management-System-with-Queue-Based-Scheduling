/*
 * Smart Parcel Management System - Core Engine (C++)
 * Uses FIFO queue for normal parcels, priority_queue for urgent ones.
 * Communicates with Python via stdin/stdout in a structured format.
 */

#include <iostream>
#include <queue>
#include <vector>
#include <string>
#include <sstream>
#include <iomanip>
#include <ctime>
#include <map>

// ---------- Data Structures ----------

struct Parcel {
    int token;
    std::string name;
    std::string phone;
    std::string arrivalTime;
    int priority;       // 0 = normal, 1 = urgent
    int insertOrder;    // used to break ties in priority queue

    // For priority_queue: higher priority = urgent first, then earlier insertion
    bool operator<(const Parcel& other) const {
        if (priority != other.priority)
            return priority < other.priority;  // urgent (1) comes first
        return insertOrder > other.insertOrder; // earlier insertion comes first
    }
};

// ---------- Global State ----------

std::queue<Parcel> normalQueue;
std::priority_queue<Parcel> urgentQueue;

int tokenCounter = 100;   // tokens start at 100
int insertOrderCounter = 0;

// Peak hours (24h format): 10–12 and 16–18
bool isPeakHour(int hour) {
    return (hour >= 10 && hour < 12) || (hour >= 16 && hour < 18);
}

// Average service time per parcel in minutes (data-driven)
float avgServiceTime(int hour) {
    // During peak hours, service is slightly slower due to congestion
    return isPeakHour(hour) ? 2.5f : 2.0f;
}

// Assign counter based on priority and total load
int assignCounter(int priority, int totalParcels) {
    if (priority == 1) return 1;           // Counter 1 dedicated to urgent
    if (totalParcels > 10) return 3;       // Overflow counter
    return 2;                              // Default normal counter
}

// Get current hour from system clock
int getCurrentHour() {
    time_t now = time(nullptr);
    struct tm* t = localtime(&now);
    return t->tm_hour;
}

// Format minutes offset from now as HH:MM string
std::string minutesToTimeSlot(const std::string& arrivalTime, int waitMinutes) {
    // Parse arrival time (expected format: HH:MM)
    int h = 0, m = 0;
    if (arrivalTime.size() >= 5) {
        h = std::stoi(arrivalTime.substr(0, 2));
        m = std::stoi(arrivalTime.substr(3, 2));
    }
    m += waitMinutes;
    h += m / 60;
    m = m % 60;
    h = h % 24;

    std::ostringstream oss;
    oss << std::setw(2) << std::setfill('0') << h << ":"
        << std::setw(2) << std::setfill('0') << m;
    return oss.str();
}

// ---------- Core Operations ----------

// Add a new parcel and return its token info as a structured string
std::string addParcel(const std::string& name, const std::string& phone,
                      const std::string& arrivalTime, int priority) {
    Parcel p;
    p.token       = tokenCounter++;
    p.name        = name;
    p.phone       = phone;
    p.arrivalTime = arrivalTime;
    p.priority    = priority;
    p.insertOrder = insertOrderCounter++;

    // Queue size before inserting this parcel = position in line
    int queueSize = (int)normalQueue.size() + (int)urgentQueue.size();

    // If urgent, it will jump ahead of all normal parcels
    int positionAhead;
    if (priority == 1) {
        positionAhead = (int)urgentQueue.size(); // waits behind other urgent ones
    } else {
        positionAhead = queueSize; // waits behind everyone
    }

    int hour = getCurrentHour();
    float svcTime = avgServiceTime(hour);
    int waitMinutes = (int)(positionAhead * svcTime);

    std::string pickupSlot = minutesToTimeSlot(arrivalTime, waitMinutes);
    int counter = assignCounter(priority, queueSize + 1);

    // Insert into the right queue
    if (priority == 1)
        urgentQueue.push(p);
    else
        normalQueue.push(p);

    // Structured output — Python will parse this
    std::ostringstream out;
    out << "TOKEN=" << p.token << "\n"
        << "NAME=" << p.name << "\n"
        << "PHONE=" << p.phone << "\n"
        << "PRIORITY=" << (priority == 1 ? "URGENT" : "NORMAL") << "\n"
        << "WAIT_MINUTES=" << waitMinutes << "\n"
        << "PICKUP_TIME=" << pickupSlot << "\n"
        << "COUNTER=" << counter << "\n"
        << "PEAK_HOUR=" << (isPeakHour(hour) ? "YES" : "NO") << "\n";

    return out.str();
}

// Serve the next parcel (priority first, then FIFO)
std::string serveNext() {
    Parcel p;
    bool found = false;

    if (!urgentQueue.empty()) {
        p = urgentQueue.top();
        urgentQueue.pop();
        found = true;
    } else if (!normalQueue.empty()) {
        p = normalQueue.front();
        normalQueue.pop();
        found = true;
    }

    if (!found) return "QUEUE_EMPTY\n";

    std::ostringstream out;
    out << "SERVED_TOKEN=" << p.token << "\n"
        << "SERVED_NAME=" << p.name << "\n"
        << "SERVED_PRIORITY=" << (p.priority == 1 ? "URGENT" : "NORMAL") << "\n";
    return out.str();
}

// View current queue status
std::string viewQueue() {
    std::ostringstream out;
    out << "URGENT_COUNT=" << urgentQueue.size() << "\n"
        << "NORMAL_COUNT=" << normalQueue.size() << "\n"
        << "TOTAL=" << (urgentQueue.size() + normalQueue.size()) << "\n";

    int hour = getCurrentHour();
    float svc = avgServiceTime(hour);
    int total = (int)(urgentQueue.size() + normalQueue.size());
    out << "EST_CLEAR_MINUTES=" << (int)(total * svc) << "\n";
    out << "PEAK_HOUR=" << (isPeakHour(hour) ? "YES" : "NO") << "\n";

    return out.str();
}

// Mark a token as no-show (we just log it; removal from mid-queue is complex,
// so we flag it for Python to handle display)
std::string markNoShow(int token) {
    std::ostringstream out;
    out << "NO_SHOW_TOKEN=" << token << "\n"
        << "ACTION=FLAGGED\n";
    return out.str();
}

// ---------- Main: Command Dispatcher ----------

int main() {
    std::string command;

    // Read commands from stdin until EOF
    while (std::getline(std::cin, command)) {
        if (command.empty()) continue;

        std::istringstream ss(command);
        std::string cmd;
        ss >> cmd;

        if (cmd == "ADD") {
            // Format: ADD <name> <phone> <arrival_HH:MM> <priority>
            std::string name, phone, arrival;
            int priority;
            ss >> name >> phone >> arrival >> priority;
            std::cout << addParcel(name, phone, arrival, priority);
            std::cout << "END\n";

        } else if (cmd == "SERVE") {
            std::cout << serveNext();
            std::cout << "END\n";

        } else if (cmd == "VIEW") {
            std::cout << viewQueue();
            std::cout << "END\n";

        } else if (cmd == "NOSHOW") {
            int token;
            ss >> token;
            std::cout << markNoShow(token);
            std::cout << "END\n";

        } else if (cmd == "EXIT") {
            break;

        } else {
            std::cout << "ERROR=Unknown command: " << cmd << "\n";
            std::cout << "END\n";
        }

        std::cout.flush();
    }

    return 0;
}
