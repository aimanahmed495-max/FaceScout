"""Acceptance tests mirroring the capstone's minimum tests. Run: python -m unittest -v tests.test_acceptance"""
import functools
import http.server
import os
import re
import shutil
import tempfile
import threading
import unittest

os.environ["NO_PROXY"] = "localhost,127.0.0.1"
os.environ["no_proxy"] = "localhost,127.0.0.1"

from facescout import collect, db as D, pipeline, report  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = os.path.join(ROOT, "fixtures", "site")
REF = os.path.join(ROOT, "fixtures", "reference", "ref.jpg")


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def seeds_for(port):
    base = f"http://localhost:{port}"
    return ([f"{base}/search_results.html"] + [f"{base}/gallery/event{i}/" for i in range(1, 9)]
            + ["http://not-approved.example/gallery/"])


class Acceptance(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        assert os.path.isdir(SITE), "run: python fixtures/make_fixtures.py"
        handler = functools.partial(Quiet, directory=SITE)
        cls.srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
        cls.port = cls.srv.server_address[1]
        threading.Thread(target=cls.srv.serve_forever, daemon=True).start()
        cls.allow = {f"localhost:{cls.port}"}
        cls.tmp = tempfile.mkdtemp()
        cls.db = D.connect(os.path.join(cls.tmp, "t.db"))
        cls.stats = collect.collect(cls.db, "FS-TEST", seeds_for(cls.port), cls.allow,
                                    os.path.join(cls.tmp, "assets"), delay=0, log=lambda *_: None)
        cls.astats = pipeline.analyze(cls.db, REF, cls.tmp, threshold=0.35, log=lambda *_: None)

    @classmethod
    def tearDownClass(cls):
        cls.srv.shutdown()
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def test_1_source_inventory_logs_success_and_failure(self):
        rows = self.db.execute("SELECT status, COUNT(*) c FROM sources GROUP BY status").fetchall()
        got = {r["status"]: r["c"] for r in rows}
        self.assertGreaterEqual(sum(1 for _ in seeds_for(self.port)), 10)
        self.assertGreaterEqual(got.get("ok", 0), 8)
        self.assertGreaterEqual(got.get("error", 0), 1)          # dead links logged
        self.assertGreaterEqual(got.get("blocked_host", 0), 1)   # out-of-scope host refused

    def test_2_directory_discovery_finds_photos_not_in_search_result(self):
        with open(os.path.join(SITE, "search_results.html")) as f:
            self.assertNotRegex(f.read(), r"IMG_\d+")            # search result lists no photos
        solo = D.connect(os.path.join(self.tmp, "solo.db"))
        collect.collect(solo, "FS-TEST", [f"http://localhost:{self.port}/search_results.html"],
                        self.allow, os.path.join(self.tmp, "solo_assets"), delay=0, log=lambda *_: None)
        self.assertGreaterEqual(solo.execute("SELECT COUNT(*) FROM assets").fetchone()[0], 3)

    def test_3_deduplication_one_asset_per_sha256(self):
        n = self.db.execute("SELECT COUNT(*) FROM assets").fetchone()[0]
        u = self.db.execute("SELECT COUNT(DISTINCT sha256) FROM assets").fetchone()[0]
        self.assertEqual(n, u)
        self.assertGreaterEqual(self.stats["images_duplicate"], 2)

    def test_4_group_photo_detects_multiple_faces(self):
        n = self.db.execute("""SELECT COUNT(*) FROM faces f JOIN assets a ON a.id=f.asset_id
                               WHERE a.filename='IMG_001.jpg'""").fetchone()[0]
        self.assertGreaterEqual(n, 3)

    def test_5_provenance_fields_present(self):
        for a in self.db.execute("SELECT * FROM assets"):
            self.assertTrue(a["source_url"].startswith("http"))
            self.assertTrue(a["filename"])
            self.assertRegex(a["sha256"], r"^[0-9a-f]{64}$")
            self.assertRegex(a["collected_at"], r"^\d{4}-\d\d-\d\dT")

    def test_6_human_review_decisions(self):
        fid = self.db.execute("SELECT id FROM faces ORDER BY similarity DESC LIMIT 1").fetchone()[0]
        for d in ("review", "rejected", "unresolved"):
            D.set_decision(self.db, fid, d, "test")
            self.assertEqual(self.db.execute("SELECT decision FROM faces WHERE id=?", (fid,)).fetchone()[0], d)
        with self.assertRaises(ValueError):
            D.set_decision(self.db, fid, "guilty")

    def test_7_report_has_preview_source_and_limitations(self):
        p = report.build_report(self.db, "FS-TEST", os.path.join(self.tmp, "r.html"),
                                os.path.join(self.tmp, "annotated"), 0.35)
        html = open(p).read()
        self.assertIn("data:image/jpeg;base64,", html)
        self.assertIn("Source URL", html)
        self.assertIn("Limitations", html)
        self.assertIn("not proof of identity", html.lower())

    def test_8_offline_repeatability_same_hashes(self):
        again = D.connect(os.path.join(self.tmp, "again.db"))
        collect.collect(again, "FS-TEST", seeds_for(self.port), self.allow,
                        os.path.join(self.tmp, "again_assets"), delay=0, log=lambda *_: None)
        a = {r[0] for r in self.db.execute("SELECT sha256 FROM assets")}
        b = {r[0] for r in again.execute("SELECT sha256 FROM assets")}
        self.assertEqual(a, b)

    def test_9_out_of_scope_host_never_downloaded(self):
        urls = [r[0] for r in self.db.execute("SELECT source_url FROM assets")]
        self.assertFalse([u for u in urls if "not-approved" in u])

    def test_10_staged_target_variant_is_flagged_and_other_person_is_not(self):
        sim = {r["filename"]: r["similarity"] for r in self.db.execute(
            "SELECT a.filename, MAX(f.similarity) similarity FROM faces f JOIN assets a ON a.id=f.asset_id GROUP BY a.id")}
        self.assertGreaterEqual(sim["IMG_003.jpg"], 0.35)   # mirrored/downscaled/compressed target
        self.assertLess(sim["IMG_010.jpg"], 0.35)           # a different face


if __name__ == "__main__":
    unittest.main(verbosity=2)
