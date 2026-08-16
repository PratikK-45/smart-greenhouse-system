#!/usr/bin/env python3
"""
Minimal 'candump' equivalent - prints every raw CAN frame with its
symbolic name from the CAN matrix.
"""
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from common.can_bus import get_bus
from common.can_ids import ALL_MESSAGE_IDS

if __name__ == "__main__":
    bus = get_bus()
    print("Listening on CAN bus... (Ctrl+C to stop)")
    try:
        while True:
            msg = bus.recv(timeout=1.0)
            if msg is None:
                continue
            name = ALL_MESSAGE_IDS.get(msg.arbitration_id, "UNKNOWN")
            data_hex = " ".join(f"{b:02X}" for b in msg.data)
            ts = time.strftime("%H:%M:%S")
            print(f"{ts}  ID=0x{msg.arbitration_id:03X}  [{name:<24}]  DLC={len(msg.data)}  DATA={data_hex}")
    except KeyboardInterrupt:
        print("\ncandump stopped.")
    finally:
        bus.shutdown()
