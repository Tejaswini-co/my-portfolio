from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlparse
import unittest

ROOT = Path(__file__).resolve().parent
HTML_FILE = ROOT / "index.html"


class PortfolioParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.lang = None
        self.title_seen = False
        self.in_title = False
        self.title_text = []
        self.references = []
        self.ids = set()

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "html":
            self.lang = attrs.get("lang")
        if tag == "title":
            self.title_seen = True
            self.in_title = True
        if attrs.get("id"):
            self.ids.add(attrs["id"])
        for key in ("src", "href"):
            value = attrs.get(key)
            if value:
                self.references.append(value)

    def handle_endtag(self, tag):
        if tag == "title":
            self.in_title = False

    def handle_data(self, data):
        if self.in_title:
            self.title_text.append(data)


class PortfolioSmokeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.parser = PortfolioParser()
        cls.parser.feed(HTML_FILE.read_text(encoding="utf-8"))
        cls.parser.close()

    def test_document_has_language_and_title(self):
        self.assertTrue(self.parser.lang, "The HTML document should declare its language.")
        self.assertTrue(
            self.parser.title_seen and "".join(self.parser.title_text).strip(),
            "The page should have a non-empty title.",
        )

    def test_local_assets_and_pages_exist(self):
        missing = []
        for reference in self.parser.references:
            parsed = urlparse(reference)
            if parsed.scheme or parsed.netloc or reference.startswith("#"):
                continue
            path = (ROOT / parsed.path).resolve()
            if parsed.path and not path.exists():
                missing.append(reference)
        self.assertFalse(missing, "Missing local resources: " + ", ".join(sorted(set(missing))))

    def test_internal_navigation_targets_exist(self):
        missing = [
            ref[1:] for ref in self.parser.references
            if ref.startswith("#") and ref[1:] not in self.parser.ids
        ]
        self.assertFalse(missing, "Missing in-page targets: " + ", ".join(sorted(set(missing))))


if __name__ == "__main__":
    unittest.main()
