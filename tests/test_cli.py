import json
import subprocess
import sys
import unittest


def cli(*args):
    return subprocess.check_output(
        [sys.executable, "-m", "contextlab", *args], text=True
    )


class Interface(unittest.TestCase):
    def test_print_only(self):
        self.assertIn("--n-cpu-moe 8", cli("launch", "Q4_K_M-32768-host8"))
        self.assertIn("q8_0", cli("launch", "Q2_K-8192-kv8"))

    def test_demo(self):
        self.assertTrue(
            json.loads(
                cli("demo", "--response", '{"answer":"985440","citation":"S000001"}')
            )["verified"]
        )

    def test_report(self):
        result = json.loads(cli("report", "examples/mock.jsonl", "--rate", "1"))
        self.assertEqual(result["overall"]["verified"], 1)
