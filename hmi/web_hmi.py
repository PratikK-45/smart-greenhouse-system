#!/usr/bin/env python3
"""
Web HMI - CAN Bus Diagnostic Console

Launches all 4 ECUs as subprocesses and serves a live web dashboard
(hmi/static/index.html) over Server-Sent Events, with a Test Console for
one-click fault injection and node kill/restart.

Run:
    python3 hmi/web_hmi.py
Then open:
    http://127.0.0.1:8420
"""
import os
import sys
import time
import json
import threading
import subprocess
import collections

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from flask import Flask, Response, send_from_directory, jsonify

from common.can_bus import get_bus
from common.can_ids import (
    ID_TEMP, ID_HUMIDITY, ID_PUMP_CMD, ID_FAN_CMD, ID_ACTUATOR_STATUS,
    ID_SENSOR_HB, ID_CONTROLLER_HB, ID_ACTUATOR_HB, ID_FAULT_REPORT,
    NODE_SENSOR, NODE_CONTROLLER, NODE_ACTUATOR, NODE_NAMES,
    FAN_NAMES, PUMP_NAMES, MODE_NAMES, FAULT_NAMES, HEARTBEAT_TIMEOUT,
    ALL_MESSAGE_IDS,
)
from common.signals import (
    decode_temperature, decode_humidity, decode_actuator_status,
    decode_heartbeat, decode_fault,
)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LOG_DIR = os.path.join(ROOT, "logs")
os.makedirs(LOG_DIR, exist_ok=True)

app = Flask(__name__, static_folder=os.path.join(os.path.dirname(__file__), "static"))

LOCK = threading.Lock()
STATE = {
    "temp": None, "hum": None,
    "pump": None, "fan": None,
    "mode": None,
    "hb_last_seen": {str(NODE_SENSOR): None, str(NODE_CONTROLLER): None, str(NODE_ACTUATOR): None},
    "history": collections.deque(maxlen=90),   # [{t, temp, hum}]
    "events": collections.deque(maxlen=60),     # [{ts, level, node, message}]
    "frames": collections.deque(maxlen=40),     # [{ts, id, name, data}]
    "started_at": time.time(),
}

# ---------------------------------------------------------------------------
# ECU process orchestration - lets the Test Console kill/restart real OS
# processes and inject real faults with one click, instead of needing
# separate terminals + the CLI tools.
# ---------------------------------------------------------------------------
ECU_SCRIPTS = {
    "sensor": "ecus/sensor_ecu.py",
    "controller": "ecus/controller_ecu.py",
    "actuator": "ecus/actuator_ecu.py",
    "diagnostic": "ecus/diagnostic_ecu.py",
}
ECU_LABELS = {
    "sensor": "Sensor ECU", "controller": "Controller ECU",
    "actuator": "Actuator ECU", "diagnostic": "Diagnostic ECU",
}
PROC_LOCK = threading.Lock()
PROCS = {name: None for name in ECU_SCRIPTS}

FAULT_TRIGGERS = {
    "temp": "/tmp/greenhouse_inject_temp_fault",
    "humidity": "/tmp/greenhouse_inject_humidity_fault",
}


def start_node(name):
    with PROC_LOCK:
        proc = PROCS.get(name)
        if proc is not None and proc.poll() is None:
            return False  # already running
        out = open(os.path.join(LOG_DIR, f"{name}_stdout.log"), "a")
        PROCS[name] = subprocess.Popen(
            [sys.executable, ECU_SCRIPTS[name]], stdout=out, stderr=subprocess.STDOUT, cwd=ROOT
        )
    return True


def kill_node(name):
    with PROC_LOCK:
        proc = PROCS.get(name)
        if proc is None or proc.poll() is not None:
            return False  # already stopped
        proc.terminate()
        try:
            proc.wait(timeout=3)
        except subprocess.TimeoutExpired:
            proc.kill()
    return True


def node_process_alive(name):
    proc = PROCS.get(name)
    return proc is not None and proc.poll() is None


def start_all_nodes():
    for name in ECU_SCRIPTS:
        start_node(name)


def shutdown_all_nodes():
    for name in ECU_SCRIPTS:
        with PROC_LOCK:
            proc = PROCS.get(name)
            if proc is not None and proc.poll() is None:
                proc.terminate()


def node_name(n):
    return NODE_NAMES.get(n, f"0x{n:02X}")


def push_event(level, node, message):
    STATE["events"].append({
        "ts": time.strftime("%H:%M:%S"),
        "level": level,
        "node": node,
        "message": message,
    })


def can_listener():
    bus = get_bus()
    last_hist_push = 0.0
    while True:
        msg = bus.recv(timeout=0.2)
        now = time.time()
        with LOCK:
            if msg is not None:
                mid = msg.arbitration_id
                name = ALL_MESSAGE_IDS.get(mid, f"0x{mid:03X}")
                data_hex = " ".join(f"{b:02X}" for b in msg.data)
                STATE["frames"].append({
                    "ts": time.strftime("%H:%M:%S"),
                    "id": f"0x{mid:03X}",
                    "name": name,
                    "data": data_hex,
                })

                if mid == ID_TEMP:
                    STATE["temp"] = decode_temperature(msg.data)
                elif mid == ID_HUMIDITY:
                    STATE["hum"] = decode_humidity(msg.data)
                elif mid == ID_ACTUATOR_STATUS:
                    p, f = decode_actuator_status(msg.data)
                    STATE["pump"], STATE["fan"] = p, f
                elif mid == ID_CONTROLLER_HB:
                    _, mode = decode_heartbeat(msg.data)
                    STATE["mode"] = mode
                    STATE["hb_last_seen"][str(NODE_CONTROLLER)] = now
                elif mid == ID_SENSOR_HB:
                    STATE["hb_last_seen"][str(NODE_SENSOR)] = now
                elif mid == ID_ACTUATOR_HB:
                    STATE["hb_last_seen"][str(NODE_ACTUATOR)] = now
                elif mid == ID_FAULT_REPORT:
                    src, code = decode_fault(msg.data)
                    fault_name = FAULT_NAMES.get(code, f"0x{code:02X}")
                    push_event("WARNING", node_name(src), fault_name.replace("_", " "))

            # sample history at ~1Hz regardless of message arrival
            if now - last_hist_push >= 1.0:
                if STATE["temp"] is not None or STATE["hum"] is not None:
                    STATE["history"].append({
                        "t": time.strftime("%H:%M:%S"),
                        "temp": STATE["temp"],
                        "hum": STATE["hum"],
                    })
                last_hist_push = now


def health_status(node_id):
    ts = STATE["hb_last_seen"].get(str(node_id))
    if ts is None:
        return "unknown"
    return "alive" if (time.time() - ts) <= HEARTBEAT_TIMEOUT else "timeout"


@app.route("/")
def index():
    return send_from_directory(app.static_folder, "index.html")


@app.route("/api/inject/<kind>", methods=["POST"])
def api_inject(kind):
    if kind not in FAULT_TRIGGERS:
        return jsonify({"ok": False, "error": "unknown fault kind"}), 400
    open(FAULT_TRIGGERS[kind], "w").close()
    with LOCK:
        push_event("INFO", "Test Console", f"Fault injection armed: {kind}")
    return jsonify({"ok": True})


@app.route("/api/node/<name>/kill", methods=["POST"])
def api_kill(name):
    if name not in ECU_SCRIPTS:
        return jsonify({"ok": False, "error": "unknown node"}), 400
    did = kill_node(name)
    with LOCK:
        push_event("WARNING" if did else "INFO", ECU_LABELS[name],
                    "Process killed via Test Console" if did else "Already stopped")
    return jsonify({"ok": True, "killed": did})


@app.route("/api/node/<name>/restart", methods=["POST"])
def api_restart(name):
    if name not in ECU_SCRIPTS:
        return jsonify({"ok": False, "error": "unknown node"}), 400
    did = start_node(name)
    with LOCK:
        push_event("INFO", ECU_LABELS[name],
                    "Process restarted via Test Console" if did else "Already running")
    return jsonify({"ok": True, "started": did})


@app.route("/api/nodes", methods=["GET"])
def api_nodes():
    return jsonify({name: node_process_alive(name) for name in ECU_SCRIPTS})


@app.route("/stream")
def stream():
    def gen():
        while True:
            with LOCK:
                payload = {
                    "temp": STATE["temp"],
                    "hum": STATE["hum"],
                    "pump": STATE["pump"],
                    "pump_name": PUMP_NAMES.get(STATE["pump"], "--"),
                    "fan": STATE["fan"],
                    "fan_name": FAN_NAMES.get(STATE["fan"], "--"),
                    "mode": STATE["mode"],
                    "mode_name": MODE_NAMES.get(STATE["mode"], "--"),
                    "nodes": {
                        "sensor": health_status(NODE_SENSOR),
                        "controller": health_status(NODE_CONTROLLER),
                        "actuator": health_status(NODE_ACTUATOR),
                    },
                    "processes": {name: node_process_alive(name) for name in ECU_SCRIPTS},
                    "history": list(STATE["history"]),
                    "events": list(STATE["events"])[-20:],
                    "frames": list(STATE["frames"])[-25:],
                    "uptime": round(time.time() - STATE["started_at"]),
                }
            yield f"data: {json.dumps(payload)}\n\n"
            time.sleep(0.3)
    return Response(gen(), mimetype="text/event-stream")


if __name__ == "__main__":
    t = threading.Thread(target=can_listener, daemon=True)
    t.start()
    start_all_nodes()
    print("Starting all 4 ECUs and Web HMI at http://127.0.0.1:8420")
    try:
        app.run(host="0.0.0.0", port=8420, debug=False, threaded=True)
    finally:
        shutdown_all_nodes()
