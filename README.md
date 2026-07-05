# 🤖 NudgyBot

**Desktop companion robot** — sees you, talks to you, reacts with facial expressions.

Built with Raspberry Pi 5, a 240×280 full-color LCD, camera, microphone, and servo pan/tilt head. ROS2 under the hood.

```
  ┌─────────────────────────────────┐
  │        NudgyBot Head            │
  │                                 │
  │   👀 Face tracking              │
  │   🎤 Voice chat (LLM + TTS)     │
  │   😊 Animated expressions       │
  │   🔄 Pan/tilt servo gimbal      │
  │                                 │
  │   All ROS2 nodes, modular.      │
  └─────────────────────────────────┘
```

## Project Structure

| Directory | Purpose |
|-----------|---------|
| `nudgycore/` | Python library: HAL drivers, perception, expressions, AI |
| `nudgy_bringup/` | ROS2 package: nodes, launch files, config |

## Quick Start (Raspberry Pi)

```bash
# 1. Install the core library
cd nudgycore && pip install -e ".[pi]"

# 2. Build ROS2 package
cp -r nudgy_bringup ~/ros2_ws/src/
cd ~/ros2_ws && colcon build --symlink-install
source install/setup.bash

# 3. Launch!
ros2 launch nudgy_bringup head.launch.py
```

## Hardware

- Raspberry Pi 5 (Ubuntu 24.04 + ROS2 Jazzy)
- ST7789V2 240×280 RGB LCD (SPI)
- USB Camera with microphone
- 2-axis servo pan/tilt
- Optional: speaker for TTS

## License

MIT
