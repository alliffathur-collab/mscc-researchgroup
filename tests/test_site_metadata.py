import json
import shutil
import struct
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from urllib.parse import urlparse
from urllib.robotparser import RobotFileParser
from xml.etree import ElementTree

from bs4 import BeautifulSoup

from scripts import build_mscc


TITLE = "Molecular Spectroscopy and Computational Chemistry at KFUPM"
DESCRIPTION = (
    "From molecular insight to materials innovation. Explore our research, "
    "publications, people and scientific collaborations at KFUPM."
)
DOMAIN = build_mscc.DOMAIN


class SiteMetadataTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory()
        cls.output = Path(cls.temp.name)

        # The metadata build only needs the brand assets, not the full media library.
        original_copytree = shutil.copytree

        def copy_required(source, destination, dirs_exist_ok=False):
            destination.mkdir(parents=True, exist_ok=True)
            if source.name == "assets":
                original_copytree(source / "brand", destination / "brand")

        with patch.object(build_mscc.shutil, "copytree", side_effect=copy_required):
            build_mscc.render(cls.output)

    @classmethod
    def tearDownClass(cls):
        cls.temp.cleanup()

    def page(self, path=""):
        return BeautifulSoup((self.output / path / "index.html").read_text(encoding="utf-8"), "html.parser")

    def test_homepage_metadata_and_schema(self):
        head = self.page().head
        self.assertEqual(head.title.string, TITLE)
        expected = {
            'meta[name="description"]': DESCRIPTION,
            'meta[property="og:title"]': TITLE,
            'meta[property="og:description"]': DESCRIPTION,
            'meta[property="og:site_name"]': "MSCC Research Group",
            'meta[property="og:type"]': "website",
            'meta[property="og:url"]': DOMAIN,
            'meta[property="og:image"]': DOMAIN + "assets/brand/social-preview.png",
            'meta[property="og:image:secure_url"]': DOMAIN + "assets/brand/social-preview.png",
            'meta[property="og:image:type"]': "image/png",
            'meta[property="og:image:width"]': "1200",
            'meta[property="og:image:height"]': "630",
            'meta[name="twitter:card"]': "summary_large_image",
            'meta[name="twitter:title"]': TITLE,
            'meta[name="twitter:description"]': DESCRIPTION,
            'meta[name="twitter:image"]': DOMAIN + "assets/brand/social-preview.png",
        }
        for selector, value in expected.items():
            with self.subTest(selector=selector):
                matches = head.select(selector)
                self.assertEqual(len(matches), 1)
                self.assertEqual(matches[0]["content"], value)
        for selector in ('meta[property="og:image:alt"]', 'meta[name="twitter:image:alt"]'):
            self.assertTrue(head.select_one(selector)["content"])
        self.assertEqual(head.select_one('link[rel="canonical"]')["href"], DOMAIN)
        graph = json.loads(head.select_one('script[type="application/ld+json"]').string)["@graph"]
        nodes = {node["@type"]: node for node in graph}
        self.assertEqual(nodes["WebSite"]["name"], "MSCC Research Group")
        self.assertEqual(nodes["Organization"]["name"], "MSCC Research Group")
        self.assertEqual(nodes["WebSite"]["publisher"]["@id"], nodes["Organization"]["@id"])
        self.assertEqual(nodes["Organization"]["logo"], DOMAIN + "assets/brand/favicon-512.png")

    def test_sitemap_pages_have_canonical_social_metadata_and_crawl_access(self):
        sitemap = ElementTree.parse(self.output / "sitemap.xml")
        urls = [n.text for n in sitemap.findall("{*}url/{*}loc")]
        self.assertIn(DOMAIN, urls)
        robots = RobotFileParser()
        robots.parse((self.output / "robots.txt").read_text(encoding="utf-8").splitlines())
        self.assertIn(DOMAIN + "sitemap.xml", robots.site_maps())
        for url in urls:
            path = url.removeprefix(DOMAIN)
            with self.subTest(url=url):
                self.assertTrue(robots.can_fetch("*", url))
                head = self.page(path).head
                self.assertEqual(head.select_one('link[rel="canonical"]')["href"], url)
                self.assertEqual(head.select_one('meta[property="og:url"]')["content"], url)
                self.assertEqual(head.select_one('meta[property="og:title"]')["content"], head.title.string)
                self.assertEqual(head.select_one('meta[name="twitter:title"]')["content"], head.title.string)
                self.assertEqual(head.select_one('meta[name="description"]')["content"], DESCRIPTION)
                self.assertEqual(head.select_one('meta[name="twitter:card"]')["content"], "summary_large_image")

    def test_brand_assets_and_image_dimensions(self):
        head = self.page().head
        robots = RobotFileParser()
        robots.parse((self.output / "robots.txt").read_text(encoding="utf-8").splitlines())
        urls = [n["href"] for n in head.select('link[rel="icon"], link[rel="apple-touch-icon"]')]
        urls += [head.select_one('meta[property="og:image"]')["content"]]
        self.assertEqual(len(urls), 7)
        for url in urls:
            with self.subTest(url=url):
                parsed = urlparse(url)
                self.assertEqual((parsed.scheme, parsed.netloc), ("https", "www.mscc-researchgroup.com"))
                self.assertTrue(robots.can_fetch("*", url))
                self.assertTrue((self.output / parsed.path.lstrip("/")).is_file())
        sizes = {"social-preview.png": (1200, 630), "apple-touch-icon.png": (180, 180)}
        sizes.update({f"favicon-{n}.png": (n, n) for n in (48, 96, 192, 512)})
        for name, dimensions in sizes.items():
            with self.subTest(asset=name):
                data = (self.output / "assets" / "brand" / name).read_bytes()
                self.assertEqual(data[:8], b"\x89PNG\r\n\x1a\n")
                self.assertEqual(struct.unpack(">II", data[16:24]), dimensions)
        self.assertEqual((self.output / "assets" / "brand" / "favicon.ico").read_bytes()[:4], b"\0\0\1\0")


if __name__ == "__main__":
    unittest.main()
