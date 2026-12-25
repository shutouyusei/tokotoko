"""Thins a fine grid of points: only the rows and columns that the shape, the paint and the shadows need are kept."""

from dataclasses import dataclass
from typing import List, Optional, Sequence, Set, Tuple

import numpy as np

# How far the light mesh may leave the fine surface, in model units: 0.4 pixels when she is 1,500 pixels tall. Rows and columns
# are thinned one after the other and each may use all of it; care below 1 allows more.
TOLERANCE = 0.0008
RELATIVE, SMALLEST = 0.012, 0.0004  # the same for small parts, as a share of their size, and its lower limit
SHADOW = 0.04  # an error of 1 in the shadow value moves the edge of the shadow by about this much
BEND = 0.01  # an error of 1 in a normal counts like this distance
SWAY = 0.06  # the same for the weight of a bone, so that enough lines are left where she bends
GAP, HIDDEN = -1, -2  # cells without a face: nothing is there, or nobody can see it
Face = Tuple[int, ...]


@dataclass(frozen=True)
class Plan:
    """What stays of a grid."""

    rows: List[List[int]]  # for each tooth
    cols: List[int]
    crown: int = 0  # above this row the few columns are enough
    few: Sequence[int] = ()


@dataclass(frozen=True)
class Grid:
    """Rows of points that follow each other in the vertex list of a part."""

    rows: int
    cols: int
    around: bool = False  # the last column meets the first
    along: bool = False  # the last row meets the first
    caps: bool = False  # a polygon closes the first and the last row
    strip: int = (
        0  # columns of one tooth, when the grid splits into teeth; its two sides are strip * teeth columns apart
    )
    teeth: int = 1
    shared: int = 0  # up to this row all teeth hang together

    def tooth(self, col: int) -> int:
        """Number of the tooth that a column belongs to, on either side of the sheet."""
        return col // self.strip % self.teeth if self.strip else 0

    def cells(self) -> np.ndarray:
        """Material of every cell, all 0."""
        return np.zeros((self.rows - 1 + self.along, self.cols - 1 + self.around), dtype=int)

    def faces(
        self, cells: np.ndarray, plan: Optional[Plan] = None, ends: Tuple[int, int] = (0, 0)
    ) -> Tuple[List[Face], List[int]]:
        """Faces of the whole grid or of what stays of it, and the material of each; ends are the materials of the caps."""
        plan = plan or Plan([list(range(self.rows))] * self.teeth, list(range(self.cols)))
        faces, mats = [], []
        for ring, first, last in ((plan.cols, plan.crown, self.rows), (plan.few, 0, plan.crown)):
            K = [*ring] + [self.cols] * self.around
            for c, d in zip(K, K[1:]):
                R = [r for r in plan.rows[self.tooth(c)] if first <= r <= last] + [self.rows] * (
                    self.along and last == self.rows
                )
                for a, b in zip(R, R[1:]):
                    if cells[a, c] >= 0:
                        # on the crown row both sides get all points, so that no gap opens between them
                        top = [(a, k) for k in plan.few if c < k < d] if a == plan.crown else []
                        seam = [(b, k) for k in reversed(plan.cols) if c < k < d] if b == plan.crown else []
                        faces.append(
                            tuple(
                                r % self.rows * self.cols + k % self.cols
                                for r, k in ((a, c), *top, (a, d), (b, d), *seam, (b, c))
                            )
                        )
                        mats.append(int(cells[a, c]))
        if self.caps:
            faces += [tuple(r * self.cols + k for k in plan.cols) for r in (0, self.rows - 1)]
            mats += list(ends)
        return faces, mats


def thin(
    grid: Grid, points: np.ndarray, shadow: np.ndarray, values: np.ndarray, cells: np.ndarray, care: np.ndarray
) -> Plan:
    """Rows and columns to keep.

    values are further columns of data, scaled so that an error counts like a distance; care weighs the errors at every point.
    """
    lines = np.concatenate([points, shadow[:, None], values], axis=1).reshape(grid.rows, grid.cols, -1)
    weight = np.zeros((grid.rows, grid.cols))
    for a, c in np.argwhere(cells >= 0):
        for r, k in ((a, c), (a, c + 1), (a + 1, c), (a + 1, c + 1)):
            weight[r % grid.rows, k % grid.cols] = 1
    weight *= care.reshape(weight.shape)
    size = np.linalg.norm(np.ptp(points, axis=0))
    ring = np.linalg.norm(np.ptp(lines[..., :3], axis=1), axis=-1).max()
    fit = lambda extent: max(SMALLEST, min(TOLERANCE, RELATIVE * extent))
    cols = _keep(lines.swapaxes(0, 1), weight.T, grid.around, cells.T, fit(ring))
    if not grid.strip:
        return Plan([_keep(lines, weight, grid.along, cells, fit(size))], cols)
    top, owner = grid.shared + 1, np.array([grid.tooth(c) for c in range(grid.cols)])
    common = _keep(lines[:top], weight[:top], False, cells[: grid.shared], fit(size))
    free = [
        _keep(
            lines[grid.shared :, owner == t], weight[grid.shared :, owner == t], False, cells[grid.shared :], fit(size)
        )
        for t in range(grid.teeth)
    ]
    fewer = {
        r: _keep(lines[: r + 1].swapaxes(0, 1), weight[: r + 1].T, False, cells[:r].T, fit(ring)) for r in common[2::3]
    }
    crown = min(fewer, key=lambda r: common.index(r) * (len(fewer[r]) - len(cols)))
    return Plan([common + [r + grid.shared for r in rows[1:]] for rows in free], cols, crown, fewer[crown])


def _keep(lines: np.ndarray, weight: np.ndarray, closed: bool, cells: np.ndarray, tolerance: float) -> List[int]:
    """Walks from each line that must stay to the farthest one that still describes everything between."""
    n = len(lines)
    if closed:
        lines, weight = np.concatenate([lines, lines[:1]]), np.concatenate([weight, weight[:1]])
    last = len(lines) - 1
    keep: Set[int] = {0, last // 2, last} | {r for r in range(1, len(cells)) if (cells[r - 1] != cells[r]).any()}
    stops = sorted(keep)
    for lo, hi in zip(stops, stops[1:]):
        back = lo + hi > last  # the second half is walked from its end, so both sides of her get the same lines
        here, end, step = (hi, lo, -1) if back else (lo, hi, 1)
        while here != end:
            there = here + step
            while there != end and _error(lines, weight, *sorted((here, there + step))) <= tolerance:
                there += step
            keep.add(there)
            here = there
    return sorted(k for k in keep if k < n)


def _error(lines: np.ndarray, weight: np.ndarray, i: int, j: int) -> float:
    """Largest error of the lines between i and j when only these two are left."""
    a, b, p = lines[i], lines[j], lines[i + 1 : j]
    d = b[:, :3] - a[:, :3]
    t = np.clip(((p[..., :3] - a[:, :3]) * d).sum(-1) / np.maximum((d * d).sum(-1), 1e-12), 0, 1)
    q = a + (b - a) * t[..., None]
    miss = p - q
    edge = (np.abs(p[..., 3] - 0.5) < 0.3) | (
        (p[..., 3] > 0.5) != (q[..., 3] > 0.5)
    )  # only the edge of a shadow is seen
    e = np.maximum(np.linalg.norm(miss[..., :3], axis=-1), np.abs(miss[..., 3]) * SHADOW * edge)
    e = np.maximum(e, np.abs(miss[..., 4:]).max(axis=-1, initial=0))
    return float((e * weight[i + 1 : j]).max())
