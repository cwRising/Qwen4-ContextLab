"""Matched cells share the exact same task seed across execution profiles."""

from itertools import product
from pathlib import Path
import json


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
    group = list(cells(plan, pilot))
    total = sum(1 for c, *_ in group for _ in jobs(plan, c, pilot))
    hours = total * plan["seconds_per_trial"] / 3600
    setup = 2 if pilot else plan["setup_hours"]
    reserve = 0 if pilot else plan["reserve_hours"]
    if hours + setup + reserve > plan["ceiling_hours"]:
        raise ValueError("Planning ceiling exceeded")
    return dict(
        cells=len(group),
        requests=total,
        planned_measurement_hours=hours,
        setup_hours=setup,
        reserve_hours=reserve,
        total_gpu_hours=hours + setup + reserve,
    )
