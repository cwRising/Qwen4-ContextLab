"""Matched cells share the exact same task seed across execution profiles."""

import json
from itertools import product
from pathlib import Path


def read(path):
    return json.loads(Path(path).read_text())


def cells(plan, pilot=False):
    part = plan["pilot"] if pilot else plan
    for q, n, mode in product(plan["quantizations"], part["windows"], plan["profiles"]):
        yield f"{q}-{n}-{mode}", q, n, mode


def jobs(plan, cell, pilot=False):
    _, q, n, mode = next(c for c in cells(plan, pilot) if c[0] == cell)
    part = plan["pilot"] if pilot else plan
    for r, i in product(range(part["repeats"]), range(part["samples"])):
        yield dict(
            id=f"{plan['study']}/{cell}/{r}/{i}",
            cell=cell,
            quant=q,
            window=n,
            profile=mode,
            repeat=r,
            sample=i,
            seed=r * plan["samples"] + i,
        )


def summary(plan, pilot=False):
    """Price each window separately. The pilot reuses the first full-study seeds."""
    part = plan["pilot"] if pilot else plan
    if plan["gpu_count"] != 1:
        raise ValueError("Only one GPU is supported")
    if (
        not set(part["windows"]).issubset(plan["windows"])
        or part["samples"] > plan["samples"]
        or part["repeats"] > plan["repeats"]
        or part["setup_hours"] > plan["setup_hours"]
    ):
        raise ValueError("Pilot must be a subset of the study")
    windows = []
    group = list(cells(plan, pilot))
    for n in part["windows"]:
        count = (
            sum(window == n for _, _, window, _ in group)
            * part["repeats"]
            * part["samples"]
        )
        allowance = plan["seconds_per_window"][str(n)]
        if allowance <= 0 or count <= 0:
            raise ValueError("Invalid window budget")
        windows.append(
            dict(
                tokens=n,
                requests=count,
                seconds_per_trial=allowance,
                hours=count * allowance / 3600,
            )
        )
    hours = sum(w["hours"] for w in windows)
    setup = part["setup_hours"]
    reserve = 0 if pilot else plan["reserve_hours"]
    total = hours + setup + reserve
    ceiling = min(part.get("ceiling_hours", plan["ceiling_hours"]), plan["ceiling_hours"])
    if min(setup, reserve) < 0 or total > ceiling:
        raise ValueError("Planning ceiling exceeded")
    return dict(
        gpu=plan["gpu"],
        gpu_count=plan["gpu_count"],
        memory_gb=plan["memory_gb"],
        cells=len(group),
        requests=sum(w["requests"] for w in windows),
        windows=windows,
        planned_measurement_hours=hours,
        setup_hours=setup,
        reserve_hours=reserve,
        total_gpu_hours=total,
        ceiling_hours=ceiling,
    )
