#!/usr/bin/env python3
"""
Controller ECU
Runs the greenhouse control law, validates sensor input, commands the
Actuator ECU, and switches to SAFE mode on any sensor or comms fault.
"""
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from common.can_bus import get_bus, send
from common.can_ids import (
    ID_TEMP, ID_HUMIDITY, ID_SENSOR_FAULT, ID_PUMP_CMD, ID_FAN_CMD,
    ID_CONTROLLER_HB, NODE_CONTROLLER,
    PUMP_OFF, PUMP_ON, FAN_OFF, FAN_LOW, FAN_MED, FAN_HIGH, FAN_NAMES, PUMP_NAMES,
    MODE_NORMAL, MODE_SAFE, MODE_NAMES,
    FAULT_TEMP_OUT_OF_RANGE, FAULT_HUMIDITY_OUT_OF_RANGE,
    TEMP_PLAUSIBLE_MIN, TEMP_PLAUSIBLE_MAX, HUMIDITY_MIN, HUMIDITY_MAX,
    PERIOD_HEARTBEAT, PERIOD_CMD_REFRESH, SENSOR_DATA_TIMEOUT,
)
from common.signals import (
    decode_temperature, decode_humidity, encode_actuator_cmd,
    encode_heartbeat, encode_fault,
)
from common.logger import EcuLogger

log = EcuLogger("controller_ecu")

FAN_ON_TEMP = 28.0     # C - turn fan on above this
FAN_OFF_TEMP = 26.0    # C - turn fan off below this (hysteresis)
PUMP_ON_HUMIDITY = 45  # % - turn pump on below this
PUMP_OFF_HUMIDITY = 50 # % - turn pump off above this (hysteresis)


def control_law(temp, hum, pump_state, fan_state):
    """Simple hysteresis bang-bang controller for the greenhouse."""
    new_pump = pump_state
    new_fan = fan_state

    if hum < PUMP_ON_HUMIDITY:
        new_pump = PUMP_ON
    elif hum > PUMP_OFF_HUMIDITY:
        new_pump = PUMP_OFF

    if temp > FAN_ON_TEMP:
        new_fan = FAN_HIGH if temp > FAN_ON_TEMP + 4 else FAN_MED
    elif temp < FAN_OFF_TEMP:
        new_fan = FAN_OFF

    return new_pump, new_fan


def main():
    bus = get_bus()
    latest_temp = None
    latest_hum = None
    last_sensor_rx_time = time.time()
    pump_state, fan_state = PUMP_OFF, FAN_OFF
    mode = MODE_NORMAL
    hb_counter = 0
    last_hb_time = 0.0
    last_cmd_time = 0.0
    reported_sensor_timeout = False
    last_sent_pump, last_sent_fan = None, None

    log.info("Controller ECU started. Waiting for sensor data...")
    try:
        while True:
            now = time.time()

            msg = bus.recv(timeout=0.05)
            if msg is not None:
                if msg.arbitration_id == ID_TEMP:
                    t = decode_temperature(msg.data)
                    last_sensor_rx_time = now
                    reported_sensor_timeout = False
                    if t < TEMP_PLAUSIBLE_MIN or t > TEMP_PLAUSIBLE_MAX:
                        log.error(f"Invalid temperature received: {t} C -> entering SAFE mode")
                        mode = MODE_SAFE
                        send(bus, ID_SENSOR_FAULT,
                             encode_fault(NODE_CONTROLLER, FAULT_TEMP_OUT_OF_RANGE))
                        pump_state, fan_state = PUMP_OFF, FAN_LOW  # safe defaults
                    else:
                        latest_temp = t
                        if mode == MODE_SAFE:
                            mode = MODE_NORMAL
                            log.info("Sensor values normal again -> returning to NORMAL mode")

                elif msg.arbitration_id == ID_HUMIDITY:
                    h = decode_humidity(msg.data)
                    last_sensor_rx_time = now
                    if h < HUMIDITY_MIN or h > HUMIDITY_MAX:
                        log.error(f"Invalid humidity received: {h} % -> entering SAFE mode")
                        mode = MODE_SAFE
                        send(bus, ID_SENSOR_FAULT,
                             encode_fault(NODE_CONTROLLER, FAULT_HUMIDITY_OUT_OF_RANGE))
                        pump_state, fan_state = PUMP_OFF, FAN_LOW
                    else:
                        latest_hum = h

            # Missing-message detection: sensor ECU silent too long
            if now - last_sensor_rx_time > SENSOR_DATA_TIMEOUT:
                if not reported_sensor_timeout:
                    log.warn("No sensor data received for >{:.0f}s -> SAFE mode".format(SENSOR_DATA_TIMEOUT))
                    reported_sensor_timeout = True
                mode = MODE_SAFE
                pump_state, fan_state = PUMP_OFF, FAN_LOW

            # Normal control law when we have fresh valid data and are NORMAL
            if mode == MODE_NORMAL and latest_temp is not None and latest_hum is not None:
                pump_state, fan_state = control_law(latest_temp, latest_hum, pump_state, fan_state)

            # Send actuator commands: event-triggered on change, plus periodic refresh
            changed = (pump_state != last_sent_pump) or (fan_state != last_sent_fan)
            due_for_refresh = now - last_cmd_time >= PERIOD_CMD_REFRESH
            if changed or due_for_refresh:
                send(bus, ID_PUMP_CMD, encode_actuator_cmd(pump_state))
                send(bus, ID_FAN_CMD, encode_actuator_cmd(fan_state))
                reason = "CHANGE" if changed else "REFRESH"
                log.info(f"CMD[{reason}] Pump={PUMP_NAMES[pump_state]} Fan={FAN_NAMES[fan_state]} Mode={MODE_NAMES[mode]}")
                last_cmd_time = now
                last_sent_pump, last_sent_fan = pump_state, fan_state

            if now - last_hb_time >= PERIOD_HEARTBEAT:
                send(bus, ID_CONTROLLER_HB, encode_heartbeat(hb_counter, mode))
                hb_counter += 1
                last_hb_time = now

    except KeyboardInterrupt:
        log.info("Controller ECU shutting down.")
    finally:
        bus.shutdown()


if __name__ == "__main__":
    main()
