"""Konfigurasi default Spotidown."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Final

DEFAULT_BITRATE: Final[int] = 320
DEFAULT_FORMATS: Final[tuple[str, ...]] = ("mp3", "opus")
DEFAULT_OUTPUT_DIR: Final[str] = "downloads"
DEFAULT_THREADS: Final[int] = 4
DEFAULT_LOG_LEVEL: Final[str] = "INFO"

# Nilai bitrate yang diterima oleh spotDL untuk opsi --bitrate.
ALLOWED_BITRATES: Final[tuple[int, ...]] = (
    8,
    16,
    24,
    32,
    40,
    48,
    64,
    80,
    96,
    112,
    128,
    160,
    192,
    224,
    256,
    320,
)

OUTPUT_TEMPLATE: Final[str] = "{artist} - {title}.{output-ext}"


@dataclass(frozen=True)
class SpotidownConfig:
    """Konfigurasi runtime untuk proses download Spotidown.

    Args:
        bitrate: Target bitrate MP3 atau Opus dalam kbps.
        formats: Format output yang akan dibuat, misalnya ``mp3`` dan ``opus``.
        output_dir: Folder hasil download.
        threads: Jumlah proses download paralel.
        log_level: Level logging yang diteruskan ke spotDL.
        ffmpeg_path: Path executable FFmpeg; memakai pencarian otomatis bila kosong.
        download_ffmpeg: Izinkan pengunduhan FFmpeg otomatis bila belum tersedia.
        verbose: Tampilkan seluruh output mentah spotDL.
        quiet: Sembunyikan progress dan header, hanya tampilkan hasil akhir.
    """

    bitrate: int = DEFAULT_BITRATE
    formats: tuple[str, ...] = DEFAULT_FORMATS
    output_dir: str = DEFAULT_OUTPUT_DIR
    threads: int = DEFAULT_THREADS
    log_level: str = DEFAULT_LOG_LEVEL
    ffmpeg_path: str = ""
    download_ffmpeg: bool = False
    verbose: bool = False
    quiet: bool = False

    def validate(self) -> None:
        """Memvalidasi nilai konfigurasi.

        Raises:
            ValueError: Jika ada nilai konfigurasi yang tidak didukung.
        """

        if self.bitrate not in ALLOWED_BITRATES:
            allowed = ", ".join(str(value) for value in ALLOWED_BITRATES)
            raise ValueError(
                f"Bitrate {self.bitrate} kbps tidak didukung. Pilih salah satu: {allowed}."
            )
        if not self.formats:
            raise ValueError("Minimal satu format output harus dipilih.")
        unknown = [fmt for fmt in self.formats if fmt not in {"mp3", "opus"}]
        if unknown:
            raise ValueError(f"Format tidak didukung: {', '.join(unknown)}.")
        if self.threads < 1:
            raise ValueError("Jumlah thread minimal 1.")
        if self.verbose and self.quiet:
            raise ValueError("Opsi --verbose dan --quiet tidak dapat dipakai bersamaan.")