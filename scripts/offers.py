"""Read-only single-GPU shortlist. No key or rental request."""

import json
from datetime import datetime, timezone
from urllib.request import urlopen


def shortlist(data):
    if isinstance(data, dict):
        data = data["nodes"]
    return sorted(
        (float(n["price_per_gpu_hour"]), n.get("gpu_memory_gb"), n.get("tier"))
        for n in data
        if "5090" in n["gpu_model"]
        and n["available_now"]
        and n["available_gpu_count"] >= 1
        and n["min_rentable_gpu_count"] == 1
    )


if __name__ == "__main__":
    with urlopen("https://lium.io/api/public/v1/nodes", timeout=20) as response:
        offers = shortlist(json.load(response))
    print(datetime.now(timezone.utc).isoformat(), "UTC | USD / GPU hour, GB, tier")
    for offer in offers[:10]:
        print(*offer)
