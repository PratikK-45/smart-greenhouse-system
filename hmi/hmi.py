#!/usr/bin/env python3
"""
HMI - Console Dashboard
Passively sniffs the CAN bus and renders a live-refreshing status table:
temperature/humidity, pump/fan state, controller mode, ECU heartbeat
health, and last fault reported.
"""
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from common.can_bus import get_bus
from common.can_ids import (
    ID_TEMP, ID_HUMIDITY, ID_PUMP_CMD, ID_FAN_CMD, ID_ACTUATOR_STATUS,
    ID_SENSOR_HB, ID_CONTROLLER_HB, ID_ACTUATOR_HB, ID_FAULT_REPORT,
    NODE_SENSOR, NODE_CONTROLLER, NODE_ACTUATOR, NODE_NAMES,
    FAN_NAMES, PUMP_NAMES, MODE_NAMES, FAULT_NAMES, HEARTBEAT_TIMEOUT,
)
from common.signals import (
    decode_temperature, decode_humidity, decode_actuator_status,
    decode_heartbeat, decode_fault,
)

REFRESH_INTERVAL = 0.5

state = {
    "temp": None, "hum": None,
    "pump": None, "fan": None,
    "mode": None,
    "last_fault": "None",
    "hb_last_seen": {NODE_SENSOR: None, NODE_CONTROLLER: None, NODE_ACTUATOR: None},
}


def hb_status(node):
    ts = state["hb_last_seen"].get(node)
    if ts is None:
        return "UNKNOWN"
    return "ALIVE" if (time.time() - ts) <= HEARTBEAT_TIMEOUT else "TIMEOUT"


def render():
    os.system("clear" if os.name == "posix" else "cls")
    print("=" * 58)
    print("   SMART GREENHOUSE - DISTRIBUTED CAN SYSTEM - HMI")
    print("=" * 58)
    t = f"{state['temp']:.1f} C" if state["temp"] is not None else "--"
    h = f"{state['hum']} %" if state["hum"] is not None else "--"
    print(f" Temperature : {t}")
    print(f" Humidity    : {h}")
    print("-" * 58)
    pump = PUMP_NAMES.get(state["pump"], "--")
    fan = FAN_NAMES.get(state["fan"], "--")
    mode = MODE_NAMES.get(state["mode"], "--")
    print(f" Pump        : {pump}")
    print(f" Fan         : {fan}")
    print(f" Controller Mode : {mode}")
    print("-" * 58)
    print(" ECU Health:")
    for node in (NODE_SENSOR, NODE_CONTROLLER, NODE_ACTUATOR):
        print(f"   {NODE_NAMES[node]:<18}: {hb_status(node)}")
    print("-" * 58)
    print(f" Last Fault Report : {state['last_fault']}")
    print("=" * 58)
    print(" (Ctrl+C to exit)")


def main():
    bus = get_bus()
    last_render = 0.0
    try:
        while True:
            msg = bus.recv(timeout=0.05)
            now = time.time()
            if msg is not None:
                mid = msg.arbitration_id
                if mid == ID_TEMP:
                    state["temp"] = decode_temperature(msg.data)
                elif mid == ID_HUMIDITY:
                    state["hum"] = decode_humidity(msg.data)
                elif mid == ID_ACTUATOR_STATUS:
                    p, f = decode_actuator_status(msg.data)
                    state["pump"], state["fan"] = p, f
                elif mid == ID_CONTROLLER_HB:
                    _, mode = decode_heartbeat(msg.data)
                    state["mode"] = mode
                    state["hb_last_seen"][NODE_CONTROLLER] = now
                elif mid == ID_SENSOR_HB:
                    state["hb_last_seen"][NODE_SENSOR] = now
                elif mid == ID_ACTUATOR_HB:
                    state["hb_last_seen"][NODE_ACTUATOR] = now
                elif mid == ID_FAULT_REPORT:
                    src, code = decode_fault(msg.data)
                    src_name = NODE_NAMES.get(src, f"0x{src:02X}")
                    fault_name = FAULT_NAMES.get(code, f"0x{code:02X}")
                    state["last_fault"] = f"{fault_name} (source: {src_name}) @ {time.strftime('%H:%M:%S')}"

            if now - last_render >= REFRESH_INTERVAL:
                render()
                last_render = now
    except KeyboardInterrupt:
        print("\nHMI closed.")
    finally:
        bus.shutdown()


if __name__ == "__main__":
    main()
