import unittest
from unittest.mock import patch

from contextlab.hardware import inspect_devices, preflight
from scripts.offers import TARGET, shortlist


class Hardware(unittest.TestCase):
    line = "NVIDIA RTX PRO 6000 Blackwell Server Edition, 97887, 580.0\n"

    def test_probe(self):
        with patch("contextlab.hardware.subprocess.run") as probe:
            probe.return_value.stdout = self.line
            self.assertEqual(preflight(TARGET)["reported_mib"], 97887)
        for row in [
            "",
            self.line * 2,
            self.line.replace("Server", "Workstation"),
            self.line.replace("97887", "48128"),
        ]:
            with self.assertRaises(ValueError):
                inspect_devices(row, TARGET)

    def test_single_device_offers(self):
        item = dict(
            gpu_model=TARGET["gpu"],
            gpu_memory_gb=96,
            available_now=True,
            min_rentable_gpu_count=1,
            available_gpu_count=4,
            price_per_gpu_hour=1.50,
            tier="secure",
        )
        rows = [
            item,
            dict(item, gpu_model="RTX 6000 Ada Generation"),
            dict(item, gpu_memory_gb=48),
            dict(item, gpu_model="RTX PRO 6000 Blackwell Workstation Edition"),
            dict(item, min_rentable_gpu_count=8),
            dict(item, available_gpu_count=0),
        ]
        self.assertEqual(shortlist({"nodes": rows}), [(1.5, 96, "secure")])
