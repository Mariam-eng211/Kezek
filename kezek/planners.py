"""Planners: which cell a drone takes next.

Three rules, all deterministic (ties broken by lower row, then lower column):
  sweep    : one snake path cut into n_drones consecutive pieces, one queue per drone.
  priority : among free cells, the highest score / (1 + distance). Used for NDVI and model scores.
  link loss: 'central' drones hold once the ground link is down; 'hybrid' drones keep
             choosing by priority and share claims among themselves.
"""
from __future__ import annotations

Cell = tuple[int, int]


def dist(a: Cell, b: Cell) -> int:
    """Manhattan distance: drones move up, down, left or right, one cell per tick."""
    return abs(a[0] - b[0]) + abs(a[1] - b[1])


def snake_path(n: int) -> list[Cell]:
    """Left to right on even rows, right to left on odd rows."""
    path = []
    for r in range(n):
        cols = range(n) if r % 2 == 0 else range(n - 1, -1, -1)
        path.extend((r, c) for c in cols)
    return path


def sweep_queues(n: int, n_drones: int) -> list[list[Cell]]:
    """Cut the snake path into n_drones consecutive pieces of (almost) equal length."""
    path = snake_path(n)
    base, extra = divmod(len(path), n_drones)
    queues, start = [], 0
    for i in range(n_drones):
        size = base + (1 if i < extra else 0)
        queues.append(path[start:start + size])
        start += size
    return queues


def _free(cell: Cell, verified: set, claimed: set) -> bool:
    return cell not in verified and cell not in claimed


def choose_priority(pos: Cell, scores: dict, verified: set, claimed: set) -> Cell | None:
    """Highest score / (1 + distance) among cells not verified and not claimed."""
    best, best_key = None, None
    for cell, s in scores.items():
        if not _free(cell, verified, claimed):
            continue
        # Sort key: higher value first, then lower row, then lower column.
        key = (-(s / (1 + dist(pos, cell))), cell[0], cell[1])
        if best_key is None or key < best_key:
            best, best_key = cell, key
    return best


def choose_sweep(queue: list[Cell], orphans: list[Cell], pos: Cell,
                 verified: set, claimed: set) -> Cell | None:
    """Next cell from the drone's own queue; once empty, the nearest orphaned cell.

    Orphans are cells released by a lost drone, so a lost drone's row is never skipped.
    """
    while queue:
        cell = queue.pop(0)
        if _free(cell, verified, claimed):
            return cell
    free = [c for c in orphans if _free(c, verified, claimed)]
    if not free:
        return None
    cell = min(free, key=lambda c: (dist(pos, c), c[0], c[1]))
    orphans.remove(cell)
    return cell


def choose(drone, order: str, mode: str, link_up: bool, scores: dict,
           verified: set, claimed: set, orphans: list[Cell]) -> Cell | None:
    """The one entry point sim.py calls. Returns None when the drone should hold."""
    if not link_up and mode == "central":
        return None  # central-only: no new orders without the ground link
    if order == "sweep":
        return choose_sweep(drone.queue, orphans, drone.pos, verified, claimed)
    if order == "priority":
        return choose_priority(drone.pos, scores, verified, claimed)
    raise ValueError(f"unknown order {order!r}: use 'sweep' or 'priority'")
