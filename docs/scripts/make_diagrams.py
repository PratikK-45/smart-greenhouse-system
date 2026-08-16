import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch
import os

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "diagrams")
os.makedirs(OUT, exist_ok=True)


def box(ax, x, y, w, h, text, fc="#EAF2FB", ec="#2C5F8A", fs=10):
    b = FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.02,rounding_size=0.02",
                        linewidth=1.6, edgecolor=ec, facecolor=fc)
    ax.add_patch(b)
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=fs, weight="bold")
    return b


def arrow(ax, x1, y1, x2, y2, text="", color="#333333"):
    a = FancyArrowPatch((x1, y1), (x2, y2), arrowstyle="-|>", mutation_scale=15,
                         linewidth=1.4, color=color)
    ax.add_patch(a)
    if text:
        ax.text((x1 + x2) / 2, (y1 + y2) / 2 + 0.15, text, ha="center", fontsize=8, color=color)


# ---------------------------------------------------------------------------
# 1. Functional block diagram
# ---------------------------------------------------------------------------
fig, ax = plt.subplots(figsize=(9, 5.5))
ax.set_xlim(0, 10); ax.set_ylim(0, 7); ax.axis("off")
ax.set_title("Smart Greenhouse - Functional Block Diagram", fontsize=13, weight="bold")

box(ax, 0.3, 4.6, 2.2, 1.2, "Temperature\nSensor", fc="#FDEBD0")
box(ax, 0.3, 3.0, 2.2, 1.2, "Humidity\nSensor", fc="#FDEBD0")

box(ax, 3.4, 3.6, 3.2, 2.2, "GREENHOUSE\nCONTROL LOGIC\n(hysteresis control law,\nvalidation, safe-mode)", fc="#D6EAF8")

box(ax, 7.4, 4.6, 2.2, 1.2, "Water Pump\n(Actuator)", fc="#D5F5E3")
box(ax, 7.4, 3.0, 2.2, 1.2, "Ventilation Fan\n(Actuator)", fc="#D5F5E3")

box(ax, 3.4, 1.0, 3.2, 1.6, "Diagnostics\n(fault detection,\nevent logging)", fc="#FADBD8")
box(ax, 3.4, 5.9, 3.2, 1.0, "HMI\n(status dashboard)", fc="#E8DAEF")

arrow(ax, 2.5, 5.2, 3.4, 4.7, "Temp")
arrow(ax, 2.5, 3.6, 3.4, 4.2, "Humidity")
arrow(ax, 6.6, 4.9, 7.4, 5.2, "Pump Cmd")
arrow(ax, 6.6, 4.1, 7.4, 3.6, "Fan Cmd")
arrow(ax, 5.0, 3.6, 5.0, 2.6, "status / faults")
arrow(ax, 5.0, 5.8, 5.0, 6.9 - 1.0, "")

ax.text(0.1, 6.6, "Inputs: Temperature, Humidity\nOutputs: Pump ON/OFF, Fan Speed, Fault Alerts\nUser Interaction: HMI console dashboard (read-only view)",
        fontsize=8.5, va="top",
        bbox=dict(boxstyle="round", fc="#FFFFFF", ec="#999999"))

plt.tight_layout()
plt.savefig(os.path.join(OUT, "fig1_functional_block_diagram.png"), dpi=180)
plt.close()

# ---------------------------------------------------------------------------
# 2. ECU architecture / CAN network diagram
# ---------------------------------------------------------------------------
fig, ax = plt.subplots(figsize=(9, 6))
ax.set_xlim(0, 10); ax.set_ylim(0, 8); ax.axis("off")
ax.set_title("ECU Architecture and CAN Network Topology", fontsize=13, weight="bold")

# CAN bus line
ax.plot([1, 9], [4, 4], color="#B03A2E", linewidth=4, zorder=1)
ax.text(9.05, 4, "CAN Bus", fontsize=10, color="#B03A2E", va="center", weight="bold")

nodes = [
    ("Sensor ECU\n(0x100,0x101,\n0x102,0x110)", 1.2, 6.0, "#FDEBD0"),
    ("Controller ECU\n(0x102,0x200,\n0x201,0x210)", 4.0, 6.0, "#D6EAF8"),
    ("Actuator ECU\n(0x300, 0x310)", 6.8, 6.0, "#D5F5E3"),
    ("Diagnostic ECU\n(0x7E0)", 8.6, 1.8, "#FADBD8"),
    ("HMI\n(sniffer, read-only)", 1.2, 1.8, "#E8DAEF"),
]
for label, x, y, color in nodes:
    box(ax, x - 0.9, y - 0.6, 1.8, 1.2, label, fc=color, fs=8.5)
    ax.plot([x, x], [y - 0.6, 4], color="#7f7f7f", linewidth=1.2, linestyle="--", zorder=0)

plt.tight_layout()
plt.savefig(os.path.join(OUT, "fig2_ecu_can_architecture.png"), dpi=180)
plt.close()

print("Diagrams generated:")
for f in os.listdir(OUT):
    if f.endswith(".png"):
        print(" -", f)
