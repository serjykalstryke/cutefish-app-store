"""Persistent AppStream cache contracts."""
import importlib.util
import concurrent.futures
import json
import threading
import time
import subprocess
import sys
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

spec = importlib.util.spec_from_file_location(
    "backend",
    Path(__file__).parents[1] / "backend/app_store_backend.py",
)
b = importlib.util.module_from_spec(spec)
spec.loader.exec_module(b)


class AppStreamCacheTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)

        env = patch.dict(os.environ, {
            "XDG_CACHE_HOME": str(self.root / "cache"),
        })
        env.start()
        self.addCleanup(env.stop)

        self.path = self.root / "appstream.xml"
        self.write_catalog("Example")

    def write_catalog(self, name):
        self.path.write_text(f"""
<components>
  <component type="desktop-application">
    <id>org.example.App</id>
    <name>{name}</name>
    <pkgname>example</pkgname>
    <bundle type="flatpak">app/org.example.App/x86_64/stable</bundle>
    <icon type="stock">example</icon>
    <icon type="cached">example.png</icon>
  </component>
</components>
""")

    def test_warm_cache_skips_xml_parser(self):
        first = b.appstream_components([self.path])
        with patch.object(
            b, "parse_appstream_components",
            side_effect=AssertionError("Reparsed cached metadata"),
        ):
            self.assertEqual(
                b.appstream_components([self.path]), first
            )

    def test_changed_metadata_invalidates_cache(self):
        b.appstream_components([self.path])
        self.write_catalog("Updated Example")
        self.assertEqual(
            b.appstream_components([self.path])[0]["name"],
            "Updated Example",
        )

    def test_corrupted_cache_recovers(self):
        first = b.appstream_components([self.path])
        b.appstream_cache_path(self.path).write_text("{broken")
        self.assertEqual(
            b.appstream_components([self.path]), first
        )

    def test_icon_availability_remains_live(self):
        first = b.appstream_components([self.path])[0]
        self.assertEqual(first["icon"], "example")

        icon = self.root / "icons/128x128/example.png"
        icon.parent.mkdir(parents=True)
        icon.write_bytes(b"fixture")

        with patch.object(
            b, "parse_appstream_components",
            side_effect=AssertionError("Reparsed metadata"),
        ):
            self.assertEqual(
                b.appstream_components([self.path])[0]["icon"],
                str(icon),
            )
            icon.unlink()
            self.assertEqual(
                b.appstream_components([self.path])[0]["icon"],
                "example",
            )

    def test_missing_source_does_not_return_stale_cache(self):
        b.appstream_components([self.path])
        self.path.unlink()
        self.assertEqual(b.appstream_components([self.path]), [])

    def test_cache_write_failure_preserves_results(self):
        with patch.object(b, "atomic_file", side_effect=OSError):
            self.assertEqual(
                b.appstream_components([self.path])[0]["name"],
                "Example",
            )

    def test_invalid_xml_is_not_cached(self):
        self.path.write_text("<components><component>")
        b.appstream_components([self.path])
        self.assertFalse(
            b.appstream_cache_path(self.path).exists()
        )


    def test_malformed_metadata_recovers(self):
        expected = b.appstream_components([self.path])
        cache = b.appstream_cache_path(self.path)
        record = json.loads(cache.read_text())
        record["items"][0]["name"] = ["invalid"]
        cache.write_text(json.dumps(record))
        self.assertEqual(
            b.appstream_components([self.path]), expected
        )

    def test_oversized_cache_is_rejected(self):
        cache = b.appstream_cache_path(self.path)
        cache.parent.mkdir(parents=True)
        cache.write_bytes(b"x" * 1024)
        with patch.object(b, "APPSTREAM_CACHE_MAX_BYTES", 512):
            with self.assertRaises(ValueError):
                b.read_appstream_cache(cache)
            self.assertEqual(
                b.appstream_components([self.path])[0]["name"],
                "Example",
            )

    def test_cache_symlink_is_not_followed(self):
        cache = b.appstream_cache_path(self.path)
        cache.parent.mkdir(parents=True)
        target = self.root / "unrelated.json"
        target.write_text("untouched")
        cache.symlink_to(target)

        self.assertEqual(
            b.appstream_components([self.path])[0]["name"],
            "Example",
        )
        self.assertEqual(target.read_text(), "untouched")
        self.assertFalse(cache.is_symlink())

    def test_named_pipe_is_rejected(self):
        cache = b.appstream_cache_path(self.path)
        cache.parent.mkdir(parents=True)
        os.mkfifo(cache)

        with self.assertRaises(ValueError):
            b.read_appstream_cache(cache)

        self.assertEqual(
            b.appstream_components([self.path])[0]["name"],
            "Example",
        )
        self.assertTrue(cache.is_file())

    def test_atomic_catalog_replacement_invalidates_cache(self):
        b.appstream_components([self.path])
        replacement = self.root / "replacement.xml"
        replacement.write_text(
            self.path.read_text().replace("Example", "Replacement")
        )
        os.replace(replacement, self.path)

        self.assertEqual(
            b.appstream_components([self.path])[0]["name"],
            "Replacement",
        )

    def test_catalog_symlink_target_change_invalidates_cache(self):
        link = self.root / "active.xml"
        link.symlink_to(self.path)

        self.assertEqual(
            b.appstream_components([link])[0]["name"],
            "Example",
        )

        replacement = self.root / "replacement.xml"
        replacement.write_text(
            self.path.read_text().replace("Example", "Replacement")
        )
        link.unlink()
        link.symlink_to(replacement)

        self.assertEqual(
            b.appstream_components([link])[0]["name"],
            "Replacement",
        )

    def test_concurrent_cache_readers_and_writers(self):
        expected = b.appstream_components([self.path])
        cache = b.appstream_cache_path(self.path)
        cache.unlink()

        workers = 8
        barrier = threading.Barrier(workers)

        def read():
            barrier.wait(timeout=10)
            return b.appstream_components([self.path])

        with concurrent.futures.ThreadPoolExecutor(
            max_workers=workers
        ) as pool:
            futures = [pool.submit(read) for _ in range(workers)]
            for future in futures:
                self.assertEqual(
                    future.result(timeout=15), expected
                )

        with patch.object(
            b, "parse_appstream_components",
            side_effect=AssertionError("Invalid concurrent cache"),
        ):
            self.assertEqual(
                b.appstream_components([self.path]), expected
            )


    def test_independent_backend_processes_share_cache(self):
        expected = b.appstream_components([self.path])
        cache = b.appstream_cache_path(self.path)
        cache.unlink()

        script = """
import importlib.util
import json
import sys
from pathlib import Path

spec = importlib.util.spec_from_file_location("backend", sys.argv[1])
backend = importlib.util.module_from_spec(spec)
spec.loader.exec_module(backend)
print(json.dumps(backend.appstream_components([Path(sys.argv[2])])))
"""

        def read():
            result = subprocess.run(
                [
                    sys.executable, "-c", script,
                    str(Path(b.__file__).resolve()),
                    str(self.path),
                ],
                capture_output=True,
                text=True,
                check=True,
                timeout=20,
            )
            return json.loads(result.stdout)

        with concurrent.futures.ThreadPoolExecutor(
            max_workers=8
        ) as pool:
            futures = [pool.submit(read) for _ in range(8)]
            for future in futures:
                self.assertEqual(
                    future.result(timeout=25), expected
                )

        with patch.object(
            b, "parse_appstream_components",
            side_effect=AssertionError("Invalid shared cache"),
        ):
            self.assertEqual(
                b.appstream_components([self.path]), expected
            )



    def make_cache_record(self, key, size, age=0):
        directory = b.cache_home() / "appstream"
        directory.mkdir(parents=True, exist_ok=True)
        path = directory / (key * 64 + ".json")
        path.write_bytes(b"x" * size)
        timestamp = time.time() - age
        os.utime(path, (timestamp, timestamp))
        return path

    def test_aggregate_limit_evicts_oldest_records(self):
        oldest = self.make_cache_record("a", 100, 300)
        middle = self.make_cache_record("b", 100, 200)
        newest = self.make_cache_record("c", 100, 100)

        with patch.object(b, "APPSTREAM_CACHE_TOTAL_BYTES", 200):
            b.prune_appstream_cache(oldest.parent)

        self.assertFalse(oldest.exists())
        self.assertTrue(middle.exists())
        self.assertTrue(newest.exists())

    def test_expired_records_are_removed_below_budget(self):
        expired = self.make_cache_record(
            "a", 100, b.APPSTREAM_CACHE_MAX_AGE + 60
        )
        fresh = self.make_cache_record("b", 100)

        b.prune_appstream_cache(expired.parent)

        self.assertFalse(expired.exists())
        self.assertTrue(fresh.exists())

    def test_cache_hit_refreshes_eviction_priority(self):
        expected = b.appstream_components([self.path])
        cache = b.appstream_cache_path(self.path)
        timestamp = time.time() - 3600
        os.utime(cache, (timestamp, timestamp))

        with patch.object(
            b, "parse_appstream_components",
            side_effect=AssertionError("Unexpected reparse"),
        ):
            self.assertEqual(
                b.appstream_components([self.path]), expected
            )

        self.assertGreater(cache.stat().st_mtime, timestamp)

    def test_cleanup_preserves_unrelated_files_and_symlinks(self):
        record = self.make_cache_record("a", 100, 300)
        directory = record.parent

        unrelated = directory / "unrelated.json"
        unrelated.write_text("preserve")

        target = self.root / "external.json"
        target.write_text("untouched")

        link = directory / ("b" * 64 + ".json")
        link.symlink_to(target)

        subdirectory = directory / ("c" * 64 + ".json")
        subdirectory.mkdir()

        with patch.object(b, "APPSTREAM_CACHE_TOTAL_BYTES", 0):
            b.prune_appstream_cache(directory)

        self.assertFalse(record.exists())
        self.assertEqual(unrelated.read_text(), "preserve")
        self.assertTrue(link.is_symlink())
        self.assertEqual(target.read_text(), "untouched")
        self.assertTrue(subdirectory.is_dir())

    def test_cleanup_failure_is_nonfatal(self):
        record = self.make_cache_record("a", 100)

        with (
            patch.object(b, "APPSTREAM_CACHE_TOTAL_BYTES", 0),
            patch.object(Path, "unlink", side_effect=PermissionError),
        ):
            b.prune_appstream_cache(record.parent)

        self.assertTrue(record.exists())

    def test_evicted_metadata_is_regenerated(self):
        expected = b.appstream_components([self.path])
        cache = b.appstream_cache_path(self.path)

        with patch.object(b, "APPSTREAM_CACHE_TOTAL_BYTES", 0):
            b.prune_appstream_cache(cache.parent)

        self.assertFalse(cache.exists())
        self.assertEqual(
            b.appstream_components([self.path]), expected
        )
        self.assertTrue(cache.exists())


if __name__ == "__main__":
    unittest.main()
