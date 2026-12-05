# Hardware: the two ESP32 boards, and how real drones would connect

Say this on stage, every time: **"These boards are a radio stand-in, not flight hardware. We design
our own Kezek drones, with a flight controller, GPS, camera and our computer on board. Today you see
them as a digital twin; we build the first ones after the hackathon."**

## 1. What the boards do

```
 ESP32-E  "drone board"            ESP-NOW radio, 2.4 GHz          ESP32 DevKit "ground board"     USB      Laptop
 power bank, built-in LED   ---- heartbeat 5x per second ---->     BOOT button, built-in LED  ------------>  Kezek app
                            <--- "verify"/"fly" LED command ----                              <------------
```

| Action | What happens in the app |
|---|---|
| Drone board powered | Hardware page: "Drone board 2 alive", heartbeat counter rising |
| **Unplug the power bank** | After 1.5 s of silence (`hardware.heartbeat_timeout_s`), Drone 2 is lost at that frame of the mission |
| **Press BOOT on the ground board** | Ground link cut at that frame (press again to restore); ground board LED goes off |
| Simulated Drone 2 verifying a plot | Drone board LED on |
| Simulated Drone 2's proof flight shows a fix worked (Mission control, **Fix and prove**, v3) | Drone board LED blinks three times |

Code: `firmware/kezek_ground/kezek_ground.ino`, `firmware/kezek_drone/kezek_drone.ino`,
`kezek/hardware.py` (message parsing, heartbeat timeout, serial reader, virtual boards),
`app/views/hardware.py` (Hardware page), and the hook in `app/views/mission.py` (`check_hardware`).

## 2. What you need

- ESP32 DevKit (ESP32-WROOM-32) = ground board, and your ESP32-E board = drone board
- 2 USB **data** cables (some cables only charge: if no port appears, try another cable)
- A USB power bank for the drone board
- Arduino IDE 2 (arduino.cc/en/software)

## 3. Flash the boards (once, about 20 minutes)

1. Install **Arduino IDE 2**. Open it.
2. **File -> Preferences -> Additional boards manager URLs**, paste:
   `https://espressif.github.io/arduino-esp32/package_esp32_index.json` -> OK.
3. **Tools -> Board -> Boards Manager**, search **esp32**, install **"esp32 by Espressif Systems"**.
4. Plug in the **DevKit**. If no new port appears under **Tools -> Port**, install the USB driver
   printed on the chip next to the USB socket: **CP210x** (Silicon Labs) or **CH340** (WCH).
5. **File -> Open** `firmware\kezek_ground\kezek_ground.ino`.
   **Tools -> Board -> esp32 -> ESP32 Dev Module**. **Tools -> Port ->** the new COM port.
6. Click **Upload** (the arrow). If it stalls at "Connecting...", hold the **BOOT** button until it
   starts writing.
7. **Tools -> Serial Monitor**, set **115200 baud**. Press the board's **EN/RST** button. You should see
   `{"t":"hello","role":"ground","fw":"1.0"}`.
8. Unplug the DevKit. Plug in the **ESP32-E**. Open `firmware\kezek_drone\kezek_drone.ino`, board
   **ESP32 Dev Module** (or "FireBeetle 2 ESP32-E" if that is your board), its port, **Upload**.
   If your board's LED is not on GPIO 2, change `LED_PIN` at the top of the sketch.
9. Test the pair: ESP32-E on the power bank, DevKit on USB with the Serial Monitor open. You should
   see lines like `{"t":"hb","id":2,"seq":41,"rssi":-38}` five times a second. Press BOOT: you see
   `{"t":"link","up":0}`.
10. **Close the Serial Monitor** (only one program can use the port).

## 4. Connect to the app

1. `streamlit run app/app.py`, open **Hardware link**.
2. Mode **ESP32 boards on USB** -> pick the port ("CP210x" or "CH340") -> **Connect**.
3. Live status: ground board online, drone board 2 alive, seconds since the last heartbeat.
4. **Mission control**: scenario **Drone 2 lost** -> **Run both** -> unplug the power bank.
   Or scenario **Ground link lost** -> **Run both** -> press **BOOT**.

No boards with you? Mode **Virtual boards** gives buttons that do the same thing.

## 5. Troubleshooting

| Problem | Fix |
|---|---|
| No COM port | Data cable, then driver (CP210x / CH340), then another USB socket |
| "Could not open COM3" | Close the Arduino Serial Monitor; Disconnect and Connect again |
| Ground board online, drone silent | Both sketches use channel 1; power-cycle both boards; keep them within a few metres |
| Upload stuck at "Connecting..." | Hold BOOT while it connects |
| Heartbeat flickers alive/lost | Raise `heartbeat_timeout_s` in `config.yaml` to 2.5 |
| Anything flaky on stage | Hardware Mode **Off**; the slider version of the demo works without boards |

## 6. Message protocol

One JSON object per line on USB serial (115200 baud). Over the air, the boards send an 8-byte packet
(`magic 'K'`, type, drone id, op, sequence number).

| Direction | Line | Meaning |
|---|---|---|
| ground -> app | `{"t":"hello","role":"ground","fw":"1.0"}` | Ground board started |
| ground -> app | `{"t":"hb","id":2,"seq":17,"rssi":-48}` | Heartbeat from drone board 2 (signal strength in dBm) |
| ground -> app | `{"t":"link","up":0}` | BOOT pressed: link cut (`1` = restored) |
| app -> ground -> drone | `{"t":"cmd","id":2,"op":"verify"}` / `"fly"` | LED on / off |
| app -> ground -> drone | `{"t":"cmd","id":2,"op":"proven"}` | Three blinks: a proof flight showed a fix worked (v3). Radio packet `op = 2` |

Re-flash both boards after pulling v3: the old firmware ignores `"proven"`, so nothing breaks, but
the board will not blink.

## 7. How a real Kezek drone would work (roadmap, not built)

### The drone's tech stack

| Part | Example | Job |
|---|---|---|
| Airframe | Quadcopter, about 450-650 mm | Carries everything |
| Flight controller | Pixhawk-class board running **ArduPilot** or **PX4** | Keeps it stable, flies GPS waypoints, handles failsafes (return-to-home on low battery or lost link) |
| GPS | GNSS module (RTK for cm accuracy is a roadmap item) | Position of every photo |
| Companion computer | Raspberry Pi 5 class | Runs **our planner** (`kezek/planners.py`) and the model on board; talks to the flight controller over **MAVLink** |
| Camera | RGB + near-infrared (multispectral camera, or a NoIR camera with a filter) | The photos the model scores; NIR gives NDVI |
| Mesh radio | ESP-NOW / Wi-Fi mesh / LoRa | Drone-to-drone CLAIM, VERIFIED and HEARTBEAT messages: what the ESP32s demonstrate |
| Telemetry radio | Long-range telemetry link to the ground | The "ground link" that can drop |
| Ground station | Operator laptop running this app | Mission start, live digital twin, farmer report |

Our own parts estimate: $610-880 per drone (team BOM, not quotes). Kezek pays for and owns the
drones and sells inspections per hectare, so a cooperative never buys one. Later, operators can buy
or lease Kezek drones with a software licence.

### How the app would talk to drones
1. **Survey:** a fast first flight photographs every plot (or satellite pre-screening later).
2. **Score:** the laptop scores all plots (milliseconds each) and sends the score map to every drone.
3. **Dispatch on board:** each companion computer runs `choose()`: the best open plot by
   score / (1 + distance), skipping plots others have claimed. It sends the waypoint to its flight
   controller over MAVLink and broadcasts a CLAIM on the mesh radio.
4. **Verify:** the drone descends, takes close-up photos, broadcasts VERIFIED.
5. **Heartbeats:** every drone broadcasts I'M ALIVE; silence for the timeout releases its claims.
6. **Ground link lost:** drones keep claiming among themselves (hybrid). The pilot can still abort
   on the remote control; failsafes on the flight controller stay in charge of safety.
7. **App:** a MAVLink adapter would implement the same `BaseLink` interface as `SerialLink` (poll
   events, send commands), feeding real positions into the digital twin and the farmer dashboard.

### Why this design
- **The brain is portable:** the same planner code runs in the simulator, on a laptop, or on a
  companion computer.
- **No single point of failure** for the work split: the ground station can drop out.
- **Safety stays with proven parts:** ArduPilot/PX4 failsafes and a licensed pilot, as the draft
  Kyrgyz rules require (registration, operator certificate, flight approval).
