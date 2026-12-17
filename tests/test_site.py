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
