"""Offline pilot checks. No model, provider or GPU required."""

import csv
import hashlib
import io
import json
import os
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from contextlab import lium
from contextlab.forecast import matrix, memory, publish, schedule
from contextlab.plan import jobs, read


class Pilot(unittest.TestCase):
    def setUp(self):
        self.plan = read(lium.PLAN)
        self.model = read(lium.MODEL)
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)

    def test_scopes_and_budget(self):
        table = list(matrix(self.plan, self.model, [], []))
        self.assertEqual(len(table), 30)
        self.assertEqual(sum(r["full_runs"] for r in table), 14400)
        self.assertEqual(sum(r["full_projection_h"] for r in table), 720)
        self.assertEqual(sum(r["focus_runs"]*r["assumed_s"] for r in table), 6210)
        full = dict(schedule(self.plan, "all"))
        focus = dict(schedule(self.plan, "focus"))
        self.assertEqual(sum(focus.values()), 18)
        self.assertEqual(sum(full.values()), 120)
        self.assertTrue(focus.keys() < full.keys())
        self.assertEqual(set(k.split("-")[1] for k in focus), {"131072", "262144"})
        self.assertTrue(all(r["mean_s"] is None for r in table))

    def test_estimate_files(self):
        publish(self.root, self.plan, self.model)
        for name in ("report.md", "configurations.csv"):
            self.assertEqual((self.root/name).read_bytes(),
                             (Path("guides/estimates")/name).read_bytes())

    def test_focus_scenarios_never_create_observations(self):
        lium.focus_budget(self.plan, self.model, self.root)
        self.assertEqual({p.name for p in self.root.iterdir()}, {"focus.md", "focus-estimates.csv"})
        for p in self.root.iterdir():
            self.assertEqual(p.read_bytes(), (Path("guides/estimates") / p.name).read_bytes())
        with (self.root / "focus-estimates.csv").open() as f:
            rows = list(csv.DictReader(f))
        self.assertEqual({r["basis"] for r in rows}, {"estimate_only"})
        self.assertEqual({r["cell"]: int(r["planned_attempts"]) for r in rows},
                         dict(schedule(self.plan, "focus")))
        self.assertEqual(sum(int(r["budget_s"]) for r in rows), 6210)
        for r in rows:
            self.assertAlmostEqual(float(r["estimated_group_s_at_5000_effective_input_tps"]),
                                   3 * int(r["assumed_prompt_tokens"]) / 5000)

    def test_packed_storage(self):
        w = self.model["weights"]["Q4_K_M"]
        auto = memory(w, 262144, "auto")
        self.assertEqual(auto["kv_gib"], 5)
        self.assertEqual(memory(w, 262144, "kv8")["kv_gib"], 5*34/64)
        host = memory(w, 262144, "host8")
        self.assertAlmostEqual(auto["subtotal_ple_gpu_gib"]-host["subtotal_ple_gpu_gib"], 3.375)

    def test_mixed_and_failed(self):
        cell, _ = schedule(self.plan, "focus")[0]
        trials = list(jobs(self.plan, cell, True))
        rows = [dict(j, elapsed_s=t, status="ok", tag="test", plan=lium.digest(self.plan))
                for j, t in zip(trials, [9, 11])]
        def self_cell():
            return next(r for r in matrix(self.plan, self.model, rows, []) if r["cell"] == cell)
        result = self_cell()
        self.assertEqual(result["basis"], "measured")
        self.assertEqual(result["remaining_h"], 478*10/3600)
        self.assertEqual(result["full_projection_h"], 480*10/3600)
        rows[1].update(status="error", oom=True)
        result = self_cell()
        self.assertIn("oom", result["issues"])
        self.assertEqual(result["mean_s"], 9)
        self.assertIsNone(result["remaining_h"])
        rows[1]["plan"] = "changed"
        with self.assertRaises(ValueError):
            self_cell()

    def test_shard_check(self):
        item = dict(size=3, sha256=hashlib.sha256(b"xyz").hexdigest())
        path = self.root/"tiny"
        path.write_bytes(b"xyz")
        lium.verify_file(path, item)
        path.write_bytes(b"xyZ")
        with self.assertRaises(ValueError):
            lium.verify_file(path, item)

    def test_oom_during_load(self):
        cell = "Q2_K-131072-auto"
        event = dict(cell=cell, status="oom", startup_s=7)
        table = list(matrix(self.plan, self.model, [], [event]))
        r = next(r for r in table if r["cell"] == cell)
        self.assertEqual(r["attempted"], 0)
        self.assertEqual(r["basis"], "review")
        self.assertIsNone(r["full_projection_h"])
        self.assertEqual(r["startup_s"], 7)

    @unittest.skipUnless(sys.platform.startswith("linux"), "Linux process integration")
    def test_synthetic_local_server(self):
        # Use temporary executables and a loopback HTTP server to test lifecycle.
        def executable(name, body):
            path = self.root/name
            path.write_text("#!" + sys.executable + "\n" + body)
            path.chmod(0o755)

        executable("nvidia-smi", """
import sys
if '-l' in sys.argv:
    print('now, 1100, 42')
else:
    print('NVIDIA RTX PRO 6000 Blackwell Server Edition, 97000, test')
""")
        executable("llama-server", """
from http.server import BaseHTTPRequestHandler, HTTPServer
import sys, json, os
if '--version' in sys.argv:
    print('mock')
    sys.exit(0)
class Handler(BaseHTTPRequestHandler):
    def reply(self, obj, code=200):
        self.send_response(code)
        self.end_headers()
        self.wfile.write(json.dumps(obj).encode())
    def do_GET(self):
        self.reply({'status':'ok'})
    def do_POST(self):
        data=json.loads(self.rfile.read(int(self.headers['Content-Length'])))
        if self.path == '/tokenize':
            self.reply({'tokens':[1]*7900})
        elif os.getenv('TEST_OOM'):
            self.reply({'error':'CUDA out of memory'}, 500)
        else:
            self.reply({'choices':[{'message':{'content':'{}'}}],
                        'usage':{'prompt_tokens':7901,'completion_tokens':1}})
print('offloaded 8/8 layers to GPU',flush=True)
HTTPServer(('127.0.0.1',int(sys.argv[sys.argv.index('--port')+1])),Handler).serve_forever()
""")
        test_cell = "Q2_K-8192-auto"
        args = SimpleNamespace(download=False, models=self.root, out=self.root/"results", scope="focus",
                               minutes=2, startup_timeout=10)
        with patch.dict(os.environ, PATH=str(self.root)+os.pathsep+os.environ["PATH"]), \
                patch.object(lium, "prepare", return_value={"Q2_K": "dummy"}), \
                patch.object(lium, "schedule", return_value=[(test_cell, 2)]), \
                redirect_stdout(io.StringIO()):
            lium.run(args, self.plan, self.model)
            lium.report(args.out)
            with (args.out/"attempts.csv").open() as f:
                self.assertEqual(len(list(csv.DictReader(f))), 2)
            events = json.loads((args.out/"launches.jsonl").read_text())
            self.assertEqual(events["peak_mib"], 1100)
            self.assertEqual(events["mean_util_pct"], 42)
            with self.assertRaises(FileExistsError):
                lium.run(args, self.plan, self.model)
            os.environ["TEST_OOM"] = "1"
            args.out = self.root/"failed"
            with self.assertRaisesRegex(RuntimeError, "review_failures"):
                lium.run(args, self.plan, self.model)
            self.assertTrue(lium.load(args.out/"results.jsonl")[0]["oom"])
            self.assertIn("oom", (args.out/"report.md").read_text())
