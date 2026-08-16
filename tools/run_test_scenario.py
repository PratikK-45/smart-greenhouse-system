#!/usr/bin/env python3
"""
Automated end-to-end test harness.

Launches all 4 ECUs as subprocesses and drives them through normal
operation, sensor fault injection, node failure, and recovery, producing
the log evidence used in the Test Report.
"""
import os
import subprocess
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LOGS = os.path.join(ROOT, "logs")
os.makedirs(LOGS, exist_ok=True)

PY = sys.executable


def start(name):
    out = open(os.path.join(LOGS, f"{name}_stdout.log"), "w")
    return subprocess.Popen(
        [PY, os.path.join(ROOT, "ecus", f"{name}.py")],
        stdout=out, stderr=subprocess.STDOUT, cwd=ROOT
    )


def banner(text):
    print("\n" + "=" * 70)
    print(text)
    print("=" * 70)


def main():
    procs = {}
    banner("PHASE 1: Starting all 4 ECUs (Challenge 1 - Normal Operation)")
    for name in ("sensor_ecu", "controller_ecu", "actuator_ecu", "diagnostic_ecu"):
        procs[name] = start(name)
        print(f"Started {name} (pid={procs[name].pid})")
    time.sleep(6)

    banner("PHASE 2: Inject invalid sensor value (Challenge 3 - Sensor Fault)")
    open("/tmp/greenhouse_inject_temp_fault", "w").close()
    print("Trigger armed: Sensor ECU will send Temperature = 200.0 C")
    time.sleep(5)

    banner("PHASE 3: Kill Actuator ECU (Challenge 4 - Node Failure)")
    procs["actuator_ecu"].terminate()
    procs["actuator_ecu"].wait(timeout=5)
    print("Actuator ECU process terminated.")
    time.sleep(6)  # let heartbeat timeout (2s) and command-timeout (5s) trip

    banner("PHASE 4: Restart Actuator ECU (Challenge 5 - Recovery)")
    procs["actuator_ecu"] = start("actuator_ecu")
    print(f"Actuator ECU restarted (pid={procs['actuator_ecu'].pid})")
    time.sleep(6)

    banner("PHASE 5: Missing-message check (Challenge 2) - kill Sensor ECU")
    procs["sensor_ecu"].terminate()
    procs["sensor_ecu"].wait(timeout=5)
    print("Sensor ECU process terminated.")
    time.sleep(5)  # SENSOR_DATA_TIMEOUT=3s (controller) / HEARTBEAT_TIMEOUT=2s (diagnostic)

    banner("PHASE 6: Restart Sensor ECU and let system settle")
    procs["sensor_ecu"] = start("sensor_ecu")
    time.sleep(5)

    banner("TEARDOWN: stopping all ECUs")
    for name, p in procs.items():
        if p.poll() is None:
            p.terminate()
    time.sleep(1)
    for name, p in procs.items():
        if p.poll() is None:
            p.kill()

    banner("TEST SCENARIO COMPLETE - see logs/ for full per-ECU logs")


if __name__ == "__main__":
    main()
