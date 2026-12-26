import unittest

from portfolio_gen.checks import check_static

GOOD = "<!doctype html><html><head><title>Portfolio</title></head><body><main></main></body></html>"


def outcome(html, size=None):
    size = len(html.encode("utf-8")) if size is None else size
    return {name: passed for name, passed, _ in check_static(html, size)}


class StaticChecksTests(unittest.TestCase):
    def test_a_plain_page_passes_every_static_check(self):
        self.assertEqual(set(outcome(GOOD).values()), {True})

    def test_an_external_stylesheet_fails(self):
        html = GOOD.replace("<head>", '<head><link rel="stylesheet" href="https://example.invalid/site.css">')
        self.assertFalse(outcome(html)["no_external_urls"])

    def test_a_script_loaded_from_another_host_fails(self):
        html = GOOD.replace("</body>", '<script src="app.js"></script></body>')
        self.assertFalse(outcome(html)["no_external_urls"])

    def test_fragment_links_are_allowed(self):
        html = GOOD.replace("<main>", '<main><a href="#top">top</a>')
        self.assertTrue(outcome(html)["no_external_urls"])

    def test_the_size_limit_is_strict(self):
        self.assertTrue(outcome(GOOD, size=39999)["under_40_kb"])
        self.assertFalse(outcome(GOOD, size=40000)["under_40_kb"])

    def test_text_before_the_doctype_fails_one_file(self):
        self.assertFalse(outcome("Here is your page.\n" + GOOD)["one_file"])

    def test_a_code_fence_fails_one_file(self):
        self.assertFalse(outcome("```html\n" + GOOD + "\n```")["one_file"])

    def test_a_missing_title_fails(self):
        self.assertFalse(outcome(GOOD.replace("<title>Portfolio</title>", ""))["has_title"])


if __name__ == "__main__":
    unittest.main()
