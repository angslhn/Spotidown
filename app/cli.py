"""Command line interface Spotidown."""

from __future__ import annotations

import argparse
import sys
from typing import Sequence

from app.config import (
    ALLOWED_BITRATES,
    DEFAULT_BITRATE,
    DEFAULT_FORMATS,
    DEFAULT_LOG_LEVEL,
    DEFAULT_OUTPUT_DIR,
    DEFAULT_THREADS,
    SpotidownConfig,
)
from app.downloader import DownloadError, SpotifyDownloader
from app.sources import SourceError


def build_parser() -> argparse.ArgumentParser:
    """Membangun parser argumen CLI Spotidown.

    Returns:
        Parser yang siap dipakai untuk mem-parse command line.
    """

    parser = argparse.ArgumentParser(
        prog="spotidown",
        description=(
            "Download audio dari tautan Spotify dalam format MP3 320 kbps "
            "dan/atau Opus."
        ),
    )
    parser.add_argument(
        "urls",
        nargs="+",
        help=(
            "Satu atau beberapa URL Spotify (track, playlist, album, atau artist), "
            "atau file .txt berisi daftar URL (satu per baris)."
        ),
    )
    parser.add_argument(
        "--format",
        dest="formats",
        choices=("mp3", "opus", "both"),
        default="both",
        help="Format output: mp3, opus, atau both (default: both).",
    )
    parser.add_argument(
        "--bitrate",
        type=int,
        default=DEFAULT_BITRATE,
        help=(
            f"Bitrate target dalam kbps (default: {DEFAULT_BITRATE}). "
            f"Pilihan: {', '.join(str(value) for value in ALLOWED_BITRATES)}."
        ),
    )
    parser.add_argument(
        "--output",
        default=DEFAULT_OUTPUT_DIR,
        help=f"Folder output (default: {DEFAULT_OUTPUT_DIR}).",
    )
    parser.add_argument(
        "--threads",
        type=int,
        default=DEFAULT_THREADS,
        help=f"Jumlah proses paralel (default: {DEFAULT_THREADS}).",
    )
    parser.add_argument(
        "--ffmpeg",
        default="",
        help="Path FFmpeg jika tidak tersedia di PATH.",
    )
    parser.add_argument(
        "--download-ffmpeg",
        action="store_true",
        help="Unduh FFmpeg otomatis ke folder spotDL bila belum tersedia.",
    )
    parser.add_argument(
        "--log-level",
        choices=("DEBUG", "INFO", "WARNING", "ERROR"),
        default=DEFAULT_LOG_LEVEL,
        help=f"Level logging (default: {DEFAULT_LOG_LEVEL}).",
    )
    output_group = parser.add_mutually_exclusive_group()
    output_group.add_argument(
        "--verbose",
        action="store_true",
        help="Tampilkan seluruh output mentah spotDL.",
    )
    output_group.add_argument(
        "--quiet",
        action="store_true",
        help="Sembunyikan progress, hanya tampilkan ringkasan hasil.",
    )
    return parser


def resolve_formats(formats: str) -> tuple[str, ...]:
    """Mengubah pilihan format CLI menjadi tuple format.

    Args:
        formats: Pilihan ``mp3``, ``opus``, atau ``both``.

    Returns:
        Tuple format output yang valid.

    Raises:
        ValueError: Jika format tidak dikenal.
    """

    if formats == "both":
        return DEFAULT_FORMATS
    if formats in {"mp3", "opus"}:
        return (formats,)
    raise ValueError(f"Format tidak dikenal: {formats}")


def main(argv: Sequence[str] | None = None) -> int:
    """Menjalankan CLI Spotidown.

    Args:
        argv: Argumen command line; memakai ``sys.argv`` bila ``None``.

    Returns:
        Exit code proses: ``0`` untuk sukses dan ``1`` untuk error.
    """

    parser = build_parser()
    args = parser.parse_args(argv)

    try:
        config = SpotidownConfig(
            bitrate=args.bitrate,
            formats=resolve_formats(args.formats),
            output_dir=args.output,
            threads=args.threads,
            log_level=args.log_level,
            ffmpeg_path=args.ffmpeg,
            download_ffmpeg=args.download_ffmpeg,
            verbose=args.verbose,
            quiet=args.quiet,
        )
        downloader = SpotifyDownloader(config)
        result = downloader.download(args.urls)
    except (DownloadError, SourceError, ValueError) as error:
        print(f"Spotidown error: {error}", file=sys.stderr)
        files = getattr(error, "files", [])
        for file in files:
            print(file)
        return 1

    print(f"Selesai. {len(result.files)} file audio tersedia di {args.output}.")
    for file in result.files:
        print(file)
    for error in result.errors:
        print(f"Peringatan: {error}", file=sys.stderr)
    return 1 if result.errors else 0


if __name__ == "__main__":
    raise SystemExit(main())