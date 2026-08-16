# Smart Greenhouse — Distributed System over SocketCAN

A distributed embedded-systems project: 4 independent ECUs (Sensor,
Controller, Actuator, Diagnostic) communicating exclusively over a CAN bus
via SocketCAN, plus a console HMI, a web dashboard with a one-click Test
Console, and full design/test documentation.

Built for **Problem Statement 2: Design and Implement a Distributed System
Using SocketCAN** (Smart Greenhouse option).

![Dashboard normal operation](docs/screenshots/dashboard_1_normal_operation.png)

## Project structure

```
.
├── common/                CAN matrix, signal codec, bus factory, logger
│   ├── can_ids.py           Message IDs, node IDs, fault codes, timing
│   ├── signals.py           Signal encode/decode (mirrors a CAN .dbc)
│   ├── can_bus.py           Bus factory — SocketCAN or the no-root fallback
│   └── logger.py            Shared timestamped logger
├── ecus/                  The 4 independent ECU applications
│   ├── sensor_ecu.py         Temperature (0x100), Humidity (0x101), heartbeat (0x110)
│   ├── controller_ecu.py     Control law, validation, safe-mode, commands (0x200/0x201)
│   ├── actuator_ecu.py       Executes commands, status (0x300), heartbeat (0x310), fail-safe
│   └── diagnostic_ecu.py     Timeout detection, fault broadcast (0x7E0), event log
├── hmi/                   Human-machine interfaces
│   ├── hmi.py                Console dashboard (read-only, sniffs the bus)
│   ├── web_hmi.py            Web dashboard + Test Console backend (Flask/SSE)
│   └── static/index.html     Web dashboard front-end
├── tools/                 CLI utilities
│   ├── inject_fault.py       One-shot invalid-sensor-value injector
│   ├── candump.py            Raw CAN traffic viewer
│   └── run_test_scenario.py  Automated end-to-end verification harness
├── docs/                  Design & test deliverables
│   ├── System_Design_Report.docx
│   ├── Test_Report.docx
│   ├── diagrams/            Functional block & ECU/CAN architecture diagrams
│   ├── screenshots/         Dashboard & Test Console evidence (used in Test Report)
│   └── scripts/             Regenerates the diagrams and both .docx reports
├── requirements.txt
├── LICENSE
└── .gitignore
```

## Setup

```bash
git clone <this-repo-url>
cd greenhouse-can
pip install -r requirements.txt --break-system-packages
```

## Running it — Option A: web dashboard + one-click Test Console (recommended)

```bash
python3 hmi/web_hmi.py
```

This single command launches all 4 ECUs **and** the dashboard together.
Open **http://127.0.0.1:8420** (or `http://localhost:8420` from Windows when
running inside WSL2, which forwards localhost automatically).

The dashboard is a live, read-only view of the bus — temperature/humidity
traces, pump/fan state, per-ECU health lights, a scrolling raw-CAN-frame
ticker, and the diagnostic fault/event log — plus a **Test Console** panel
with one-click buttons to:

- Inject an invalid Temperature (200.0 °C) or Humidity (-10 %) reading
- Kill / Restart any of the 4 ECUs individually, as real OS processes

Every click has a real, visible effect: Kill/Restart buttons toggle based on
actual process state, Node Health reflects real CAN heartbeat timeouts (not
just "process running"), and every action is logged alongside the faults the
system detects on its own.

![Test Console](docs/screenshots/test_console_1_normal.png)

## Running it — Option B: separate terminals + console HMI

```bash
python3 ecus/sensor_ecu.py       # terminal 1
python3 ecus/controller_ecu.py   # terminal 2
python3 ecus/actuator_ecu.py     # terminal 3
python3 ecus/diagnostic_ecu.py   # terminal 4
python3 hmi/hmi.py               # terminal 5 (optional console dashboard)
```

**Don't run Option A and B at the same time** — `web_hmi.py` starts its own
copies of all 4 ECUs, and two Sensor ECUs publishing on the same bus at once
produces confusing, overlapping traffic. Pick one.

Trigger a fault or watch raw traffic from another terminal:

```bash
python3 tools/inject_fault.py temp        # Temperature = 200.0 C
python3 tools/inject_fault.py humidity    # Humidity = -10 %
python3 tools/candump.py                  # live raw CAN frames
```

## Automated verification run

```bash
python3 tools/run_test_scenario.py
```

Starts all 4 ECUs, runs normal operation, injects an invalid temperature
reading, kills and restarts the Actuator ECU, then kills and restarts the
Sensor ECU, writing full evidence to `logs/` (created at runtime, gitignored).

## Running on real SocketCAN hardware

By default no environment variables are needed: `common/can_bus.py` falls
back to python-can's `udp_multicast` backend, which exposes the **identical**
`can.Bus` / `Message` / `recv()` API as SocketCAN — so ECU application code
is byte-for-byte the same either way. On real Linux SocketCAN hardware:

```bash
sudo modprobe vcan
sudo ip link add dev vcan0 type vcan
sudo ip link set up vcan0
export CAN_INTERFACE=socketcan
export CAN_CHANNEL=vcan0
```

Then run any of the commands above unmodified.

## CAN Matrix summary

10 unique messages — 6 periodic, 4 event-triggered. Full rationale, signal
resolutions/ranges, and fault codes are in `docs/System_Design_Report.docx`.

| ID | Transmitter | Receiver(s) | Signal | Timing |
|---|---|---|---|---|
| 0x100 | Sensor | Controller | Temperature | Periodic 1 Hz |
| 0x101 | Sensor | Controller | Humidity | Periodic 1 Hz |
| 0x102 | Controller | Diagnostic | Sensor Fault Notify | Event |
| 0x110 | Sensor | Diagnostic | Sensor Heartbeat | Periodic 2 Hz |
| 0x200 | Controller | Actuator | Pump Command | Event + 2 s refresh |
| 0x201 | Controller | Actuator | Fan Command | Event + 2 s refresh |
| 0x210 | Controller | Diagnostic | Controller Heartbeat + Mode | Periodic 2 Hz |
| 0x300 | Actuator | Controller, Diagnostic | Actuator Status | Periodic 1 Hz |
| 0x310 | Actuator | Diagnostic | Actuator Heartbeat | Periodic 2 Hz |
| 0x7E0 | Diagnostic | All (broadcast) | Fault Report | Event |

## Regenerating the reports / diagrams

```bash
cd docs/scripts
npm install
npm run build:all      # diagrams -> System_Design_Report.docx -> Test_Report.docx
```

## Documentation

- **`docs/System_Design_Report.docx`** — functional analysis, ECU
  architecture, CAN matrix, signal specification, design decisions.
- **`docs/Test_Report.docx`** — test cases, dashboard/Test-Console
  screenshots, raw log evidence, observations, conclusions.

## License

MIT — see [LICENSE](LICENSE).
