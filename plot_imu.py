import csv
import json
import math
from datetime import datetime
import matplotlib.pyplot as plt
from matplotlib.animation import FuncAnimation
from matplotlib.patches import Circle, Polygon
import numpy as np
import paho.mqtt.client as mqtt

BROKER = "test.mosquitto.org"
PORT = 1883
TOPIC = "SBC/3234303933314705002D0042/imu"
CSV_FILE = "trayectoria_imu.csv"

xs, ys = [], []
latest = {"roll": 0.0, "pitch": 0.0, "heading": 0.0}

csv_f = open(CSV_FILE, mode="w", newline="", encoding="utf-8")
writer = csv.writer(csv_f)
writer.writerow(["timestamp", "x", "y", "ax", "ay", "roll", "pitch", "heading"])


def on_connect(client, userdata, flags, reason_code, properties=None):
    print(f"Conectado a {BROKER} -> Suscrito a {TOPIC}")
    client.subscribe(TOPIC)


def on_message(client, userdata, msg):
    try:
        data = json.loads(msg.payload.decode("utf-8"))
        x = float(data["x"])
        y = float(data["y"])
        ax = float(data.get("ax", 0.0))
        ay = float(data.get("ay", 0.0))
        roll = float(data.get("roll", 0.0))
        pitch = float(data.get("pitch", 0.0))
        heading = float(data.get("heading", 0.0))

        # Reinicio automatico al pulsar SW3 en la placa
        if xs and x == 0.0 and y == 0.0 and (xs[-1] != 0.0 or ys[-1] != 0.0):
            xs.clear()
            ys.clear()

        xs.append(x)
        ys.append(y)
        latest["roll"] = roll
        latest["pitch"] = pitch
        latest["heading"] = heading

        writer.writerow([datetime.now().isoformat(), x, y, ax, ay, roll, pitch, heading])
        csv_f.flush()
    except Exception as e:
        print(f"Error leyendo JSON: {e}")


def rotate_points(pts, angle_deg):
    rad = math.radians(-angle_deg)
    c, s = math.cos(rad), math.sin(rad)
    rot = np.array([[c, -s], [s, c]])
    return pts @ rot.T


def get_horizon_polygons(roll_deg, pitch_deg):
    # Escala: 45 grados de pitch desplazan el horizonte hasta el borde del dial
    dy = max(-1.2, min(1.2, -pitch_deg / 45.0))
    sky_raw = np.array([[-2.5, dy], [2.5, dy], [2.5, 2.5], [-2.5, 2.5]])
    ground_raw = np.array([[-2.5, -2.5], [2.5, -2.5], [2.5, dy], [-2.5, dy]])
    return rotate_points(sky_raw, roll_deg), rotate_points(ground_raw, roll_deg)


client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
client.on_connect = on_connect
client.on_message = on_message
client.connect(BROKER, PORT, 60)
client.loop_start()

# Crear figura con 3 paneles: XY | Horizonte artificial | Brujula (Magnetometro)
fig, (ax_xy, ax_hor, ax_comp) = plt.subplots(1, 3, figsize=(16, 5.5))
fig.patch.set_facecolor("#18181b")

# --- Panel 1: Trayectoria planar XY ---
ax_xy.set_facecolor("#27272a")
line, = ax_xy.plot([], [], "c.-", linewidth=1.5, markersize=4, label="Recorrido")
head, = ax_xy.plot([], [], "ro", markersize=8, label="Posición actual")
ax_xy.axhline(0, color="#71717a", linestyle="--", linewidth=0.8)
ax_xy.axvline(0, color="#71717a", linestyle="--", linewidth=0.8)
ax_xy.set_xlabel("X (cm)", color="white")
ax_xy.set_ylabel("Y (cm)", color="white")
ax_xy.tick_params(colors="white")
ax_xy.grid(True, color="#3f3f46")
ax_xy.legend(loc="upper right")

# --- Panel 2: Horizonte Artificial (Attitude Indicator) ---
ax_hor.set_facecolor("#18181b")
ax_hor.set_xlim(-1.15, 1.15)
ax_hor.set_ylim(-1.15, 1.15)
ax_hor.set_aspect("equal")
ax_hor.axis("off")

sky_pts, ground_pts = get_horizon_polygons(0.0, 0.0)
sky_poly = Polygon(sky_pts, closed=True, facecolor="#2563eb", edgecolor="none")
ground_poly = Polygon(ground_pts, closed=True, facecolor="#92400e", edgecolor="none")
horizon_line, = ax_hor.plot([], [], color="white", linewidth=2)

ax_hor.add_patch(sky_poly)
ax_hor.add_patch(ground_poly)

# Recortar cielo y tierra dentro de un circulo tipo instrumento aeronautico
dial_clip = Circle((0, 0), radius=1.0, transform=ax_hor.transData)
sky_poly.set_clip_path(dial_clip)
ground_poly.set_clip_path(dial_clip)
horizon_line.set_clip_path(dial_clip)

# Borde exterior del instrumento y marcas fijas de referencia (alas)
dial_border = Circle((0, 0), radius=1.0, fill=False, edgecolor="#e4e4e7", linewidth=3)
ax_hor.add_patch(dial_border)

# Marcas de grados de pitch (-20, -10, +10, +20) fijas al centro
for deg in (-20, -10, 10, 20):
    y_mark = deg / 45.0
    w_mark = 0.18 if abs(deg) == 20 else 0.10
    ax_hor.plot([-w_mark, w_mark], [y_mark, y_mark], color="white", alpha=0.6, linewidth=1)

# Simbolo fijo de la placa / avion en el centro (amarillo)
ax_hor.plot([-0.35, -0.10, 0.0, 0.10, 0.35], [0.0, 0.0, -0.06, 0.0, 0.0],
            color="#facc15", linewidth=3)
ax_hor.plot([0.0], [0.0], "o", color="#facc15", markersize=5)

# --- Panel 3: Brujula (Magnetometro) ---
ax_comp.set_facecolor("#18181b")
ax_comp.set_xlim(-1.25, 1.25)
ax_comp.set_ylim(-1.25, 1.25)
ax_comp.set_aspect("equal")
ax_comp.axis("off")

ax_comp.add_patch(Circle((0, 0), radius=1.0, facecolor="#27272a", edgecolor="#e4e4e7", linewidth=3))
for angle_deg in range(0, 360, 30):
    rad = math.radians(angle_deg)
    r_in = 0.85 if angle_deg % 90 == 0 else 0.92
    ax_comp.plot([r_in * math.sin(rad), math.sin(rad)],
                 [r_in * math.cos(rad), math.cos(rad)], color="#a1a1aa", linewidth=1.5)

ax_comp.text(0.0, 0.72, "N", color="#ef4444", fontsize=14, fontweight="bold", ha="center", va="center")
ax_comp.text(0.0, -0.72, "S", color="white", fontsize=12, fontweight="bold", ha="center", va="center")
ax_comp.text(0.72, 0.0, "E", color="white", fontsize=12, fontweight="bold", ha="center", va="center")
ax_comp.text(-0.72, 0.0, "W", color="white", fontsize=12, fontweight="bold", ha="center", va="center")

needle_north, = ax_comp.plot([0, 0], [0, 0.6], color="#ef4444", linewidth=4)
needle_south, = ax_comp.plot([0, 0], [0, -0.45], color="#e4e4e7", linewidth=3)
ax_comp.plot([0.0], [0.0], "o", color="#facc15", markersize=7, zorder=5)


def update(_frame):
    roll = latest["roll"]
    pitch = latest["pitch"]
    heading = latest["heading"]

    # Actualizar horizonte artificial
    s_pts, g_pts = get_horizon_polygons(roll, pitch)
    sky_poly.set_xy(s_pts)
    ground_poly.set_xy(g_pts)
    horizon_line.set_data([s_pts[0, 0], s_pts[1, 0]], [s_pts[0, 1], s_pts[1, 1]])
    ax_hor.set_title(
        f"Horizonte Artificial\nRoll: {roll:.1f}° | Pitch: {pitch:.1f}°",
        color="white", fontsize=12, pad=10
    )

    # Actualizar brujula (0° = Norte arriba, sentido horario)
    h_rad = math.radians(heading)
    nx, ny = 0.60 * math.sin(h_rad), 0.60 * math.cos(h_rad)
    sx, sy = -0.45 * math.sin(h_rad), -0.45 * math.cos(h_rad)
    needle_north.set_data([0, nx], [0, ny])
    needle_south.set_data([0, sx], [0, sy])
    ax_comp.set_title(
        f"Brújula (Magnetómetro)\nHeading: {heading:.1f}°",
        color="white", fontsize=12, pad=10
    )

    # Actualizar trayectoria XY
    if xs:
        line.set_data(xs, ys)
        head.set_data([xs[-1]], [ys[-1]])
        margin = 5.0
        ax_xy.set_xlim(min(xs) - margin, max(xs) + margin)
        ax_xy.set_ylim(min(ys) - margin, max(ys) + margin)
        ax_xy.set_title(
            f"Movimiento Planar 2D\nX: {xs[-1]:.2f} cm | Y: {ys[-1]:.2f} cm",
            color="white", fontsize=12, pad=10
        )

    return line, head, sky_poly, ground_poly, horizon_line, needle_north, needle_south


ani = FuncAnimation(fig, update, interval=80, blit=False, cache_frame_data=False)
plt.tight_layout()

try:
    plt.show()
finally:
    client.loop_stop()
    client.disconnect()
    csv_f.close()
    print(f"Datos guardados en {CSV_FILE}")