"""Unit test untuk parser progress spotDL."""

from __future__ import annotations

import unittest

from app.progress import (
    ProgressSnapshot,
    SpotdlProgressParser,
    format_status_line,
    has_progress,
)

SAMPLE_SINGLE = [
    "Processing query: https://open.spotify.com/track/aaa",
    "Alan Walker - Fade: Searching for song",
    "Alan Walker - Fade: Getting audio meta",
    "Alan Walker - Fade: Downloading",
    "Alan Walker - Fade: Embedding metadata",
    "Alan Walker - Fade: Done",
    "1/1 complete",
    'Downloaded "Alan Walker - Fade": https://www.youtube.com/watch?v=abc',
]

SAMPLE_MULTI = [
    "Processing query: https://open.spotify.com/playlist/xyz",
    "Song A: Searching for song",
    "Song A: Downloading",
    "Song B: Searching for song",
    "1/2 complete",
    "Song B: Downloading",
    "Song A: Done",
    "2/2 complete",
    'Downloaded "Song A": https://example.com/a',
    'Downloaded "Song B": https://example.com/b',
]


class ProgressParserTests(unittest.TestCase):
    """Menguji penguraian baris output spotDL."""

    def test_single_track_flow(self) -> None:
        parser = SpotdlProgressParser()
        for line in SAMPLE_SINGLE:
            parser.feed(line)

        snapshot = parser.finish()
        self.assertEqual(snapshot.downloaded, ["Alan Walker - Fade"])
        self.assertEqual(snapshot.total, 1)
        self.assertEqual(snapshot.completed, 1)
        self.assertEqual(snapshot.percent(), 100)
        self.assertEqual(snapshot.errors, [])
        self.assertEqual(parser.queries, ["https://open.spotify.com/track/aaa"])

    def test_multi_track_flow(self) -> None:
        parser = SpotdlProgressParser()
        for line in SAMPLE_MULTI:
            parser.feed(line)

        snapshot = parser.finish()
        self.assertEqual(snapshot.total, 2)
        self.assertEqual(snapshot.completed, 2)
        self.assertEqual(snapshot.percent(), 100)
        self.assertEqual(snapshot.downloaded, ["Song A", "Song B"])

    def test_tracks_current_status_before_completion(self) -> None:
        parser = SpotdlProgressParser()
        parser.feed("Song A: Searching for song")
        self.assertEqual(parser.snapshot.current, "Song A")
        self.assertEqual(parser.snapshot.status, "Searching for song")

        parser.feed("Song A: Downloading")
        self.assertEqual(parser.snapshot.status, "Downloading")

    def test_error_line_is_captured(self) -> None:
        parser = SpotdlProgressParser()
        parser.feed("AudioProviderError: YT-DLP download error - https://x")
        self.assertEqual(
            parser.snapshot.errors,
            ["AudioProviderError: YT-DLP download error - https://x"],
        )
        self.assertIsNone(parser.snapshot.current)

    def test_skipped_line_sets_status(self) -> None:
        parser = SpotdlProgressParser()
        parser.feed("Skipping Song A (file already exists) ")
        self.assertEqual(parser.snapshot.current, "Song A")
        self.assertEqual(parser.snapshot.status, "Skipped")

    def test_blank_and_noise_lines_are_ignored(self) -> None:
        parser = SpotdlProgressParser()
        parser.feed("")
        parser.feed("   ")
        parser.feed("Some random warning without colon pattern")
        self.assertIsNone(parser.snapshot.current)
        self.assertIsNone(parser.snapshot.total)

    def test_finish_backfills_totals_from_downloads(self) -> None:
        parser = SpotdlProgressParser()
        parser.feed('Downloaded "Song A": https://example.com/a')
        parser.feed('Downloaded "Song B": https://example.com/b')
        snapshot = parser.finish()
        self.assertEqual(snapshot.total, 2)
        self.assertEqual(snapshot.completed, 2)

    def test_status_with_colon_in_name(self) -> None:
        parser = SpotdlProgressParser()
        parser.feed("Artist: The Song: Downloading")
        self.assertEqual(parser.snapshot.current, "Artist: The Song")
        self.assertEqual(parser.snapshot.status, "Downloading")


class FormatStatusLineTests(unittest.TestCase):
    """Menguji pembentukan baris progress ringkas."""

    def test_initial_snapshot_is_not_progress(self) -> None:
        self.assertFalse(has_progress(ProgressSnapshot()))

    def test_with_total_and_current(self) -> None:
        snapshot = ProgressSnapshot(
            total=10, completed=3, current="Song A", status="Downloading"
        )
        line = format_status_line(snapshot, "mp3")
        self.assertEqual(line, "[mp3] | 3/10 (30%) | Song A - mengunduh")

    def test_completed_snapshot_shows_done(self) -> None:
        snapshot = ProgressSnapshot(total=2, completed=2)
        self.assertEqual(format_status_line(snapshot, "opus"), "[opus] | 2/2 (100%) | selesai")

    def test_total_without_completion_shows_preparing(self) -> None:
        snapshot = ProgressSnapshot(total=5, completed=0)
        self.assertEqual(format_status_line(snapshot, "mp3"), "[mp3] | 0/5 (0%) | menyiapkan")

    def test_unknown_total_shows_completed_count(self) -> None:
        snapshot = ProgressSnapshot(completed=2)
        self.assertEqual(format_status_line(snapshot, "mp3"), "[mp3] | 2 selesai")

    def test_unknown_status_passed_through(self) -> None:
        snapshot = ProgressSnapshot(total=1, completed=0, current="A", status="Weird")
        self.assertEqual(
            format_status_line(snapshot, "mp3"), "[mp3] | 0/1 (0%) | A - Weird"
        )

    def test_has_progress_for_current_track_only(self) -> None:
        self.assertTrue(has_progress(ProgressSnapshot(current="Song A")))


if __name__ == "__main__":
    unittest.main()