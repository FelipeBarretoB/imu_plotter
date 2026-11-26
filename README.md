# IMU Telemetry Plotter (STM32F407 + LSM9DS1)

This project is part of the [this](https://github.com/FelipeBarretoB/GLStarterKitFW) project, it reads the data from it.

Real-time 2D planar trajectory and artificial horizon visualizer for the **STM32F407 Discovery** board equipped with an **LSM9DS1** IMU sensor. It subscribes to MQTT telemetry, plots XY displacement and Roll/Pitch attitude live using \`matplotlib\`, and logs every sample to a CSV file.

## Features

- **Live 2D Planar Trajectory:** Plots relative (X, Y) displacement in centimeters with automatic trail reset when pressing \`SW1\` on the board.
- **Artificial Horizon (Attitude Indicator):** Real-time Roll and Pitch visualization rendered as an aircraft-style attitude dial.
- **Automatic CSV Logging:** Saves timestamped telemetry (\`timestamp, x, y, ax, ay, roll, pitch\`) to \`trayectoria_imu.csv\` on exit.

## Prerequisites

- Python 3.10+
- Tkinter (\`tk\` package) for the \`matplotlib\` GUI window:
  - Arch / CachyOS: \`sudo pacman -S --needed python python-matplotlib tk\`
  - Ubuntu / Debian: \`sudo apt install -y python3-venv python3-tk\`

## Installation

1. Create and enter the project directory: \`mkdir -p ~/imu-plotter && cd ~/imu-plotter\`
2. Create and activate a virtual environment:
   - Bash / Zsh: \`python -m venv .venv && source .venv/bin/activate\`
   - Fish shell: \`python -m venv .venv && source .venv/bin/activate.fish\`
3. Install dependencies: \`pip install paho-mqtt matplotlib numpy\`

## Usage

Run the visualizer while the STM32F407 board is publishing telemetry:

    python plot_imu.py

- **Slide the board** on a flat surface to trace the (X, Y) path.
- **Tilt the board** to observe live Roll and Pitch angles on the artificial horizon.
- **Press SW1** on the STM32F407 board to reset (X, Y) back to (0.00, 0.00) and clear the plot trail.
- **Close the window** to cleanly disconnect from MQTT and flush \`trayectoria_imu.csv\`.

## MQTT Payload Format

- **Broker:** \`test.mosquitto.org:1883\`
- **Topic:** \`SBC/<device_id>/imu\`
- **JSON Fields:** \`{"x": 1.25, "y": -0.40, "ax": 12.0, "ay": -5.0, "roll": -2.3, "pitch": 1.1}\`
