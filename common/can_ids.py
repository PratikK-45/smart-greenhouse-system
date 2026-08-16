"""
Smart Greenhouse - CAN Matrix Definitions

Single source of truth for message IDs, ownership, periodicity, and
signal encodings. See docs/System_Design_Report.docx for the full
CAN matrix table and rationale.
"""

# ---------------------------------------------------------------------------
# Node (ECU) identifiers - used inside heartbeat / fault-report payloads
# ---------------------------------------------------------------------------
NODE_SENSOR = 0x01
NODE_CONTROLLER = 0x02
NODE_ACTUATOR = 0x03
NODE_DIAGNOSTIC = 0x04

NODE_NAMES = {
    NODE_SENSOR: "Sensor ECU",
    NODE_CONTROLLER: "Controller ECU",
    NODE_ACTUATOR: "Actuator ECU",
    NODE_DIAGNOSTIC: "Diagnostic ECU",
}

# ---------------------------------------------------------------------------
# CAN Matrix - 10 unique messages (>= 8 required)
#   6 periodic  : ID_TEMP, ID_HUMIDITY, ID_SENSOR_HB, ID_CONTROLLER_HB,
#                 ID_ACTUATOR_STATUS, ID_ACTUATOR_HB
#   4 event-triggered: ID_SENSOR_FAULT, ID_PUMP_CMD, ID_FAN_CMD, ID_FAULT_REPORT
# ---------------------------------------------------------------------------

# Sensor ECU -> Controller ECU        | periodic, 1 Hz
ID_TEMP = 0x100
# Sensor ECU -> Controller ECU        | periodic, 1 Hz
ID_HUMIDITY = 0x101
# Controller ECU -> Diagnostic ECU    | event, on fault detection
ID_SENSOR_FAULT = 0x102
# Sensor ECU -> Diagnostic ECU        | periodic, 2 Hz (heartbeat)
ID_SENSOR_HB = 0x110

# Controller ECU -> Actuator ECU      | event, on command change (+ 2s refresh)
ID_PUMP_CMD = 0x200
# Controller ECU -> Actuator ECU      | event, on command change (+ 2s refresh)
ID_FAN_CMD = 0x201
# Controller ECU -> Diagnostic ECU    | periodic, 2 Hz (heartbeat + mode)
ID_CONTROLLER_HB = 0x210

# Actuator ECU -> Controller/Diagnostic ECU | periodic, 1 Hz
ID_ACTUATOR_STATUS = 0x300
# Actuator ECU -> Diagnostic ECU      | periodic, 2 Hz (heartbeat)
ID_ACTUATOR_HB = 0x310

# Diagnostic ECU -> All ECUs (broadcast) | event, on any fault/timeout
ID_FAULT_REPORT = 0x7E0

ALL_MESSAGE_IDS = {
    ID_TEMP: "Temperature",
    ID_HUMIDITY: "Humidity",
    ID_SENSOR_FAULT: "Sensor Fault Notify",
    ID_SENSOR_HB: "Sensor Heartbeat",
    ID_PUMP_CMD: "Pump Command",
    ID_FAN_CMD: "Fan Command",
    ID_CONTROLLER_HB: "Controller Heartbeat",
    ID_ACTUATOR_STATUS: "Actuator Status",
    ID_ACTUATOR_HB: "Actuator Heartbeat",
    ID_FAULT_REPORT: "Fault Report (broadcast)",
}

# ---------------------------------------------------------------------------
# Actuator command / state enums
# ---------------------------------------------------------------------------
PUMP_OFF, PUMP_ON = 0, 1
FAN_OFF, FAN_LOW, FAN_MED, FAN_HIGH = 0, 1, 2, 3

FAN_NAMES = {FAN_OFF: "OFF", FAN_LOW: "LOW", FAN_MED: "MED", FAN_HIGH: "HIGH"}
PUMP_NAMES = {PUMP_OFF: "OFF", PUMP_ON: "ON"}

# ---------------------------------------------------------------------------
# Controller operating mode (sent in ID_CONTROLLER_HB byte[1])
# ---------------------------------------------------------------------------
MODE_NORMAL = 0
MODE_SAFE = 1
MODE_NAMES = {MODE_NORMAL: "NORMAL", MODE_SAFE: "SAFE"}

# ---------------------------------------------------------------------------
# Fault codes (used in ID_SENSOR_FAULT and ID_FAULT_REPORT payloads)
# ---------------------------------------------------------------------------
FAULT_NONE = 0x00
FAULT_TEMP_OUT_OF_RANGE = 0x01
FAULT_HUMIDITY_OUT_OF_RANGE = 0x02
FAULT_SENSOR_TIMEOUT = 0x10
FAULT_CONTROLLER_TIMEOUT = 0x11
FAULT_ACTUATOR_TIMEOUT = 0x12

FAULT_NAMES = {
    FAULT_NONE: "NONE",
    FAULT_TEMP_OUT_OF_RANGE: "TEMP_OUT_OF_RANGE",
    FAULT_HUMIDITY_OUT_OF_RANGE: "HUMIDITY_OUT_OF_RANGE",
    FAULT_SENSOR_TIMEOUT: "SENSOR_ECU_TIMEOUT",
    FAULT_CONTROLLER_TIMEOUT: "CONTROLLER_ECU_TIMEOUT",
    FAULT_ACTUATOR_TIMEOUT: "ACTUATOR_ECU_TIMEOUT",
}

# ---------------------------------------------------------------------------
# Signal ranges / resolutions (Task 4 - Signal Specification)
# ---------------------------------------------------------------------------
TEMP_RESOLUTION = 0.1        # deg C per LSB
TEMP_MIN, TEMP_MAX = -40.0, 125.0   # physical sensor range
TEMP_PLAUSIBLE_MIN, TEMP_PLAUSIBLE_MAX = -10.0, 60.0  # greenhouse plausibility window

HUMIDITY_RESOLUTION = 1      # % per LSB
HUMIDITY_MIN, HUMIDITY_MAX = 0, 100

# ---------------------------------------------------------------------------
# Timing (seconds)
# ---------------------------------------------------------------------------
PERIOD_SENSOR_DATA = 1.0
PERIOD_HEARTBEAT = 0.5
PERIOD_ACTUATOR_STATUS = 1.0
PERIOD_CMD_REFRESH = 2.0

HEARTBEAT_TIMEOUT = 2.0       # missed >= ~4 heartbeats => node considered DOWN
SENSOR_DATA_TIMEOUT = 3.0     # missed >= 3 sensor updates => sensor considered DOWN
