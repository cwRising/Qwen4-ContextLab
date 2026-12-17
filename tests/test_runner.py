"""Exercise the HTTP contract without a GPU, external network or model weights."""

import json
import threading
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from tempfile import TemporaryDirectory

from contextlab.plan import read
from contextlab.runner import load, run
from contextlab.server import Server


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_POST(self):
        obj = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        if self.path == "/tokenize":
            n = len(obj["content"].encode()) // 3
            result = {"tokens": [1] * n}
        elif self.path == "/v1/chat/completions":
            n = len(obj["messages"][0]["content"].encode()) // 3
            result = {
                "choices": [
                    {"message": {"content": '{"answer":"UNKNOWN","citation":"NONE"}'}}
                ],
                "usage": {
                    "prompt_tokens": 1 if self.server.truncate else n + 10,
                    "completion_tokens": 10,
                },
            }
        else:
            return self.send_error(404)
        self.send_response(200)
        self.end_headers()
        self.wfile.write(json.dumps(result).encode())


class Runner(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / "results.jsonl"
        self.http = HTTPServer(("127.0.0.1", 0), Handler)
        self.http.truncate = False
        threading.Thread(
            target=self.http.serve_forever, args=(0.01,), daemon=True
        ).start()
        self.addCleanup(self.http.server_close)
        self.addCleanup(self.http.shutdown)
        self.server = Server(f"http://127.0.0.1:{self.http.server_port}", 3)

    def batch(self, limit, pilot=True, tag="test"):
        return run(
            read("plans/rtx-pro-6000.json"),
            "Q2_K-8192-auto",
            self.server,
            self.path,
            tag,
            pilot,
            limit,
            30,
        )

    def test_end_to_end(self):
        self.assertEqual(self.batch(10), 10)
        self.assertEqual(self.batch(10), 0)
        self.assertEqual(self.batch(1, False), 1)
        rows = load(self.path)
        from contextlab.replay import reconstruct

        self.assertTrue(reconstruct(rows, rows[0]["id"]).startswith(b"Use only"))
        self.assertEqual(len(rows), 11)
        self.assertTrue(all(r["status"] == "ok" for r in rows))
        self.assertEqual(sum(r["abstained"] for r in rows), 2)
        with self.assertRaises(ValueError):
            self.batch(1, tag="changed")

    def test_truncation(self):
        self.http.truncate = True
        with self.assertRaises(RuntimeError):
            self.batch(10)
        self.assertEqual([r["status"] for r in load(self.path)], ["error"] * 3)

    def test_duplicate(self):
        self.path.write_text('{"id":"x"}\n' * 2)
        with self.assertRaises(ValueError):
            load(self.path)
