import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from update_go import candidate, ready, update


class GoUpdates(unittest.TestCase):
    releases = [{"version": "go" + v, "stable": True}
                for v in ("1.28.1", "1.27.10", "1.27.9", "1.27.11rc1")]
    images = [{"architecture": arch, "status": "active", "os": "linux"}
              for arch in ("amd64", "arm64")]

    def test_patch_only(self):
        self.assertEqual(candidate("1.27.8", self.releases), "1.27.10")
        self.assertIsNone(candidate("1.27.10", self.releases))
        self.assertIsNone(candidate("1.27.12", self.releases))
        with self.assertRaises(ValueError):
            candidate("1.25.1", self.releases)

    def test_platforms(self):
        self.assertFalse(ready({"images": self.images[:1]}))
        self.assertTrue(ready({"images": self.images}))

    def test_update_once(self):
        def get(url):
            return self.releases if "go.dev" in url else {"images": self.images}

        with TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "Dockerfile").write_text("ARG GO_VERSION=1.27.8\n")
            for name in ("README.md", "README.zh-CN.md"):
                (root / name).write_text("golang:1.27.8-bookworm 1.27.8-abcdef0 1.27.80")
            self.assertEqual(update(root, get), "1.27.10")
            self.assertIsNone(update(root, get))
            for name in ("README.md", "README.zh-CN.md"):
                self.assertEqual((root / name).read_text(),
                                 "golang:1.27.10-bookworm 1.27.10-abcdef0 1.27.80")
