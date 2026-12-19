"""Unit test untuk Spotidown yang tidak membutuhkan jaringan."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from app.cli import build_parser, resolve_formats
from app.config import ALLOWED_BITRATES, SpotidownConfig
from app.downloader import SpotifyDownloader


class ResolveFormatsTests(unittest.TestCase):
    """Menguji pemetaan opsi --format ke daftar format."""

    def test_both_returns_mp3_and_opus(self) -> None:
        self.assertEqual(resolve_formats("both"), ("mp3", "opus"))

    def test_single_format(self) -> None:
        self.assertEqual(resolve_formats("mp3"), ("mp3",))
        self.assertEqual(resolve_formats("opus"), ("opus",))

    def test_unknown_format_raises(self) -> None:
        with self.assertRaises(ValueError):
            resolve_formats("flac")


class ConfigValidationTests(unittest.TestCase):
    """Menguji validasi konfigurasi."""

    def test_default_config_is_valid(self) -> None:
        SpotidownConfig().validate()

    def test_invalid_bitrate(self) -> None:
        with self.assertRaises(ValueError):
            SpotidownConfig(bitrate=999).validate()

    def test_all_allowed_bitrates_pass(self) -> None:
        for bitrate in ALLOWED_BITRATES:
            with self.subTest(bitrate=bitrate):
                SpotidownConfig(bitrate=bitrate).validate()

    def test_empty_formats(self) -> None:
        with self.assertRaises(ValueError):
            SpotidownConfig(formats=()).validate()

    def test_invalid_threads(self) -> None:
        with self.assertRaises(ValueError):
            SpotidownConfig(threads=0).validate()


class ParserTests(unittest.TestCase):
    """Menguji parser CLI."""

    def test_defaults(self) -> None:
        args = build_parser().parse_args(["https://open.spotify.com/track/abc"])
        self.assertEqual(args.formats, "both")
        self.assertEqual(args.bitrate, 320)
        self.assertEqual(args.output, "downloads")

    def test_multiple_urls(self) -> None:
        args = build_parser().parse_args(["url-1", "url-2"])
        self.assertEqual(args.urls, ["url-1", "url-2"])


class CommandBuilderTests(unittest.TestCase):
    """Menguji penyusunan command spotDL."""

    def setUp(self) -> None:
        self.downloader = SpotifyDownloader(SpotidownConfig())

    def test_command_uses_download_operation_and_format(self) -> None:
        command = self.downloader._build_spotdl_command(
            ["https://open.spotify.com/track/abc"], Path("out"), "opus"
        )
        self.assertIn("download", command)
        self.assertEqual(command[command.index("--format") + 1], "opus")
        self.assertEqual(command[command.index("--bitrate") + 1], "320k")
        self.assertEqual(command[command.index("--overwrite") + 1], "force")

    def test_command_includes_ffmpeg_path(self) -> None:
        downloader = SpotifyDownloader(SpotidownConfig(ffmpeg_path="/opt/ffmpeg"))
        command = downloader._build_spotdl_command(["url"], Path("out"), "mp3")
        self.assertEqual(command[command.index("--ffmpeg") + 1], "/opt/ffmpeg")


class FileDetectionTests(unittest.TestCase):
    """Menguji deteksi file baru berdasarkan snapshot."""

    def test_changed_files_detects_new_and_modified(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            existing = root / "existing.mp3"
            existing.write_bytes(b"old")
            before = SpotifyDownloader._snapshot_files(
                SpotifyDownloader(SpotidownConfig()), root, "mp3"
            )
            self.assertIn(existing, before)

            existing.write_bytes(b"new-content")
            fresh = root / "fresh.mp3"
            fresh.write_bytes(b"fresh")
            (root / "ignored.opus").write_bytes(b"opus")

            changed = SpotifyDownloader._changed_files(root, before, "mp3")
            self.assertEqual(changed, sorted([existing, fresh]))

    def test_extract_error_finds_error_line(self) -> None:
        lines = [
            "Processing query: ...",
            "Some YouTube downloads require Deno.",
            "AudioProviderError: YT-DLP download error - https://example.com",
        ]
        self.assertIn("AudioProviderError", SpotifyDownloader._extract_error(lines))

    def test_extract_error_returns_empty_when_none(self) -> None:
        self.assertEqual(SpotifyDownloader._extract_error(["ok", "done"]), "")


if __name__ == "__main__":
    unittest.main()