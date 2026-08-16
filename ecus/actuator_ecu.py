#!/usr/bin/env python3
"""
Actuator ECU
Drives the pump/fan from Controller commands and publishes status +
heartbeat. Fails safe (pump/fan OFF) if the Controller goes silent.
"""
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from common.can_bus import get_bus, send
from common.can_ids import (
    ID_PUMP_CMD, ID_FAN_CMD, ID_ACTUATOR_STATUS, ID_ACTUATOR_HB,
    PUMP_OFF, FAN_OFF, PUMP_NAMES, FAN_NAMES,
    PERIOD_ACTUATOR_STATUS, PERIOD_HEARTBEAT, HEARTBEAT_TIMEOUT,
)
from common.signals import (
    decode_actuator_cmd, encode_actuator_status, encode_heartbeat,
)
from common.logger import EcuLogger

log = EcuLogger("actuator_ecu")

CONTROLLER_CMD_TIMEOUT = 5.0  # seconds - fail-safe if Controller ECU goes silent


def main():
    bus = get_bus()
    pump_state, fan_state = PUMP_OFF, FAN_OFF
    last_cmd_rx_time = time.time()
    last_status_time = 0.0
    last_hb_time = 0.0
    hb_counter = 0
    failsafe_active = False

    log.info("Actuator ECU started. Waiting for commands...")
    try:
        while True:
            now = time.time()

            msg = bus.recv(timeout=0.05)
            if msg is not None:
                if msg.arbitration_id == ID_PUMP_CMD:
                    pump_state = decode_actuator_cmd(msg.data)
                    last_cmd_rx_time = now
                    if failsafe_active:
                        log.info("Controller ECU communication restored -> leaving fail-safe")
                        failsafe_active = False
                    log.info(f"Pump -> {PUMP_NAMES.get(pump_state, pump_state)}")
                elif msg.arbitration_id == ID_FAN_CMD:
                    fan_state = decode_actuator_cmd(msg.data)
                    last_cmd_rx_time = now
                    if failsafe_active:
                        log.info("Controller ECU communication restored -> leaving fail-safe")
                        failsafe_active = False
                    log.info(f"Fan -> {FAN_NAMES.get(fan_state, fan_state)}")

            if now - last_cmd_rx_time > CONTROLLER_CMD_TIMEOUT and not failsafe_active:
                log.warn("No command from Controller ECU -> engaging FAIL-SAFE (Pump/Fan OFF)")
                pump_state, fan_state = PUMP_OFF, FAN_OFF
                failsafe_active = True

            if now - last_status_time >= PERIOD_ACTUATOR_STATUS:
                send(bus, ID_ACTUATOR_STATUS, encode_actuator_status(pump_state, fan_state))
                last_status_time = now

            if now - last_hb_time >= PERIOD_HEARTBEAT:
                send(bus, ID_ACTUATOR_HB, encode_heartbeat(hb_counter))
                hb_counter += 1
                last_hb_time = now

    except KeyboardInterrupt:
        log.info("Actuator ECU shutting down.")
    finally:
        bus.shutdown()


if __name__ == "__main__":
    main()
