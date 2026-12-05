"""Mission control: the live side-by-side demo (Plan v2, section 6; Fix and prove added in v3)."""
from __future__ import annotations

import time

import streamlit as st

from app import common as K
from kezek.scenarios import run_pair

SCENARIOS = {"Normal": "normal", "Ground link lost": "link_lost", "Drone 2 lost": "drone_lost",
             "Fix and prove (v3)": "proof"}
PANEL_TITLES = {
    "Row sweep": "Row-by-row sweep (how pilots fly today)",
    "Kezek": "Kezek: AI priority order",
    "Central-only": "Central-only: waits for ground orders",
    "Hybrid": "Kezek hybrid: drones coordinate themselves",
    "Check only": "Check only: drones find stress, nobody proves the fix",
    "Check, fix, prove": "Kezek v3: check, farmer treats, drones prove the fix",
}
LOG_LINES = 14    # the proof scenario writes hundreds of events; show the newest
NEVER = 10 ** 9   # event tick for "waiting for the hardware event"
PANEL_PX = 470


def render():
    K.style()
    cfg = K.get_cfg()
    seed = st.session_state.get("seed", K.DEMO_SEED)
    field = K.get_field(seed)
    link = K.get_link()

    K.header("Mission control", "Same three drones, same field. Who finds the problems first?", field=True)

    c1, c2, c3, c4 = st.columns([2.2, 1.6, 1.2, 1.3])
    with c1:
        scen_label = st.selectbox("Scenario", list(SCENARIOS), key="m_scen",
                                  help="Normal: sweep vs Kezek. Ground link lost: what happens when the "
                                       "ground station's radio drops. Drone 2 lost: a drone goes silent. "
                                       "Fix and prove: after a farmer treats a found plot, a drone flies "
                                       "it again to prove the fix worked.")
        scenario = SCENARIOS[scen_label]
        hw_event = link is not None and scenario in ("drone_lost", "link_lost")
        loss_share = None
        if scenario == "drone_lost" and not hw_event:
            loss_share = st.slider("Drone 2 goes silent at (% of a full sweep)", 5, 90,
                                   int(cfg["event_at_share"] * 100), step=5)
        if hw_event:
            st.caption("Hardware is on: "
                       + ("unplug the drone board to lose Drone 2." if scenario == "drone_lost"
                          else "press BOOT on the ground board to cut the link."))
    with c2:
        show_heatmap = st.toggle("Show AI priority layer", value=True,
                                 help="Tints every plot by the model's score: darker = check first.")
        pause_at_25 = st.toggle(f"Pause at {cfg['d_cutoff']:.0%} of a full sweep", value=True)
    with c3:
        speed = st.slider("Animation delay (s)", 0.0, 0.20, 0.05, step=0.01)
    with c4:
        run_btn = st.button("Run both", type="primary", width="stretch")
        cont_btn = st.button("Continue", width="stretch")
    run_btn = run_btn or st.session_state.pop("kz_autoplay", False)   # "See it in action" on Overview

    key = (seed, scenario, loss_share, link.name if link else None)
    state = st.session_state.get("run")
    if state is None or state["key"] != key or run_btn:
        tick = None
        if hw_event:
            tick = NEVER
        elif loss_share is not None:
            tick = max(1, round(loss_share / 100 * K.get_t_sweep(seed)))
        state = {"key": key, "pair": run_pair(field, scenario, cfg, tick=tick), "t": 0, "hw_tick": None,
                 "proven_sent": 0}
        st.session_state["run"] = state

    ts = state["pair"]["t_sweep"]
    t_pause = int(cfg["d_cutoff"] * ts)   # same tick E1 counts at (floor)

    items = [(K.C["stress"], "Stressed plot found"), (K.C["healthy"], "Checked, healthy"),
             (K.C["drone"], "Drone (line = where it is heading)"), (K.C["lost"], "Drone stopped or lost")]
    if scenario == "proof":
        items[0] = (K.C["stress"], "Stressed plot found, farmer alerted")
        items += [(K.C["likely"], "Treated, waiting for its proof flight"),
                  (K.C["healthy"], "Green disc with a tick: fix proven"),
                  (K.C["alert"], "Red disc: still stressed, sent to a sprayer")]
    K.legend(items)

    left_col, right_col = st.columns(2, gap="large")
    with left_col:
        left_metric, left_slot = st.empty(), st.empty()
    with right_col:
        right_metric, right_slot = st.empty(), st.empty()
    banner_slot, info_slot, log_slot = st.empty(), st.empty(), st.empty()

    def t_last():
        p = state["pair"]
        return max(p["left"]["result"].t_end, p["right"]["result"].t_end)

    def render_frame(t):
        pair = state["pair"]
        pct = 100 * t / ts
        for side, metric, slot in (("left", left_metric, left_slot), ("right", right_metric, right_slot)):
            res = pair[side]["result"]
            title = PANEL_TITLES.get(pair[side]["title"], pair[side]["title"])
            value = f"{res.found_at(t)} / {res.total_stressed} stressed plots found"
            if scenario == "proof":
                value += f" · {res.proven_at(t)} fixes proven"
            metric.metric(f"{title} · mission {pct:.0f}%", value)
            slot.image(K.draw_frame(seed, show_heatmap, field, res, t), width=PANEL_PX)
        right = pair["right"]["result"]
        if not right.link_up[min(t, right.t_end)]:
            banner_slot.markdown("<div class='kz-banner'>Ground link lost. Central-only drones finish their "
                                 "current plot and wait. Hybrid drones keep sharing claims with each other.</div>",
                                 unsafe_allow_html=True)
        else:
            banner_slot.empty()
        events = sorted({(e["tick"], f"{pair[s]['title']}: {e['text']}")
                         for s in ("left", "right") for e in pair[s]["result"].events_until(t)
                         if e["kind"] != "stalled"})
        older = max(0, len(events) - LOG_LINES)
        lines = [f"- `{100 * tk / ts:3.0f}%` {txt}" for tk, txt in events[older:]]
        if older:
            lines.insert(0, f"- ... {older} earlier events")
        log_slot.markdown("**Event log**\n\n" + "\n".join(lines) if events else "")
        if link is not None:   # drone board LED on while simulated Drone 2 verifies a plot
            hid = int(K.hw_cfg().get("hardware_drone_id", 2))
            pos = {d: p for d, p, _ in right.trace[min(t, right.t_end)]}
            tgt = right.targets[min(t, right.t_end)].get(hid)
            link.set_led(hid, tgt is not None and pos.get(hid) == tgt)
            # v3: blink the drone board once for each fix simulated Drone 2 proved since the last frame
            proven = [e for e in right.events_until(t) if e["kind"] == "fix_proven" and e["drone"] == hid]
            if len(proven) > state.get("proven_sent", 0):
                link.signal_proven(hid)
                state["proven_sent"] = len(proven)

    def check_hardware(t):
        """Apply a real hardware event at the current frame. Earlier frames stay identical,
        because the simulator is deterministic."""
        if not hw_event or state["hw_tick"] is not None:
            return
        hid = int(K.hw_cfg().get("hardware_drone_id", 2))
        link.poll()
        snap = link.snapshot()
        board = snap["drones"].get(hid)
        # Condition, not edge: a board already unplugged (or a link already cut) when Run is
        # pressed counts from the first frame.
        hit = (scenario == "drone_lost" and board is not None and not board["alive"]) or \
              (scenario == "link_lost" and not snap["link_up"])
        if hit:
            state["hw_tick"] = max(1, t)
            state["pair"] = run_pair(field, scenario, cfg, tick=state["hw_tick"], drone_id=hid)

    def animate(start, stop_at_pause):
        t = start
        step = max(1, t_last() // 120)
        while True:
            stop = t_pause if stop_at_pause else t_last()
            check_hardware(t)
            render_frame(t)
            if t >= stop:
                break
            if speed:
                time.sleep(speed)
            t = min(t + step, stop)
        state["t"] = t

    if run_btn:
        animate(0, pause_at_25)
    elif cont_btn:
        animate(state["t"], False)
    else:
        render_frame(state["t"])

    if scenario == "proof" and state["t"] >= t_last() and state["t"] > 0:
        rt = state["pair"]["right"]["result"]
        sm = rt.proof_summary(ts)
        share = sm["median_share_to_prove"]
        info_slot.success(
            f"Kezek v3 proved {sm['proven']} of {sm['flagged']} fixes"
            + (f"; median time from alert to proof: {share:.0%} of a full sweep" if share is not None else "")
            + f". {sm['escalated']} plots stayed stressed after {cfg['max_fix_rounds']} treatments and went to a "
            "sprayer. The left panel finds the same plots but can never show a buyer that a fix worked.")
    elif pause_at_25 and state["t"] == t_pause and t_pause > 0:
        pair = state["pair"]
        lf, rt = pair["left"]["result"], pair["right"]["result"]
        info_slot.info(f"Paused at {cfg['d_cutoff']:.0%} of a full sweep: "
                       f"{pair['left']['title']} found {lf.found_at(t_pause)}/{lf.total_stressed}, "
                       f"{pair['right']['title']} found {rt.found_at(t_pause)}/{rt.total_stressed}. "
                       "Press Continue.")

    with st.expander("How to read this screen, and what the simulation does not model"):
        st.markdown(f"""
- **Mission %** is time measured as a share of one full row-by-row sweep of this field
  ({ts} simulator ticks). We do not show minutes, because we did not model real speeds or batteries.
- Each tick a drone moves one plot or works on verifying one; verifying takes
  {cfg['verify_ticks']} ticks. A drone that is silent for {cfg['heartbeat_timeout']} ticks is
  declared lost (its heartbeat timed out).
- **Kezek** sends each drone to the open plot with the best *AI score ÷ (1 + distance)*.
  Drones claim a plot before flying there, so two drones never check the same plot.
- **Fix and prove (v3):** when a drone confirms a stressed plot, the farmer is alerted and treats it
  {cfg['fix_delay_ticks']} ticks later. {cfg['proof_wait_ticks']} ticks after treatment the plot is due
  for a second flight, and a drone re-checks it. In real life these waits are days (about a week for
  plants to respond); the simulation compresses them. Whether a treatment works is a deterministic
  stand-in ({cfg['fix_success_share']:.0%} of treatments work, an assumption), not real data.
- **Not modelled:** flight physics, wind, batteries, radio range or lost messages between drones
  (drones hear each other perfectly), take-off and landing. A licensed pilot authorises and can
  abort every real flight.
- The photos are real held-out aerial images (Agriculture-Vision, US farms) that the model never
  saw during training.
""")
