"""
Signal encode/decode helpers (mirrors what a CAN .dbc file would describe:
raw byte layout <-> physical value, resolution, offset).
"""
import struct


def encode_temperature(temp_c: float) -> bytes:
    """int16, little-endian, resolution 0.1 C, signed, offset 0.
    Physical range -40.0..125.0 C. Raw = round(temp_c / 0.1)."""
    raw = int(round(temp_c / 0.1))
    raw = max(-32768, min(32767, raw))
    return struct.pack("<h", raw)


def decode_temperature(data: bytes) -> float:
    raw = struct.unpack("<h", bytes(data[:2]))[0]
    return round(raw * 0.1, 1)


def encode_humidity(humidity_pct: float) -> bytes:
    """uint8, resolution 1%, range 0..100."""
    raw = int(round(humidity_pct))
    raw = max(0, min(100, raw))
    return bytes([raw])


def decode_humidity(data: bytes) -> int:
    return int(data[0])


def encode_heartbeat(counter: int, extra: int = None) -> bytes:
    """uint8 rolling counter (0-255), optional 2nd byte for status/mode."""
    c = counter & 0xFF
    if extra is None:
        return bytes([c])
    return bytes([c, extra & 0xFF])


def decode_heartbeat(data: bytes):
    if len(data) >= 2:
        return data[0], data[1]
    return data[0], None


def encode_actuator_cmd(value: int) -> bytes:
    return bytes([value & 0xFF])


def decode_actuator_cmd(data: bytes) -> int:
    return int(data[0])


def encode_actuator_status(pump_state: int, fan_state: int) -> bytes:
    return bytes([pump_state & 0xFF, fan_state & 0xFF])


def decode_actuator_status(data: bytes):
    return int(data[0]), int(data[1])


def encode_fault(source_node: int, fault_code: int) -> bytes:
    return bytes([source_node & 0xFF, fault_code & 0xFF])


def decode_fault(data: bytes):
    return int(data[0]), int(data[1])
