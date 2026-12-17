"""Read-only hardware checks for the single-device study."""

import csv
import subprocess


def normalized(name):
    return " ".join(name.upper().split()).removeprefix("NVIDIA ")


def inspect_devices(raw, plan):
    devices = [x for x in csv.reader(raw.splitlines(), skipinitialspace=True) if x]
    if len(devices) != 1 or plan["gpu_count"] != 1:
        raise ValueError("Expected exactly one GPU visible to nvidia-smi")
    name, memory, driver = devices[0]
    if normalized(name) != normalized(plan["gpu"]):
        raise ValueError(f"Expected {plan['gpu']}, detected {name}")
    # Allow for ECC and driver-reserved memory. This is a sanity check, not a
    # statement that an entire context window can fit in the reported space.
    memory_mib = int(memory)
    if memory_mib < plan["memory_gb"] * 1024 * 0.90:
        raise ValueError(f"Unexpected device capacity ({memory_mib} MiB)")
    return dict(gpu=plan["gpu"], count=1, reported_mib=memory_mib, driver=driver)


def preflight(plan):
    try:
        result = subprocess.run(
            [
                "nvidia-smi",
                "--query-gpu=name,memory.total,driver_version",
                "--format=csv,noheader,nounits",
            ],
            capture_output=True,
            text=True,
            check=True,
            timeout=15,
        )
    except (OSError, subprocess.SubprocessError) as e:
        raise RuntimeError("Could not query nvidia-smi on this host") from e
    return inspect_devices(result.stdout, plan)
