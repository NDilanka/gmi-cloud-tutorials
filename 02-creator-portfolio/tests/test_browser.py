import tempfile
import unittest
from pathlib import Path

from portfolio_gen.browser import check_browser
from portfolio_gen.reference import render
from portfolio_gen.sets import get_set, load_sets


def run(html, set_id="set_01"):
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "page.html"
        path.write_text(html, encoding="utf-8")
        return {name: (passed, detail) for name, passed, detail in check_browser(path, get_set(set_id))}


class BrowserChecksTests(unittest.TestCase):
    def test_the_reference_page_passes_every_browser_check_for_all_four_sets(self):
        for portfolio_set in load_sets():
            results = run(render(portfolio_set), portfolio_set.id)
            failed = {name: detail for name, (passed, detail) in results.items() if not passed}
            self.assertEqual(failed, {}, portfolio_set.id)

    def test_a_card_with_the_wrong_tag_fails_the_filter_count(self):
        html = render(get_set("set_01")).replace('data-tag="print"', 'data-tag="zzz"', 1)
        passed, detail = run(html)["right_filter_counts"]
        self.assertFalse(passed)
        self.assertIn("expected 2", detail)

    def test_a_script_from_another_host_fails_the_request_check(self):
        html = render(get_set("set_01")).replace("</body>", '<script src="https://example.invalid/app.js"></script></body>')
        self.assertFalse(run(html)["no_external_requests"][0])

    def test_an_uncaught_error_fails_the_console_check(self):
        html = render(get_set("set_01")).replace("</body>", "<script>throw new Error('boom')</script></body>")
        self.assertFalse(run(html)["zero_console_errors"][0])

    def test_a_covered_backdrop_button_does_not_hide_a_working_close_button(self):
        html = render(get_set("set_01"))
        html = html.replace(
            '<div id="lightbox" role="dialog" aria-modal="true" aria-labelledby="lb-name" hidden>',
            '<div id="lightbox" role="dialog" aria-modal="true" aria-labelledby="lb-name" hidden>'
            '<button type="button" class="lb-backdrop" aria-label="Close dialog" tabindex="-1" '
            'style="position:absolute;inset:0;background:none;border:0"></button>',
        ).replace(".panel {", ".panel { position: relative;")
        self.assertTrue(run(html)["lightbox_opens_and_closes"][0])

    def test_a_missing_lightbox_fails_the_lightbox_check(self):
        html = render(get_set("set_01")).replace('id="lightbox"', 'id="box"')
        self.assertFalse(run(html)["lightbox_opens_and_closes"][0])


if __name__ == "__main__":
    unittest.main()
