import sys
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import telemetry as t  # noqa: E402


class TestPersonalTelemetry(unittest.TestCase):
    def test_file_classification(self):
        self.assertEqual(t.classify_file("src/app.py"), "code")
        self.assertEqual(t.classify_file("Dockerfile"), "code")
        self.assertEqual(t.classify_file("tests/test_app.py"), "tests")
        self.assertEqual(t.classify_file("src/widget.spec.ts"), "tests")
        self.assertEqual(t.classify_file("docs/architecture.md"), "docs")
        self.assertEqual(t.classify_file("README.md"), "docs")
        self.assertEqual(t.classify_file(".agents/skills/my-skill/SKILL.md"), "skills")
        self.assertEqual(t.classify_file("AGENTS.md"), "skills")
        self.assertIsNone(t.classify_file("package-lock.json"))
        self.assertIsNone(t.classify_file("node_modules/pkg/index.js"))
        self.assertIsNone(t.classify_file("dist/bundle.min.js"))

    def test_parse_git_log_filters_author_and_buckets(self):
        now_iso = datetime.now(timezone.utc).isoformat()
        sample = "\n".join(
            [
                f"__COMMIT__|aaa111|{now_iso}|you@example.com|feat: add collector (#42)",
                "50\t10\tsrc/collector.py",
                "30\t5\ttests/test_collector.py",
                "20\t0\t.agents/skills/demo/SKILL.md",
                "1000\t500\tpackage-lock.json",
                f"__COMMIT__|bbb222|{now_iso}|other@example.com|chore: upstream commit",
                "200\t0\tsrc/other.py",
            ]
        )
        rows = t.parse_git_log(sample, "demo-repo", "Systems", {"you@example.com"})
        self.assertEqual(len(rows), 1)
        r = rows[0]
        self.assertTrue(r["is_pr_merge"])
        self.assertEqual(r["code_added"], 50)
        self.assertEqual(r["code_deleted"], 10)
        self.assertEqual(r["tests_added"], 30)
        self.assertEqual(r["skills_added"], 20)
        self.assertEqual(r["docs_added"], 0)

    def test_sqlite_upsert_and_markdown_report(self):
        now_iso = datetime.now(timezone.utc).isoformat()
        with tempfile.TemporaryDirectory() as tmp:
            db_path = Path(tmp) / "telemetry.db"
            conn = t.init_sqlite(db_path)
            row = {
                "repo": "dotfiles",
                "commit_sha": "abc123",
                "committed_at": now_iso,
                "domain": "Systems",
                "project_key": "DOTFILES",
                "author_email": "you@example.com",
                "is_pr_merge": False,
                "code_added": 80,
                "code_deleted": 0,
                "tests_added": 20,
                "tests_deleted": 0,
                "docs_added": 0,
                "docs_deleted": 0,
                "skills_added": 100,
                "skills_deleted": 0,
            }
            # Upsert twice to verify idempotency
            t.upsert_sqlite(conn, [row])
            t.upsert_sqlite(conn, [row])
            md = t.render_markdown_report(conn, days=30)
            conn.close()
            self.assertIn("**Systems**", md)
            self.assertIn("`50.0%` executable", md)

    def test_load_example_yaml_stdlib(self):
        example = Path(__file__).resolve().parent.parent / "telemetry.example.yaml"
        cfg = t.load_config(example)
        self.assertIn("Systems", cfg["domains"])
        self.assertIn("Projects", cfg["domains"])
        self.assertIn("Work", cfg["domains"])
        self.assertEqual(cfg["author_emails"], ["you@example.com", "you@company.com"])


if __name__ == "__main__":
    unittest.main()
