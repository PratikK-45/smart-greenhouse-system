#!/usr/bin/env python3
"""
Sensor ECU
Publishes simulated temperature & humidity readings and a heartbeat.

Fault injection (for testing):
  touch /tmp/greenhouse_inject_temp_fault      -> next reading = 200.0 C
  touch /tmp/greenhouse_inject_humidity_fault  -> next reading = -10 %
  (trigger file is consumed automatically after firing once)
"""
import os
import sys
import time
import random

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from common.can_bus import get_bus, send
from common.can_ids import (
    ID_TEMP, ID_HUMIDITY, ID_SENSOR_HB, NODE_SENSOR,
    PERIOD_SENSOR_DATA, PERIOD_HEARTBEAT,
)
from common.signals import encode_temperature, encode_humidity, encode_heartbeat
from common.logger import EcuLogger

TEMP_FAULT_TRIGGER = "/tmp/greenhouse_inject_temp_fault"
HUMIDITY_FAULT_TRIGGER = "/tmp/greenhouse_inject_humidity_fault"

log = EcuLogger("sensor_ecu")


def read_temperature(state):
    if os.path.exists(TEMP_FAULT_TRIGGER):
        os.remove(TEMP_FAULT_TRIGGER)
        log.warn("FAULT INJECTION: sending out-of-range temperature = 200.0 C")
        return 200.0
    state["temp"] += random.uniform(-0.3, 0.3)
    state["temp"] = max(18.0, min(34.0, state["temp"]))
    return round(state["temp"], 1)


def read_humidity(state):
    if os.path.exists(HUMIDITY_FAULT_TRIGGER):
        os.remove(HUMIDITY_FAULT_TRIGGER)
        log.warn("FAULT INJECTION: sending out-of-range humidity = -10 %")
        return -10
    state["hum"] += random.uniform(-1.5, 1.5)
    state["hum"] = max(35, min(75, state["hum"]))
    return round(state["hum"])


def main():
    bus = get_bus()
    state = {"temp": 24.0, "hum": 55.0}
    hb_counter = 0
    last_data_time = 0.0
    last_hb_time = 0.0

    log.info("Sensor ECU started. Publishing Temperature(0x100) & Humidity(0x101).")
    try:
        while True:
            now = time.time()

            if now - last_data_time >= PERIOD_SENSOR_DATA:
                temp = read_temperature(state)
                hum = read_humidity(state)
                send(bus, ID_TEMP, encode_temperature(temp))
                send(bus, ID_HUMIDITY, encode_humidity(hum))
                log.info(f"TX Temp={temp} C  Humidity={hum} %")
                last_data_time = now

            if now - last_hb_time >= PERIOD_HEARTBEAT:
                send(bus, ID_SENSOR_HB, encode_heartbeat(hb_counter))
                hb_counter += 1
                last_hb_time = now

            time.sleep(0.05)
    except KeyboardInterrupt:
        log.info("Sensor ECU shutting down.")
    finally:
        bus.shutdown()


if __name__ == "__main__":
    main()
