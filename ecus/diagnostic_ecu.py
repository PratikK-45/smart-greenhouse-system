#!/usr/bin/env python3
"""
Diagnostic ECU
Monitors all CAN traffic, detects missing heartbeats / node timeouts,
relays sensor-fault notifications, and broadcasts a consolidated Fault
Report (0x7E0) to all nodes. Maintains a timestamped event log.
"""
import os
import sys
import time
import datetime

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from common.can_bus import get_bus, send
from common.can_ids import (
    ID_SENSOR_HB, ID_CONTROLLER_HB, ID_ACTUATOR_HB, ID_SENSOR_FAULT, ID_FAULT_REPORT,
    NODE_SENSOR, NODE_CONTROLLER, NODE_ACTUATOR, NODE_DIAGNOSTIC, NODE_NAMES,
    FAULT_SENSOR_TIMEOUT, FAULT_CONTROLLER_TIMEOUT, FAULT_ACTUATOR_TIMEOUT,
    FAULT_NAMES, HEARTBEAT_TIMEOUT,
)
from common.signals import decode_heartbeat, decode_fault, encode_fault
from common.logger import EcuLogger, LOG_DIR

log = EcuLogger("diagnostic_ecu")
EVENT_LOG_PATH = os.path.join(LOG_DIR, "diagnostic_events.log")

MONITORED = {
    NODE_SENSOR: {"id": ID_SENSOR_HB, "fault": FAULT_SENSOR_TIMEOUT, "last_seen": None, "down": False},
    NODE_CONTROLLER: {"id": ID_CONTROLLER_HB, "fault": FAULT_CONTROLLER_TIMEOUT, "last_seen": None, "down": False},
    NODE_ACTUATOR: {"id": ID_ACTUATOR_HB, "fault": FAULT_ACTUATOR_TIMEOUT, "last_seen": None, "down": False},
}
ID_TO_NODE = {v["id"]: k for k, v in MONITORED.items()}


def write_event(action_text: str, source: str):
    ts = datetime.datetime.now().strftime("%H:%M:%S")
    entry = (
        "WARNING:\n"
        f"{source}\n\n"
        "Timestamp:\n"
        f"{ts}\n\n"
        "Action:\n"
        f"{action_text}\n"
        + ("-" * 40) + "\n"
    )
    with open(EVENT_LOG_PATH, "a") as f:
        f.write(entry)


def main():
    bus = get_bus()
    log.info("Diagnostic ECU started. Monitoring network traffic...")

    try:
        while True:
            now = time.time()
            msg = bus.recv(timeout=0.1)

            if msg is not None:
                if msg.arbitration_id in ID_TO_NODE:
                    node = ID_TO_NODE[msg.arbitration_id]
                    was_down = MONITORED[node]["down"]
                    MONITORED[node]["last_seen"] = now
                    if was_down:
                        MONITORED[node]["down"] = False
                        name = NODE_NAMES[node]
                        log.info(f"{name} communication RESTORED -> system returning to normal")
                        write_event(f"{name} communication restored. System nominal.", name)

                elif msg.arbitration_id == ID_SENSOR_FAULT:
                    src_node, fault_code = decode_fault(msg.data)
                    src_name = NODE_NAMES.get(src_node, f"Node 0x{src_node:02X}")
                    fault_name = FAULT_NAMES.get(fault_code, f"0x{fault_code:02X}")
                    log.warn(f"Fault reported by {src_name}: {fault_name}")
                    write_event(f"Controller switched to safe mode ({fault_name})", src_name)
                    send(bus, ID_FAULT_REPORT, encode_fault(src_node, fault_code))

            # Missing-message / node-down detection via heartbeat timeout
            for node, info in MONITORED.items():
                name = NODE_NAMES[node]
                if info["last_seen"] is None:
                    continue  # never heard from it yet (startup grace period)
                if not info["down"] and (now - info["last_seen"] > HEARTBEAT_TIMEOUT):
                    info["down"] = True
                    log.warn(f"{name} Timeout - no heartbeat for >{HEARTBEAT_TIMEOUT:.1f}s")
                    write_event(f"{name} presumed DOWN. Dependent ECUs should fail-safe.", f"{name} Timeout")
                    send(bus, ID_FAULT_REPORT, encode_fault(node, info["fault"]))

    except KeyboardInterrupt:
        log.info("Diagnostic ECU shutting down.")
    finally:
        bus.shutdown()


if __name__ == "__main__":
    main()
