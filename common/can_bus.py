"""
CAN bus factory.

All ECUs call get_bus() instead of touching python-can directly, so the
same application code runs unmodified on real SocketCAN hardware or the
UDP-multicast fallback backend used in this repo by default (no root or
kernel vcan module required). Both expose the identical can.Bus / Message /
recv() API.

To run on real Linux SocketCAN hardware:
    sudo modprobe vcan
    sudo ip link add dev vcan0 type vcan
    sudo ip link set up vcan0
    export CAN_INTERFACE=socketcan
    export CAN_CHANNEL=vcan0
    python3 ecus/sensor_ecu.py
"""
import os
import can

DEFAULT_INTERFACE = os.environ.get("CAN_INTERFACE", "udp_multicast")
DEFAULT_CHANNEL = os.environ.get("CAN_CHANNEL", "224.0.23.142")
DEFAULT_PORT = int(os.environ.get("CAN_PORT", "10111"))


def get_bus(receive_own_messages: bool = False) -> can.BusABC:
    """Return a configured python-can Bus instance.

    Reads CAN_INTERFACE / CAN_CHANNEL / CAN_PORT from the environment so the
    exact same ECU scripts run unmodified on real SocketCAN hardware.
    """
    if DEFAULT_INTERFACE == "socketcan":
        return can.Bus(interface="socketcan", channel=DEFAULT_CHANNEL,
                        receive_own_messages=receive_own_messages)
    # No-root fallback: UDP multicast bus, same can.Bus API as SocketCAN.
    return can.Bus(
        interface="udp_multicast",
        channel=DEFAULT_CHANNEL,
        port=DEFAULT_PORT,
        receive_own_messages=receive_own_messages,
    )


def send(bus: can.BusABC, arbitration_id: int, data: bytes):
    msg = can.Message(arbitration_id=arbitration_id, data=data, is_extended_id=False)
    bus.send(msg)
