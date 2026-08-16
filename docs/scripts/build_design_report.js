const {
  Document, Packer, Paragraph, TextRun, HeadingLevel, Table, TableRow, TableCell,
  WidthType, ShadingType, BorderStyle, AlignmentType, ImageRun, PageBreak, LevelFormat,
} = require("docx");
const fs = require("fs");
const path = require("path");

const PAGE_W = 12240, PAGE_H = 15840; // US Letter DXA (portrait)
const TABLE_W = 9360; // total usable width in DXA (6.5in)

function h1(text) {
  return new Paragraph({ text, heading: HeadingLevel.HEADING_1, spacing: { before: 300, after: 150 } });
}
function h2(text) {
  return new Paragraph({ text, heading: HeadingLevel.HEADING_2, spacing: { before: 220, after: 120 } });
}
function p(text, opts = {}) {
  return new Paragraph({ children: [new TextRun({ text, ...opts })], spacing: { after: 120 } });
}
function bullet(text) {
  return new Paragraph({ text, bullet: { level: 0 }, spacing: { after: 60 } });
}

function cell(text, { header = false, width, shade } = {}) {
  return new TableCell({
    width: { size: width, type: WidthType.DXA },
    shading: shade ? { type: ShadingType.CLEAR, fill: shade } : undefined,
    children: [new Paragraph({
      children: [new TextRun({ text: String(text), bold: header, size: header ? 18 : 18 })],
    })],
    margins: { top: 60, bottom: 60, left: 80, right: 80 },
  });
}

function table(headerRow, rows, widths) {
  return new Table({
    width: { size: TABLE_W, type: WidthType.DXA },
    columnWidths: widths,
    rows: [
      new TableRow({
        tableHeader: true,
        children: headerRow.map((t, i) => cell(t, { header: true, width: widths[i], shade: "D6EAF8" })),
      }),
      ...rows.map((r) => new TableRow({
        children: r.map((t, i) => cell(t, { width: widths[i] })),
      })),
    ],
  });
}

function image(file, widthPx, heightPx) {
  const data = fs.readFileSync(path.join(__dirname, "..", "diagrams", file));
  return new Paragraph({
    alignment: AlignmentType.CENTER,
    spacing: { after: 200 },
    children: [new ImageRun({ data, transformation: { width: widthPx, height: heightPx }, type: "png" })],
  });
}

const canMatrixWidths = [1300, 1900, 2400, 2260, 1500];
const canMatrixRows = [
  ["0x100", "Sensor ECU", "Controller ECU", "Temperature", "Periodic, 1 Hz"],
  ["0x101", "Sensor ECU", "Controller ECU", "Humidity", "Periodic, 1 Hz"],
  ["0x102", "Controller ECU", "Diagnostic ECU", "Sensor Fault Notify", "Event (on fault)"],
  ["0x110", "Sensor ECU", "Diagnostic ECU", "Sensor Heartbeat", "Periodic, 2 Hz"],
  ["0x200", "Controller ECU", "Actuator ECU", "Pump Command", "Event (on change, 2s refresh)"],
  ["0x201", "Controller ECU", "Actuator ECU", "Fan Command", "Event (on change, 2s refresh)"],
  ["0x210", "Controller ECU", "Diagnostic ECU", "Controller Heartbeat + Mode", "Periodic, 2 Hz"],
  ["0x300", "Actuator ECU", "Controller ECU, Diagnostic ECU", "Actuator Status (pump, fan)", "Periodic, 1 Hz"],
  ["0x310", "Actuator ECU", "Diagnostic ECU", "Actuator Heartbeat", "Periodic, 2 Hz"],
  ["0x7E0", "Diagnostic ECU", "All ECUs (broadcast)", "Fault Report (source, code)", "Event (on any fault)"],
];

const signalWidths = [1600, 1800, 1800, 2200, 1960];
const signalRows = [
  ["Temperature", "0.1 °C", "-40.0 .. 125.0 °C", "int16 LE, raw = value / 0.1", "2"],
  ["Humidity", "1 %", "0 .. 100 %", "uint8, raw = value", "1"],
  ["Pump Command", "n/a", "0=OFF, 1=ON", "uint8 enum", "1"],
  ["Fan Command", "n/a", "0=OFF,1=LOW,2=MED,3=HIGH", "uint8 enum", "1"],
  ["Heartbeat Counter", "1 count", "0 .. 255 (rolling)", "uint8, wraps at 255", "1 (+1 opt. status)"],
  ["Fault Code", "n/a", "see Table 4", "byte0=source node, byte1=code", "2"],
];

const doc = new Document({
  sections: [
    {
      properties: { page: { size: { width: PAGE_W, height: PAGE_H }, margin: { top: 1080, bottom: 1080, left: 1080, right: 1080 } } },
      children: [
        new Paragraph({ text: "System Design Report", heading: HeadingLevel.TITLE, alignment: AlignmentType.CENTER, spacing: { after: 60 } }),
        new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: 60 },
          children: [new TextRun({ text: "Smart Greenhouse — Distributed System over SocketCAN", italics: true, size: 24 })] }),
        new Paragraph({ alignment: AlignmentType.CENTER,
          children: [new TextRun({ text: "Problem Statement 2: Design and Implement a Distributed System Using SocketCAN", size: 20, color: "555555" })],
          spacing: { after: 400 } }),

        h1("1. Problem Description"),
        p("The Smart Greenhouse is selected as the target application (Option 1). The system automates two core greenhouse functions — soil/air humidity regulation via a water pump, and temperature regulation via a ventilation fan — using a distributed architecture of four software Electronic Control Units (ECUs) that communicate exclusively over a CAN bus, implemented using SocketCAN (python-can) so the exact same application code runs on real CAN hardware or a virtual bus."),
        p("The system must operate correctly under normal conditions, detect and report missing CAN messages, detect and safely handle invalid sensor values, tolerate the unexpected failure of any single ECU, and recover automatically once a failed ECU restarts."),

        h1("2. Functional Analysis"),
        h2("2.1 System Objectives"),
        bullet("Maintain greenhouse humidity within an acceptable band by actuating a water pump."),
        bullet("Maintain greenhouse temperature within an acceptable band by actuating a ventilation fan."),
        bullet("Detect sensor faults, communication faults, and node failures, and respond safely."),
        bullet("Provide visibility into system state via a live HMI dashboard and a diagnostic event log."),
        h2("2.2 Inputs, Outputs, Sensors, Actuators, User Interaction"),
        bullet("Inputs (sensors): Temperature sensor, Humidity sensor."),
        bullet("Outputs (actuators): Water pump (ON/OFF), Ventilation fan (OFF/LOW/MED/HIGH)."),
        bullet("User interaction: read-only HMI console dashboard; fault-injection CLI tool for test purposes."),
        h2("2.3 Functional Block Diagram"),
        image("fig1_functional_block_diagram.png", 560, 340),

        h1("3. ECU Identification"),
        p("The system is decomposed into four independent ECUs, each implemented as a separate Python process/application communicating only via CAN messages (no shared memory or direct function calls between ECUs). This satisfies the minimum requirement of 4 ECUs with clearly separated responsibilities."),
        table(
          ["ECU", "Responsibility"],
          [
            ["Sensor ECU", "Reads (simulated) temperature & humidity sensors; publishes readings periodically; publishes its own heartbeat."],
            ["Controller ECU", "Runs the greenhouse control law; validates incoming sensor values; commands the Actuator ECU; detects sensor/communication faults and switches to SAFE mode; publishes heartbeat + mode."],
            ["Actuator ECU", "Drives the (simulated) pump & fan hardware from Controller commands; publishes actuator status and heartbeat; fails safe (pump/fan OFF) if the Controller goes silent."],
            ["Diagnostic ECU", "Passively monitors all CAN traffic; tracks heartbeats from every node; detects missing messages / node timeouts; relays and broadcasts consolidated fault reports; maintains a persistent, timestamped event log."],
          ],
          [2400, 6960]
        ),
        h2("3.1 ECU / CAN Network Architecture"),
        image("fig2_ecu_can_architecture.png", 560, 380),

        new Paragraph({ children: [new PageBreak()] }),
        h1("4. CAN Network Design — CAN Matrix"),
        p("The CAN matrix below defines 10 unique messages (minimum requirement: 8), of which 6 are periodic and 4 are event-triggered (minimum requirement: 2 of each). Standard (11-bit) identifiers are used throughout; lower IDs are given to time-critical sensor data, and broadcast diagnostics use a high ID (0x7E0) so they do not contend for bus priority with control-loop traffic."),
        table(["CAN ID", "Transmitter", "Receiver(s)", "Signal", "Timing"], canMatrixRows, canMatrixWidths),

        h1("5. Message Definition — Signal Specification"),
        p("All multi-byte signals use little-endian byte order. Node identifiers used inside heartbeat/fault payloads: Sensor=0x01, Controller=0x02, Actuator=0x03, Diagnostic=0x04."),
        table(["Signal", "Resolution", "Range", "Encoding", "Bytes"], signalRows, signalWidths),
        h2("5.1 Fault Codes (used in Sensor Fault Notify and Fault Report messages)"),
        table(
          ["Code", "Meaning"],
          [
            ["0x00", "No fault (idle / not used)"],
            ["0x01", "Temperature out of plausible range"],
            ["0x02", "Humidity out of plausible range"],
            ["0x10", "Sensor ECU heartbeat timeout (node presumed down)"],
            ["0x11", "Controller ECU heartbeat timeout (node presumed down)"],
            ["0x12", "Actuator ECU heartbeat timeout (node presumed down)"],
          ],
          [2000, 7360]
        ),

        h1("6. Design Decisions"),
        bullet("SocketCAN abstraction: a single get_bus() factory (common/can_bus.py) selects the python-can backend from environment variables. The identical ECU application code runs unmodified on real SocketCAN hardware (CAN_INTERFACE=socketcan, CAN_CHANNEL=vcan0) or, in this environment (no root / no kernel vcan module), a UDP-multicast virtual bus that shares the exact same can.Bus / Message / recv() API — this is a supported python-can backend, not a custom simulation shim."),
        bullet("Each ECU is a fully independent OS process; ECUs are killed and restarted with standard process signals to exercise the Node Failure / Recovery challenges realistically, with no in-process cheating."),
        bullet("Hysteresis control law (separate ON/OFF thresholds for pump and fan) prevents actuator relay chatter near the setpoint."),
        bullet("Fail-safe design: the Controller enters SAFE mode (pump OFF, fan LOW) on any invalid sensor value or sensor-data timeout; the Actuator independently fails safe (pump/fan OFF) if it stops hearing from the Controller, so a single point of failure never leaves an actuator stuck in an unsafe state."),
        bullet("Diagnostics are decentralized in detection but centralized in reporting: every ECU sends a heartbeat; the Diagnostic ECU is the single arbiter of node-liveness and the sole publisher of the broadcast Fault Report (0x7E0), giving all nodes (and the HMI) one consistent view of system health."),
        bullet("Event log format mirrors the WARNING / Timestamp / Action structure given in the assignment specification (logs/diagnostic_events.log)."),
      ],
    },
  ],
});

Packer.toBuffer(doc).then((buf) => {
  fs.writeFileSync(path.join(__dirname, "..", "System_Design_Report.docx"), buf);
  console.log("Design report written.");
});
