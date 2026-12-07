import copy
import hashlib
import json
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import build_interconnect as interconnect
import progress_notice as notice


class MechanicalProgressTest(unittest.TestCase):
    def setUp(self):
        self.record = json.loads((ROOT / notice.CONFIG).read_text())
        # Lifecycle examples are stable when the published status/date changes.
        self.record.update(state="paused", updated="2026-12-06")
        self.html = "<main>\r\n<h1>Native CAD</h1>\r\n<p>Earlier study</p></main>\r\n"

    def test_target_pages_receive_identical_notice_and_preserve_original_bytes(self):
        rendered = notice.render(self.record)
        self.assertIn("<h2 id=\"mechanical-r2-progress-title\">IN PROGRESS — checkpoint saved; work paused", rendered)
        self.assertIn('<time datetime="2026-12-06">December 6, 2026</time> (America/Chicago)', rendered)
        self.assertIn('role="status"', rendered)
        for path in notice.ROUTES:
            with self.subTest(path=path):
                updated = notice.apply(self.html, path, rendered)
                self.assertIn("</h1>" + notice.START, updated)
                self.assertEqual(updated, notice.apply(updated, path, rendered))
                stripped = notice.BYTE_BLOCK.sub(b"", updated.encode())
                self.assertEqual(self.html.encode(), stripped)
                self.assertEqual(hashlib.sha256(self.html.encode()).digest(), hashlib.sha256(stripped).digest())
                changed = updated.replace("Earlier study", "Rewritten study")
                self.assertNotEqual(self.html.encode(), notice.BYTE_BLOCK.sub(b"", changed.encode()))

    def test_interconnect_hash_only_strips_notice_from_overview(self):
        overview, fixture = interconnect.ROUTES
        original = self.html.encode()
        with_notice = notice.apply(self.html, overview, notice.render(self.record)).encode()
        self.assertEqual(interconnect.content_hash(original, overview),
                         interconnect.content_hash(with_notice, overview))

        # Review fixture changes inside identical markers are still study changes.
        changed_fixture = original.replace(b"</h1>", b"</h1>" + notice.START.encode()
                                           + b"<p>Changed content</p>" + notice.END.encode())
        self.assertNotEqual(interconnect.content_hash(original, fixture),
                            interconnect.content_hash(changed_fixture, fixture))
        self.assertNotEqual(interconnect.content_hash(original), interconnect.content_hash(changed_fixture))

    def test_non_target_archive_is_unchanged(self):
        path = "showcase/archive/edition/engineering/solar-cad.html"
        self.assertEqual(self.html, notice.apply(self.html, path, notice.render(self.record)))

    def test_resumption_keeps_in_progress_until_explicit_final_verification(self):
        path = notice.ROUTES[0]
        paused = notice.apply(self.html, path, notice.render(self.record))
        self.record.update(state="resumed", updated="2026-12-09")
        resumed = notice.apply(paused, path, notice.render(self.record))
        self.assertIn("IN PROGRESS — checkpoint saved; work resumed", resumed)
        self.assertIn("December 9, 2026", resumed)
        self.assertNotIn("work paused", resumed)
        self.record["state"] = "completed"
        with self.assertRaises(ValueError):
            notice.render(self.record)
        self.record.update(final_verification="https://example.com/review", deliverables_complete=False)
        with self.assertRaisesRegex(ValueError, "original deliverables"):
            notice.render(self.record)
        self.record["deliverables_complete"] = True
        self.assertEqual(self.html, notice.apply(resumed, path, notice.render(self.record)))

    def test_in_progress_rejects_recorded_completion(self):
        for state in ("paused", "resumed"):
            self.record.update(state=state, deliverables_complete=True)
            with self.subTest(state=state), self.assertRaisesRegex(ValueError, "require completed progress"):
                notice.render(self.record)

    def test_text_and_attribute_values_are_escaped(self):
        self.record["summary"] = "<script>alert(1)</script>"
        self.record["evidence"] = [{"url": 'https://example.com/?q="&x=1', "label": "<review>"}]
        rendered = notice.render(self.record)
        self.assertIn("&lt;script&gt;", rendered)
        self.assertIn("&lt;review&gt;", rendered)
        self.assertIn("?q=&quot;&amp;x=1", rendered)
        self.assertNotIn("<script>", rendered)
        bad_record = copy.deepcopy(self.record)
        bad_record["evidence"][0]["url"] = "javascript:alert(1)"
        with self.assertRaises(ValueError):
            notice.render(bad_record)

    def test_builder_requires_current_registered_editable_routes(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            conf = root / notice.CONFIG
            conf.parent.mkdir()
            conf.write_text(json.dumps(self.record))
            for route in notice.ROUTES:
                path = root / route
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(self.html)
            self.assertEqual(notice.render(self.record), notice.load(root, notice.ROUTES, set()))
            with self.assertRaises(ValueError):
                notice.load(root, notice.ROUTES, {notice.ROUTES[0]})
            with self.assertRaises(ValueError):
                notice.load(root, notice.ROUTES[:1], set())

    def test_rejects_malformed_annotation_and_missing_page_title(self):
        path = notice.ROUTES[0]
        for malformed in (self.html + notice.START, "<main>No title</main>"):
            with self.subTest(malformed=malformed), self.assertRaises(ValueError):
                notice.apply(malformed, path, notice.render(self.record))
