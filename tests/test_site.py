import unittest
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlparse


class Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.ids = set()
        self.urls = []

    def handle_starttag(self, tag, attrs):
        for key, value in attrs:
            if key == "id":
                self.ids.add(value)
            if key in ("src", "href"):
                self.urls.append(value)


class Site(unittest.TestCase):
    def test_links(self):
        links = Links()
        links.feed(Path("docs/index.html").read_text())
        for url in links.urls:
            parts = urlparse(url)
            if parts.scheme:
                continue
            if parts.path:
                self.assertTrue((Path("docs") / parts.path).is_file(), url)
            elif parts.fragment:
                self.assertIn(parts.fragment, links.ids)

    def test_fixture(self):
        self.assertEqual(
            Path("examples/mock.jsonl").read_bytes(),
            Path("docs/assets/mock.jsonl").read_bytes(),
        )

    def test_manifest_sync(self):
        from contextlab.plan import read, summary
        from scripts.publish_plan import render

        plan = read("plans/rtx-pro-6000.json")
        self.assertEqual(Path("docs/js/plan.js").read_text(), render())
        budget = summary(plan)
        for name in (
            "docs/index.html",
            "README.md",
            "guides/budget.md",
            "guides/protocol.md",
            "research/protocol.tex",
        ):
            page = Path(name).read_text()
            with self.subTest(name=name):
                self.assertIn(budget["gpu"], page)
                self.assertIn(f"{budget['ceiling_hours']} GPU-hour", page)
                self.assertIn(f"{budget['memory_gb']} GB", page)
        for window in budget["windows"]:
            row = "| {}K | {:,} | {} | {:g} |".format(
                window["tokens"] // 1024,
                window["requests"],
                window["seconds_per_trial"],
                window["hours"],
            )
            self.assertIn(row, Path("guides/budget.md").read_text())

    def test_cloud_guides(self):
        providers = {
            "docs.aws.amazon.com",
            "learn.microsoft.com",
            "docs.vast.ai",
            "docs.runpod.io",
        }
        page = Path("docs/index.html").read_text()
        readme = Path("README.md").read_text()
        guide = Path("guides/cloud.md").read_text()
        links = Links()
        links.feed(page)
        official = [u for u in links.urls if urlparse(u).hostname in providers]
        self.assertEqual({urlparse(u).hostname for u in official}, providers)
        for url in official:
            with self.subTest(url=url):
                self.assertEqual(urlparse(url).scheme, "https")
                self.assertIn(url, readme)
                self.assertIn(url, guide)
        for asset in Path("docs/assets/cloud").glob("*.svg"):
            self.assertIn(str(asset), readme)
