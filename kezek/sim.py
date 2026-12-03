"""Mission simulator: a grid of cells, simulated drones, one mission loop.

What the sim is
  * An n x n grid (default 12 x 12). Each cell is one held-out aerial image with a true
    label (stressed or not) and a score (NDVI or model). The sim never reads images.
  * Drones start at (0, 0). Each tick a drone moves one cell (up/down/left/right) or
    spends one tick verifying. Verifying a cell takes exactly cfg['verify_ticks'] ticks.
  * Time is reported as a share of a full row sweep (T_sweep), never in minutes.

What the sim is NOT (say this when asked)
  * No flight physics, wind, batteries, radio range or packet loss between drones.
    Drones hear each other perfectly. A pilot authorizes every real flight.

Contract with T3 (see T1_PLAYBOOK.md):
  run_mission(...) -> (curve, trace, verified)
    curve    : list of (tick, stressed_found), tick 0..t_end, so curve[t] == (t, found)
    trace    : list per tick (0..t_end) of [(drone_id, (row, col), alive), ...]
    verified : set of (row, col)
  run_mission_full(...) -> MissionResult with the same three plus event log, verify log,
  link status and targets per tick.

Drone ids are 1-based (Drone 1, 2, 3) so "Kill drone 2" in the app means id 2.
"""
from __future__ import annotations

from dataclasses import dataclass, field

from .planners import Cell, choose, sweep_queues


@dataclass
class Drone:
    id: int
    pos: Cell
    target: Cell | None = None
    progress: int = 0                 # ticks spent verifying the current target
    alive: bool = True
    queue: list = field(default_factory=list)   # sweep order only
    lost_tick: int | None = None
    released: bool = False


def step_towards(pos: Cell, goal: Cell) -> Cell:
    """One cell towards goal: rows first, then columns."""
    r, c = pos
    if r != goal[0]:
        r += 1 if goal[0] > r else -1
    elif c != goal[1]:
        c += 1 if goal[1] > c else -1
    return (r, c)


@dataclass
class MissionResult:
    curve: list            # [(tick, stressed_found)], tick 0..t_end
    trace: list            # per tick: [(drone_id, (r, c), alive)]
    verified: set
    verify_log: list       # [(tick, cell, drone_id, is_stressed)]
    event_log: list        # [{'tick', 'kind', 'drone', 'cells', 'text'}]
    link_up: list          # per tick: bool
    targets: list          # per tick: {drone_id: target cell or None}
    t_end: int             # last simulated tick
    complete: bool         # every cell verified?
    total_stressed: int
    n: int
    order: str
    mode: str
    events: dict

    def verified_until(self, t: int) -> set:
        """Cells verified at or before tick t (for drawing frame t)."""
        return {cell for tick, cell, _, _ in self.verify_log if tick <= t}

    def found_at(self, t: float) -> int:
        """Stressed cells verified at or before tick t (t may be fractional)."""
        if t < 0:
            return 0
        i = min(int(t), len(self.curve) - 1)
        return self.curve[i][1]

    def events_until(self, t: int) -> list:
        return [e for e in self.event_log if e["tick"] <= t]

    def as_tuple(self):
        return self.curve, self.trace, self.verified


def _check_inputs(scores: dict, stressed: dict) -> int:
    if set(scores) != set(stressed):
        raise ValueError("scores and stressed must cover the same cells")
    n = 1 + max(r for r, _ in scores)
    if len(scores) != n * n:
        raise ValueError(f"expected a full {n}x{n} grid, got {len(scores)} cells")
    return n


def _drone_losses(events: dict) -> dict:
    """{tick: [drone ids]} from events. Accepts the single-loss keys or a list."""
    out: dict = {}
    if "drone_loss_tick" in events:
        out.setdefault(int(events["drone_loss_tick"]), []).append(int(events.get("drone_loss_id", 2)))
    for tick, did in events.get("drone_losses", []):
        out.setdefault(int(tick), []).append(int(did))
    return out


def run_mission_full(scores: dict, stressed: dict, cfg: dict, order: str = "priority",
                     mode: str = "hybrid", events: dict | None = None) -> MissionResult:
    """Simulate one mission.

    scores   : {(r, c): float}, higher = check first (ignored by order='sweep')
    stressed : {(r, c): bool}
    order    : 'sweep' or 'priority'
    mode     : 'hybrid' (drones keep sharing claims when the link drops) or 'central'
               (drones finish their current cell, then hold, when the link drops)
    events   : {'link_loss_tick': int, 'drone_loss_tick': int, 'drone_loss_id': int}
               or {'drone_losses': [(tick, id), ...]}
    """
    events = dict(events or {})
    n = _check_inputs(scores, stressed)
    n_drones = int(cfg["n_drones"])
    verify_ticks = int(cfg["verify_ticks"])
    heartbeat = int(cfg["heartbeat_timeout"])
    max_ticks = int(cfg.get("max_ticks") or
                    cfg.get("max_ticks_factor", 6) * (n * n * (verify_ticks + 1) // n_drones + 2 * n))
    link_loss_tick = events.get("link_loss_tick")
    losses = _drone_losses(events)

    drones = [Drone(i + 1, (0, 0)) for i in range(n_drones)]
    by_id = {d.id: d for d in drones}
    if order == "sweep":
        for d, q in zip(drones, sweep_queues(n, n_drones)):
            d.queue = list(q)

    total = len(scores)
    total_stressed = int(sum(bool(v) for v in stressed.values()))
    verified: set = set()
    claimed: set = set()
    orphans: list = []
    found = 0
    tick = 0
    curve = [(0, 0)]
    trace = [[(d.id, d.pos, d.alive) for d in drones]]
    link_log = [True]
    target_log = [{d.id: None for d in drones}]
    verify_log: list = []
    event_log: list = []

    def log(kind, text, drone=None, cells=0):
        event_log.append({"tick": tick, "kind": kind, "drone": drone, "cells": cells, "text": text})

    while len(verified) < total and tick < max_ticks:
        tick += 1
        link_up = link_loss_tick is None or tick < link_loss_tick
        if link_loss_tick is not None and tick == link_loss_tick:
            log("link_loss", "Ground link lost" + (": central-only drones hold after their current cell"
                                                  if mode == "central" else ": drones keep sharing claims"))

        # Drone loss: the drone stops at once; nobody knows until the heartbeat times out.
        for did in losses.get(tick, []):
            d = by_id.get(did)
            if d is not None and d.alive:
                d.alive = False
                d.lost_tick = tick
                log("drone_silent", f"Drone {did} stopped responding", drone=did)

        # Heartbeat timeout: release the lost drone's claimed cell and remaining queue.
        for d in drones:
            if not d.alive and not d.released and d.lost_tick is not None \
                    and tick >= d.lost_tick + heartbeat:
                d.released = True
                freed = []
                if d.target is not None and d.target not in verified:
                    claimed.discard(d.target)
                    freed.append(d.target)
                freed += [c for c in d.queue if c not in verified and c not in claimed]
                d.queue = []
                d.target = None
                if order == "sweep":
                    orphans.extend(freed)
                word = "cell" if len(freed) == 1 else "cells"
                if order == "sweep":
                    text = f"Drone {d.id} lost, {len(freed)} {word} of its route re-assigned"
                else:  # priority: no fixed route; every open cell is already shared work
                    text = (f"Drone {d.id} lost; the other drones share all remaining cells"
                            + (f" (its claimed cell released)" if freed else ""))
                log("drone_lost", text, drone=d.id, cells=len(freed))

        # Move or verify, in drone-id order (lower id wins ties for the same cell).
        n_holding = 0
        for d in drones:
            if not d.alive:
                continue
            if d.target is None:
                d.target = choose(d, order, mode, link_up, scores, verified, claimed, orphans)
                d.progress = 0
                if d.target is None:
                    n_holding += 1
                    continue  # holding: asked for work, got none
                claimed.add(d.target)
            if d.pos != d.target:
                d.pos = step_towards(d.pos, d.target)
            else:
                d.progress += 1
                if d.progress >= verify_ticks:
                    cell = d.target
                    verified.add(cell)
                    claimed.discard(cell)
                    is_stressed = bool(stressed[cell])
                    found += is_stressed
                    verify_log.append((tick, cell, d.id, is_stressed))
                    d.target = None
                    d.progress = 0

        curve.append((tick, found))
        trace.append([(d.id, d.pos, d.alive) for d in drones])
        link_log.append(link_up)
        target_log.append({d.id: d.target for d in drones})

        # Stop early when nothing can change any more: every live drone asked for work
        # and got none, and no lost drone is still waiting for its heartbeat timeout.
        all_holding = n_holding == sum(d.alive for d in drones)
        pending_release = any(not d.alive and not d.released for d in drones)
        future_loss = any(t > tick for t in losses)
        if all_holding and not pending_release and not future_loss and len(verified) < total:
            log("stalled", f"Mission stopped: {total - len(verified)} cells left unverified")
            break

    complete = len(verified) == total
    if not complete and (not event_log or event_log[-1]["kind"] != "stalled"):
        log("stalled", f"Mission hit the tick cap: {total - len(verified)} cells left unverified")

    return MissionResult(curve=curve, trace=trace, verified=verified, verify_log=verify_log,
                         event_log=event_log, link_up=link_log, targets=target_log, t_end=tick,
                         complete=complete, total_stressed=total_stressed, n=n, order=order,
                         mode=mode, events=events)


def run_mission(scores: dict, stressed: dict, cfg: dict, order: str = "priority",
                mode: str = "hybrid", events: dict | None = None):
    """Data-contract version: returns (curve, trace, verified)."""
    return run_mission_full(scores, stressed, cfg, order, mode, events).as_tuple()


def sweep_time(stressed: dict, cfg: dict) -> int:
    """T_sweep: ticks for a no-event row sweep to verify every cell of this grid.

    It does not depend on scores, only on grid size, drones and verify_ticks.
    """
    zeros = {c: 0.0 for c in stressed}
    res = run_mission_full(zeros, stressed, cfg, order="sweep", mode="hybrid", events=None)
    if not res.complete:
        raise RuntimeError("row sweep did not finish: raise max_ticks_factor")
    return res.t_end
