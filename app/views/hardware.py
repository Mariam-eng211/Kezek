"""Hardware: connect the two ESP32 boards (or a virtual pair for testing)."""
from __future__ import annotations

import pandas as pd
import streamlit as st

from app import common as K
from kezek.hardware import SerialLink, VirtualLink, likely_esp32, list_ports

MODES = ["Off", "Virtual boards (no hardware)", "ESP32 boards on USB"]


@st.fragment(run_every=1.0)
def live_status():
    link = K.get_link()
    if link is None:
        st.caption("Hardware is off. The simulation runs on its own.")
        return
    link.poll()
    snap = link.snapshot()
    a, b, c = st.columns(3)
    a.metric("Ground board", "online" if snap["ground_seen"] else "waiting...")
    b.metric("Ground link", "up" if snap["link_up"] else "CUT")
    hid = int(K.hw_cfg().get("hardware_drone_id", 2))
    d = snap["drones"].get(hid)
    c.metric(f"Drone board {hid}", "alive" if d and d["alive"] else "silent",
             f"last heartbeat {d['age_s']:.1f} s ago" if d else None, delta_color="off", **K.NOARROW)
    if snap["drones"]:
        st.dataframe(pd.DataFrame([{"Board": f"Drone {k}", "Alive": v["alive"], "Seconds since heartbeat":
                                    round(v["age_s"], 1), "Heartbeat #": v["seq"], "Signal (dBm)": v["rssi"]}
                                   for k, v in snap["drones"].items()]), hide_index=True, width="stretch")
    if snap["log"]:
        st.markdown("**Event log**")
        st.code("\n".join(f"{t}  {msg}" for t, msg in snap["log"][:12]), language=None)


def render():
    K.style()
    hw = K.hw_cfg()
    K.header("Hardware link", "Two ESP32 boards: a real radio heartbeat inside the simulation.",
             "The drone board stands in for Drone 2's radio and sends a heartbeat five times a second over "
             "ESP-NOW. Unplug it and the app declares Drone 2 lost, exactly as the simulator would. "
             "Press BOOT on the ground board and the ground link is cut. These boards are a stand-in for "
             "the radio only; real drones need flight hardware (see below).")

    mode = st.radio("Mode", MODES, horizontal=True, key="hw_mode")
    link = K.get_link()
    if mode == "Off":
        if link is not None:
            K.set_link(None)
            st.session_state["hw_mode_applied"] = "Off"
            st.rerun()
    elif mode == MODES[1]:
        if not isinstance(link, VirtualLink):
            K.set_link(VirtualLink(timeout_s=float(hw["heartbeat_timeout_s"]),
                                   drone_ids=(int(hw["hardware_drone_id"]),)))
            st.session_state["hw_mode_applied"] = mode
        v = K.get_link()
        hid = int(hw["hardware_drone_id"])
        st.caption("Test the whole path without boards. These buttons do what the real boards do.")
        b1, b2, b3, b4 = st.columns(4)
        if b1.button(f"Unplug drone board {hid}", width="stretch"):
            v.unplug(hid)
        if b2.button(f"Plug drone board {hid} back in", width="stretch"):
            v.plug(hid)
        if b3.button("Press BOOT (cut / restore link)", width="stretch"):
            v.press_boot()
        if b4.button("Send 'fix proven' blink", width="stretch"):
            v.signal_proven(hid)
            st.caption(f"Sent: {v.sent[-1]}")
    else:
        ports = list_ports()
        if not ports:
            st.warning("No serial ports found. Plug the ground ESP32 into USB. If it still does not appear, "
                       "install the CP210x or CH340 USB driver (see docs/HARDWARE.md). "
                       "`pip install pyserial` is also needed.")
        else:
            ports.sort(key=lambda p: not likely_esp32(p[1]))
            pick = st.selectbox("Port of the ground board", ports, format_func=lambda p: f"{p[0]} - {p[1]}")
            c1, c2 = st.columns(2)
            if c1.button("Connect", type="primary", width="stretch"):
                try:
                    K.set_link(SerialLink(pick[0], int(hw["baud"]), float(hw["heartbeat_timeout_s"])))
                    st.session_state["hw_mode_applied"] = mode
                    st.success(f"Connected to {pick[0]}.")
                except Exception as e:
                    st.error(f"Could not open {pick[0]}: {e}. Close the Arduino Serial Monitor and try again.")
            if c2.button("Disconnect", width="stretch"):
                K.set_link(None)
            if link is not None and st.button("Test: blink 'fix proven' on the drone board"):
                link.signal_proven(int(hw["hardware_drone_id"]))

    st.markdown("### Live status")
    live_status()

    st.markdown("### How to use it in the demo")
    st.markdown(f"""
1. Connect here (or pick *Virtual boards* to rehearse), then open **Mission control**.
2. Choose **Drone 2 lost**, press **Run both**, and unplug the drone board's power bank at any moment.
   About {hw['heartbeat_timeout_s']} s later the app marks Drone 2 lost *at that frame* and the other drones take over.
3. Choose **Ground link lost**, press **Run both**, and press **BOOT** on the ground board.
4. While simulated Drone 2 is verifying a plot, the drone board's LED lights up.
5. Choose **Fix and prove (v3)**: each time simulated Drone 2's proof flight shows a fix worked,
   the drone board blinks three times.
""")
    c1, c2 = st.columns(2, gap="large")
    with c1:
        st.markdown("**Wiring (no soldering)**")
        st.markdown("""
| Board | Connect to | Role |
|---|---|---|
| ESP32 DevKit ("ground") | Laptop, USB data cable | Ground station radio |
| ESP32-E ("drone 2") | USB power bank | Drone 2's radio, LED |

Flash `firmware/kezek_ground` to the DevKit and `firmware/kezek_drone` to the ESP32-E with the
Arduino IDE ("ESP32 Dev Module", 115200 baud). Full steps: `docs/HARDWARE.md`.
""")
    with c2:
        st.markdown("**Messages (one JSON line each)**")
        st.code('{"t":"hello","role":"ground","fw":"1.0"}   ground board started\n'
                '{"t":"hb","id":2,"seq":17,"rssi":-48}       heartbeat from drone 2\n'
                '{"t":"link","up":0}                         BOOT pressed: link cut\n'
                '{"t":"cmd","id":2,"op":"verify"}            app -> drone 2: LED on\n'
                '{"t":"cmd","id":2,"op":"proven"}            app -> drone 2: fix proven, 3 blinks', language=None)

    with st.expander("How a real Kezek drone would connect (roadmap, not built)"):
        st.markdown("""
| Layer | Hackathon stand-in | Real drone |
|---|---|---|
| Flight | none (simulated) | Flight controller (e.g. Pixhawk running ArduPilot or PX4) flies GPS waypoints |
| On-board brain | laptop runs the planner | Companion computer (e.g. Raspberry Pi 5) runs the same `kezek/planners.py` rule |
| Camera | dataset photos | RGB + near-infrared camera; photo per plot |
| Drone-to-drone | perfect in the simulator | Mesh radio (ESP-NOW / Wi-Fi mesh / LoRa) carrying CLAIM, VERIFIED and HEARTBEAT messages |
| Ground link | ESP32 DevKit + BOOT button | Telemetry radio + operator laptop running this app |
| App <-> drone | `kezek/hardware.py` (serial JSON) | A MAVLink adapter implementing the same `BaseLink` interface |
""")
