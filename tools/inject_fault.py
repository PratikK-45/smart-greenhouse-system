#!/usr/bin/env python3
"""
Fault injection CLI - one-shot invalid sensor reading for testing.

Usage:
    python3 tools/inject_fault.py temp        # Temperature = 200.0 C
    python3 tools/inject_fault.py humidity    # Humidity = -10 %
"""
import sys

TRIGGERS = {
    "temp": "/tmp/greenhouse_inject_temp_fault",
    "humidity": "/tmp/greenhouse_inject_humidity_fault",
}

if __name__ == "__main__":
    if len(sys.argv) != 2 or sys.argv[1] not in TRIGGERS:
        print(f"Usage: python3 {sys.argv[0]} [temp|humidity]")
        sys.exit(1)
    path = TRIGGERS[sys.argv[1]]
    open(path, "w").close()
    print(f"Fault trigger armed: {sys.argv[1]} -> Sensor ECU will send one bad reading.")
