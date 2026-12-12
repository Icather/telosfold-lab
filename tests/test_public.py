"""Check the published entry points without network access or third-party packages."""
from hashlib import sha256
from html.parser import HTMLParser
from pathlib import Path
import unittest
import tempfile
from urllib.parse import urljoin, urlsplit
from xml.etree import ElementTree
from zipfile import ZipFile

from build_kit import FILES, build


ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / "docs"
BASE = "https://icather.github.io/telosfold-lab/"


class Page(HTMLParser):
    def __init__(self):
        super().__init__()
        self.ids = set()
        self.links = []
        self.metadata = {}

    def handle_starttag(self, tag, attrs):
        options = dict(attrs)
        if "id" in options:
            if options["id"] in self.ids:
                raise AssertionError(f"Duplicate ID {options['id']}")
            self.ids.add(options["id"])
        for attribute in ("href", "src", "data-script"):
            if attribute in options:
                self.links.append(options[attribute])
        if tag == "meta" and "property" in options:
            self.metadata[options["property"]] = options["content"]


class PublicTests(unittest.TestCase):
    def test_kit_is_self_contained_and_reproducible(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = build(Path(tmp))
            first = path.read_bytes()
            self.assertEqual(build(Path(tmp)).read_bytes(), first)
            with ZipFile(path) as kit:
                self.assertIsNone(kit.testzip())
                self.assertEqual(kit.namelist(), ["telosfold-kit/" + name for name in FILES])
                for name in FILES:
                    self.assertEqual(kit.read("telosfold-kit/" + name), (ROOT / name).read_bytes())

    def test_historical_protocol_bytes(self):
        digest = sha256((SITE / "protocol/swarm.zh-CN.md").read_bytes()).hexdigest()
        for file in ("EXPERIMENTS.md", "EXPERIMENTS.zh-CN.md"):
            self.assertIn(digest, (ROOT / file).read_text(encoding="utf-8"))

    def test_both_pages_and_assets(self):
        ids = []
        locations = ElementTree.parse(SITE / "sitemap.xml").findall(".//{*}loc")
        self.assertEqual({node.text for node in locations}, {BASE, BASE + "zh/"})
        for lang in ("", "zh/"):
            page = Page()
            page.feed((SITE / lang / "index.html").read_text(encoding="utf-8"))
            ids.append(page.ids)
            self.assertEqual(page.metadata["og:url"], BASE + lang)
            for link in page.links + [page.metadata["og:image"]]:
                if link.startswith("#"):
                    self.assertIn(link[1:], page.ids)
                url = urljoin(BASE + lang, link)
                if url.startswith(BASE):
                    file = SITE / urlsplit(url.removeprefix(BASE)).path
                    self.assertTrue((file / "index.html" if file.is_dir() else file).is_file(), link)
                elif url.startswith("https://github.com/Icather/telosfold-lab/blob/main/"):
                    self.assertTrue((ROOT / urlsplit(url).path.split("/blob/main/")[1]).is_file())
                else:
                    self.assertTrue(url.startswith("https://github.com/Icather/telosfold-lab"), url)
        self.assertEqual(*ids)
