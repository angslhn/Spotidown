"""Unit test untuk ekspansi sumber URL."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from app.sources import SourceError, deduplicate, expand_sources, read_source_file


class ReadSourceFileTests(unittest.TestCase):
    """Menguji pembacaan file daftar URL."""

    def test_ignores_blank_lines_and_comments(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "urls.txt"
            path.write_text(
                "# komentar penuh\n"
                "https://open.spotify.com/track/aaa\n"
                "\n"
                "   https://open.spotify.com/track/bbb   # komentar akhir\n",
                encoding="utf-8",
            )
            self.assertEqual(
                read_source_file(path),
                [
                    "https://open.spotify.com/track/aaa",
                    "https://open.spotify.com/track/bbb",
                ],
            )

    def test_reads_utf8_with_bom(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "urls.txt"
            path.write_bytes(
                "\ufeffhttps://open.spotify.com/track/aaa\n".encode("utf-8")
            )
            self.assertEqual(
                read_source_file(path), ["https://open.spotify.com/track/aaa"]
            )

    def test_falls_back_to_latin1(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "urls.txt"
            path.write_bytes(b"https://open.spotify.com/track/aaa\n# caf\xe9\n")
            self.assertEqual(
                read_source_file(path), ["https://open.spotify.com/track/aaa"]
            )

    def test_empty_file_returns_empty_list(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "urls.txt"
            path.write_text("\n# hanya komentar\n", encoding="utf-8")
            self.assertEqual(read_source_file(path), [])


class ExpandSourcesTests(unittest.TestCase):
    """Menguji perluasan argumen CLI menjadi daftar URL."""

    def test_plain_urls_pass_through(self) -> None:
        urls = ["https://open.spotify.com/track/aaa"]
        self.assertEqual(expand_sources(urls), urls)

    def test_mixes_urls_and_files_in_order(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "urls.txt"
            path.write_text(
                "https://open.spotify.com/track/bbb\n"
                "https://open.spotify.com/track/ccc\n",
                encoding="utf-8",
            )
            result = expand_sources(
                [
                    "https://open.spotify.com/track/aaa",
                    str(path),
                    "https://open.spotify.com/track/ddd",
                ]
            )
            self.assertEqual(
                result,
                [
                    "https://open.spotify.com/track/aaa",
                    "https://open.spotify.com/track/bbb",
                    "https://open.spotify.com/track/ccc",
                    "https://open.spotify.com/track/ddd",
                ],
            )

    def test_removes_duplicates_keeping_order(self) -> None:
        result = expand_sources(
            [
                "https://open.spotify.com/track/aaa",
                "https://open.spotify.com/track/bbb",
                "https://open.spotify.com/track/aaa",
            ]
        )
        self.assertEqual(
            result,
            [
                "https://open.spotify.com/track/aaa",
                "https://open.spotify.com/track/bbb",
            ],
        )

    def test_missing_txt_file_raises(self) -> None:
        with self.assertRaises(SourceError):
            expand_sources(["tidak-ada-file.txt"])

    def test_blank_entries_ignored(self) -> None:
        self.assertEqual(expand_sources(["  ", "", "https://x/y"]), ["https://x/y"])

    def test_spotify_uri_treated_as_url_not_file(self) -> None:
        uri = "spotify:track:abc"
        self.assertEqual(expand_sources([uri]), [uri])


class DeduplicateTests(unittest.TestCase):
    """Menguji helper deduplikasi."""

    def test_deduplicate_preserves_order(self) -> None:
        self.assertEqual(deduplicate(["b", "a", "b", "c", "a"]), ["b", "a", "c"])

    def test_deduplicate_empty(self) -> None:
        self.assertEqual(deduplicate([]), [])


if __name__ == "__main__":
    unittest.main()