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

    def test_depth_examples(self):
        from contextlab.corpus import build
        from scripts.publish_plan import examples

        for depth, translations in examples().items():
            self.assertEqual(set(translations), {"en", "zh"})
            for language, sample in translations.items():
                case = build(sample["seed"], 21)
                self.assertEqual(case.language, language)
                self.assertEqual(sample["records"], case.prompt.splitlines()[1:-1])
                self.assertIn(
                    sample["target"] + "B", sample["records"][sample["decoy"]]
                )
                if depth == "absent":
                    self.assertEqual((case.answer, case.citation), ("UNKNOWN", "NONE"))
                else:
                    self.assertEqual(int(case.citation[1:]), int(depth) // 5 + 1)

    def test_readme_cases(self):
        from collections import Counter

        from contextlab.corpus import build

        case = build(2, 21)
        self.assertIn(
            f"`{case.answer}` with source `{case.citation}`",
            Path("README.md").read_text(),
        )
        counts = Counter()
        for seed in range(480):
            row = build(seed, 21)
            key = 0 if row.answer == "UNKNOWN" else row.depth
            counts[row.language, key] += 1
        for lang in ("en", "zh"):
            self.assertEqual(
                [counts[lang, d] for d in [0.1, 0.5, 0.9, 0]], [64, 64, 64, 48]
            )
        for page in ["README.md", "guides/runbook.md", "docs/index.html"]:
            self.assertNotIn(r"\n", Path(page).read_text())
