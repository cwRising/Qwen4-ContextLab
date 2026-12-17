"""List only offers that allow renting one unit of the requested GPU."""

import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[1]
if __name__ == "__main__":
    sys.path.insert(0, str(ROOT))

from contextlab.hardware import normalized
from contextlab.plan import read

TARGET = read(ROOT / "plans" / "rtx-pro-6000.json")


def shortlist(data):
    if isinstance(data, dict):
        data = data["nodes"]
    return sorted(
        (float(n["price_per_gpu_hour"]), n["gpu_memory_gb"], n.get("tier") or "unknown")
        for n in data
        if normalized(n["gpu_model"]) == normalized(TARGET["gpu"])
        and n.get("gpu_memory_gb") == TARGET["memory_gb"]
        and n["available_now"]
        and n["available_gpu_count"] >= 1
        and n["min_rentable_gpu_count"] == TARGET["gpu_count"] == 1
    )


if __name__ == "__main__":
    with urlopen("https://lium.io/api/public/v1/nodes", timeout=20) as response:
        offers = shortlist(json.load(response))
    print("1 ×", TARGET["gpu"])
    print(datetime.now(timezone.utc).isoformat(), "UTC | USD / GPU hour, GB, tier")
    if not offers:
        print("No matching single-device offers currently available.")
    for offer in offers[:10]:
        print(*offer)
