# SPDX-License-Identifier: GPL-3.0-or-later
"""Deterministic local planning in integer minutes. No QGIS dependency."""

from dataclasses import dataclass
from math import cos, isfinite, radians
from typing import Tuple


MAX_ROWS = 10000
MAX_TEAMS = 12


class PlanError(ValueError):
    """A message key and, where useful, a source feature ID."""

    def __init__(self, key, fid=None):
        super().__init__(key, fid)
        self.key = key
        self.fid = fid


@dataclass(frozen=True)
class Job:
    fid: int
    x: float
    y: float
    visits: int
    minutes: int

    @property
    def workload(self):
        return int(self.visits) * int(self.minutes)


@dataclass(frozen=True)
class Territory:
    number: int
    jobs: Tuple[Job, ...]
    workload: int
    capacity: int

    @property
    def spare(self):
        return self.capacity - self.workload


def _whole(value, maximum):
    return (type(value) in (float, int) and 1 <= value <= maximum
            and value == int(value))


def _partition(sites, count, scale):
    """Split the longer bounding-box axis near a proportional workload cut."""
    if count == 1:
        yield tuple(job for _, jobs in sites for job in jobs)
        return
    xs, ys = zip(*(point for point, _ in sites))
    axis = 0 if (max(xs) - min(xs)) * scale >= max(ys) - min(ys) else 1
    sites.sort(key=lambda item: (item[0][axis], item[0][1 - axis]))
    weights = [sum(job.workload for job in jobs) for _, jobs in sites]
    left = count // 2
    right = count - left
    target = sum(weights) * left
    running = 0
    best = None
    # Keep at least one distinct site per team on both sides.
    for i in range(1, len(sites) - right + 1):
        running += weights[i - 1]
        if i >= left:
            rank = (abs(running * count - target), i)
            if best is None or rank < best:
                best = rank
    cut = best[1]
    yield from _partition(sites[:cut], left, scale)
    yield from _partition(sites[cut:], right, scale)


def plan(jobs, teams, hours, wgs84=False):
    """Group whole sites, then compare actual loads to the per-team budget."""
    if type(teams) is not int or not _whole(teams, MAX_TEAMS):
        raise PlanError("teams")
    if type(hours) is not int or not _whole(hours, 100000):
        raise PlanError("hours")

    grouped = {}
    seen = set()
    for job in jobs:
        if len(seen) == MAX_ROWS:
            raise PlanError("size")
        if job.fid in seen:
            raise PlanError("duplicate", job.fid)
        seen.add(job.fid)
        if not (isfinite(job.x) and isfinite(job.y)):
            raise PlanError("geometry", job.fid)
        if wgs84 and not (-180 <= job.x <= 180 and -80 <= job.y <= 80):
            raise PlanError("coordinates", job.fid)
        if not _whole(job.visits, 100000):
            raise PlanError("visits", job.fid)
        if not _whole(job.minutes, 1440):
            raise PlanError("minutes", job.fid)
        grouped.setdefault((job.x, job.y), []).append(job)

    if not seen:
        raise PlanError("empty")
    if len(grouped) < teams:
        raise PlanError("sites")
    scale = 1.0
    if wgs84:
        xs, ys = zip(*grouped)
        if max(xs) - min(xs) > 6 or max(ys) - min(ys) > 6:
            raise PlanError("extent")
        scale = cos(radians((max(ys) + min(ys)) / 2))
    sites = [(xy, sorted(rows, key=lambda job: job.fid))
             for xy, rows in sorted(grouped.items())]
    return [
        Territory(i, rows, sum(job.workload for job in rows), hours * 60)
        for i, rows in enumerate(_partition(sites, teams, scale), 1)
    ]
