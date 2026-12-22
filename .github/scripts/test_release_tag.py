import unittest
from unittest.mock import Mock

from release_tag import prepare, release_tag


class Releases(unittest.TestCase):
    source = "ARG GO_VERSION=1.27.5\nARG TONGSUO_COMMIT=" + "a" * 40
    tag = "1.27.5-aaaaaaa"
    main = "refs/heads/main"

    def setUp(self):
        self.git = Mock(return_value="")

    def resolve(self, ref=main, published=False):
        return prepare(ref, "abc", self.source, self.git, lambda tag: published)

    def test_main_creates_tag(self):
        self.assertEqual(self.resolve(), self.tag)
        self.git.assert_called_with("push", "origin", "abc:refs/tags/" + self.tag)

    def test_skip_published(self):
        self.assertEqual(self.resolve(published=True), "")
        self.git.assert_not_called()

    def test_existing_tag(self):
        self.git.return_value = "def refs/tags/" + self.tag
        self.assertEqual(self.resolve(), "")
        self.git.return_value = "abc refs/tags/" + self.tag
        self.assertEqual(self.resolve(), self.tag)
        self.assertEqual(self.git.call_count, 2)

    def test_manual_tag(self):
        self.assertEqual(self.resolve("refs/tags/" + self.tag), self.tag)
        with self.assertRaises(ValueError):
            self.resolve("refs/tags/1.27.4-aaaaaaa")
        self.git.assert_not_called()

    def test_invalid_pin(self):
        with self.assertRaises(ValueError):
            release_tag(self.source[:-1])
