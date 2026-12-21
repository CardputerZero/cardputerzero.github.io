import hashlib
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import generate_registry as generator
import prepare_registry_inputs as prepare
import publication_history as publication


class RegistrySyncTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.pool = self.root / "pool"
        self.meta = self.root / "meta"
        self.index = self.root / "Packages"
        self.overrides = self.root / "overrides.json"

    def manifest(self, pkg, version, body=b"package"):
        path = self.pool / pkg
        path.mkdir(parents=True, exist_ok=True)
        filename = f"{pkg}_{version.replace(':', '.')}_arm64.deb"
        record = {"package": pkg, "version": version, "filename": filename,
                  "sha256": hashlib.sha256(body).hexdigest(), "size": len(body)}
        (path / f"{filename}.release.json").write_text(json.dumps(record))
        (path / "meta.json").write_text(json.dumps({"title": pkg}))
        return record

    @staticmethod
    def package(record):
        return (f'Package: {record["package"]}\nVersion: {record["version"]}\n'
                f'Architecture: arm64\nSize: {record["size"]}\nSHA256: {record["sha256"]}\n'
                f'Filename: https://github.com/CardputerZero/packages/releases/download/apt-pool/{record["filename"]}\n\n').encode()

    def test_source_snapshot_uses_debian_version_order_and_rejects_partial_index(self):
        old = self.manifest("sample", "1.9")
        new = self.manifest("sample", "1.10")
        other = self.manifest("another", "1:0.1")
        expected = prepare.catalog_from_snapshot(self.pool)
        self.assertEqual(expected["sample"], [new])
        self.index.write_bytes(self.package(old) + self.package(other))
        with self.assertRaisesRegex(ValueError, "mismatched=.*sample"):
            prepare.check_index(self.index, expected)
        self.index.write_bytes(self.package(new))
        with self.assertRaisesRegex(ValueError, "missing=.*another"):
            prepare.check_index(self.index, expected)
        self.index.write_bytes(self.package(old) + self.package(new) + self.package(other))
        self.assertEqual(prepare.check_index(self.index, expected)["sample"]["Version"], "1.10")

    def test_expected_hash_retries_stale_index_and_publishes_complete_snapshot(self):
        old = self.manifest("sample", "1.0")
        current = self.manifest("sample", "2.0")
        good = self.package(current)
        source = [io.BytesIO(self.package(old)), io.BytesIO(good)]
        with patch.object(prepare.urllib.request, "urlopen", side_effect=source) as fetch, \
             patch.object(prepare.time, "sleep"):
            prepare.prepare(self.pool, self.index, self.meta, hashlib.sha256(good).hexdigest())
        self.assertEqual(fetch.call_count, 2)
        self.assertEqual(self.index.read_bytes(), good)
        registry = generator.build_registry(self.index, self.meta, self.overrides, {})
        self.assertEqual(registry["apps"][0]["version"], "2.0")

    def test_missing_metadata_cannot_replace_previous_registry(self):
        first = self.manifest("sample", "1.0")
        second = self.manifest("another", "1.0")
        (self.pool / "another/meta.json").unlink()
        self.index.write_bytes(self.package(first))
        with patch.object(prepare.urllib.request, "urlopen") as fetch, self.assertRaisesRegex(ValueError, "another"):
            prepare.prepare(self.pool, self.index, self.meta)
        fetch.assert_not_called()
        self.index.write_bytes(self.package(first) + self.package(second))
        self.meta.mkdir()
        (self.meta / "sample.json").write_text('{"title":"sample"}')
        with self.assertRaisesRegex(ValueError, "another"):
            generator.build_registry(self.index, self.meta, self.overrides, {})

    def test_legitimate_withdrawal_and_empty_snapshot_are_allowed(self):
        expected = prepare.catalog_from_snapshot(self.pool)
        self.index.write_bytes(b"")
        self.assertEqual(prepare.check_index(self.index, expected), {})
        self.meta.mkdir()
        self.assertEqual(generator.build_registry(self.index, self.meta, self.overrides, {})["apps"], [])

    def generate(self, *records):
        self.index.write_bytes(b"".join(self.package(record) for record in records))
        self.meta.mkdir(exist_ok=True)
        for record in records:
            pkg = record["package"]
            (self.meta / f"{pkg}.json").write_text(json.dumps({"title": pkg, "install_count": 999}))
        out = self.root / "generated"
        if not out.exists():
            out.mkdir()
            (out / publication.HISTORY_FILENAME).write_text('{"schema_version":1,"packages":{}}')
        with patch.object(sys, "argv", ["generate_registry.py", "--packages", str(self.index),
                                       "--meta-dir", str(self.meta), "--overrides", str(self.overrides),
                                       "--out", str(out)]):
            self.assertEqual(generator.main(), 0)
        data = (out / "registry.json").read_bytes()
        self.assertEqual(data, (out / "registry-index.json").read_bytes())
        return json.loads(data)

    def test_package_sync_preserves_refreshed_stats_by_package(self):
        old = self.generate(self.manifest("sample", "1.0"), self.manifest("withdrawn", "1.0"))
        self.assertNotIn("install_stats", old)
        self.assertNotIn("install_count", old["apps"][0])
        stats = {"schema_version": 1, "as_of": "2026-12-21T05:47:21Z", "scope": "since_rollout"}
        old["install_stats"] = stats
        old["apps"][0]["install_count"] = 42
        old["apps"][1]["install_count"] = 7
        (self.root / "generated/registry.json").write_text(json.dumps(old))

        updated = self.manifest("sample", "2.0", b"updated")
        added = self.manifest("another", "1.0")
        for _ in range(2):
            registry = self.generate(updated, added)
            self.assertEqual(registry["install_stats"], stats)
            self.assertEqual([(a["download"]["package"], a["version"], a["install_count"])
                              for a in registry["apps"]], [("another", "1.0", 0), ("sample", "2.0", 42)])

    def test_invalid_stats_cannot_replace_previous_registry(self):
        record = self.manifest("sample", "1.0")
        old = self.generate(record)
        old["install_stats"] = {"schema_version": 1, "as_of": "2026-12-21T05:47:21Z", "scope": "since_rollout"}
        path = self.root / "generated/registry.json"
        for count in (True, -1, "42", None):
            with self.subTest(count=count):
                old["apps"][0]["install_count"] = count
                path.write_text(json.dumps(old))
                with self.assertRaisesRegex(ValueError, "install count"):
                    self.generate(record)
                self.assertEqual(json.loads(path.read_text()), old)

    def test_publication_metadata_stays_stable_and_tracks_real_binary_updates(self):
        record = self.manifest("sample", "1.0")
        self.index.write_bytes(self.package(record))
        self.meta.mkdir()
        meta_path = self.meta / "sample.json"
        meta_path.write_text(json.dumps({"title": "sample", "published_at": "2020-01-01T00:00:00Z", "updated_at": "2020-01-01T00:00:00Z"}))
        history = {}

        def build(timestamp):
            with patch.object(generator, "now_iso", return_value=timestamp):
                return generator.build_registry(self.index, self.meta, self.overrides, history)["apps"]

        first = build("2026-11-01T12:00:00+08:00")[0]
        self.assertEqual(first["published_at"], "2026-11-01T04:00:00+00:00")
        self.assertEqual(first["updated_at"], first["published_at"])
        meta_path.write_text(json.dumps({"title": "sample", "description": "listing edit"}))
        repeated = build("2026-11-02T12:00:00+08:00")[0]
        self.assertEqual(repeated["published_at"], first["published_at"])
        self.assertEqual(repeated["updated_at"], first["updated_at"])

        new = self.manifest("sample", "2.0")
        self.index.write_bytes(self.package(new))
        updated = build("2026-11-03T12:00:00+08:00")[0]
        self.assertEqual(updated["published_at"], first["published_at"])
        self.assertEqual(updated["updated_at"], "2026-11-03T04:00:00+00:00")

        self.index.write_bytes(b"")  # Temporarily withdrawn, then restored.
        self.assertEqual(build("2026-11-04T12:00:00+08:00"), [])
        self.index.write_bytes(self.package(new))
        restored = build("2026-11-05T12:00:00+08:00")[0]
        self.assertEqual(restored["published_at"], first["published_at"])
        self.assertEqual(restored["updated_at"], updated["updated_at"])

    def test_bootstrap_uses_first_approved_main_snapshot_not_mock_or_meta_date(self):
        repo = self.root / "history-repo"
        repo.mkdir()
        def git(*args, date=None):
            env = os.environ.copy()
            if date:
                env.update(GIT_AUTHOR_DATE=date, GIT_COMMITTER_DATE=date)
            subprocess.run(["git", "-C", str(repo), "-c", "user.name=Test", "-c", "user.email=test@example.com", "-c", "commit.gpgsign=false", *args], check=True, env=env, capture_output=True)
        git("init", "-b", "main")
        generated = repo / "generated"
        generated.mkdir()
        def snapshot(registry_id, status, version, date):
            app = {"version": version, "published_at": "2020-01-01T00:00:00Z",
                   "review": {"status": status}, "download": {"type": "deb", "package": "sample", "sha256": version}}
            (generated / "registry.json").write_text(json.dumps({"registry_id": registry_id, "apps": [app]}))
            git("add", "generated/registry.json")
            git("commit", "-m", "registry snapshot", date=date)

        snapshot("cardputerzero-appstore-hub-mock", "approved", "0.1", "2026-10-01T01:00:00Z")
        snapshot(publication.REGISTRY_ID, "pending", "1.0", "2026-10-02T01:00:00Z")
        snapshot(publication.REGISTRY_ID, "approved", "1.0", "2026-10-03T01:00:00Z")
        snapshot(publication.REGISTRY_ID, "approved", "2.0", "2026-10-04T01:00:00Z")
        git("checkout", "-b", "unpublished")
        snapshot(publication.REGISTRY_ID, "approved", "3.0", "2026-10-05T01:00:00Z")
        git("checkout", "main")
        history = publication.bootstrap_history(repo)
        self.assertEqual(history["sample"]["published_at"], "2026-10-03T01:00:00+00:00")
        self.assertEqual(history["sample"]["updated_at"], "2026-10-04T01:00:00+00:00")
        self.assertEqual(history["sample"]["version"], "2.0")

        history_path = generated / publication.HISTORY_FILENAME
        history_path.write_text(json.dumps({"schema_version": 1, "packages": history}))
        with patch.object(publication, "bootstrap_history", side_effect=AssertionError("must not re-scan history")):
            self.assertEqual(publication.load_history(history_path, repo), history)

    def test_unapproved_package_has_no_publication_time(self):
        record = self.manifest("sample", "1.0")
        self.index.write_bytes(self.package(record))
        self.meta.mkdir()
        (self.meta / "sample.json").write_text(json.dumps({"title": "sample", "review_status": "pending"}))
        history = {}
        app = generator.build_registry(self.index, self.meta, self.overrides, history)["apps"][0]
        self.assertEqual(app["published_at"], "")
        self.assertEqual(app["updated_at"], "")
        self.assertEqual(history, {})

    def test_unavailable_complete_index_leaves_existing_output_unchanged(self):
        self.manifest("sample", "2.0")
        self.index.write_bytes(b"previous")
        with patch.object(prepare.urllib.request, "urlopen", side_effect=lambda *a, **k: io.BytesIO(b"")), \
             patch.object(prepare.time, "sleep"), self.assertRaises(RuntimeError):
            prepare.fetch_index(self.index, prepare.catalog_from_snapshot(self.pool), attempts=2)
        self.assertEqual(self.index.read_bytes(), b"previous")


if __name__ == "__main__":
    unittest.main()
