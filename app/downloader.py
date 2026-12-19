"""Downloader Spotidown berbasis spotDL dan FFmpeg."""

from __future__ import annotations

import subprocess
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Sequence

from app.config import OUTPUT_TEMPLATE, SpotidownConfig
from app.progress import SpotdlProgressParser, format_status_line, has_progress
from app.sources import expand_sources

AUDIO_EXTENSIONS = (".mp3", ".opus")


class DownloadError(RuntimeError):
    """Error yang muncul ketika proses download atau konversi gagal."""

    def __init__(self, message: str, files: Sequence[Path] = ()) -> None:
        """Inisialisasi error dengan daftar file yang sempat dibuat.

        Args:
            message: Pesan error yang bisa ditampilkan ke pengguna.
            files: File audio yang berhasil dibuat sebelum error terjadi.
        """

        super().__init__(message)
        self.files = list(files)


@dataclass
class DownloadResult:
    """Hasil akhir proses download.

    Attributes:
        files: File audio yang dibuat atau diperbarui.
        errors: Daftar pesan error per format, kosong bila semua sukses.
        downloaded: Nama track yang dilaporkan berhasil oleh spotDL.
    """

    files: list[Path] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)
    downloaded: list[str] = field(default_factory=list)


class SpotifyDownloader:
    """Menjalankan download Spotify melalui spotDL dan FFmpeg.

    spotDL memakai Spotify sebagai sumber metadata, lalu mencari sumber audio
    dari provider publik yang didukung. FFmpeg melakukan encoding ke MP3 atau
    Opus sesuai konfigurasi. Karena spotDL hanya menerima satu format per
    proses, Spotidown menjalankan spotDL sekali untuk setiap format yang
    diminta.
    """

    def __init__(self, config: SpotidownConfig) -> None:
        """Inisialisasi downloader dengan konfigurasi Spotidown.

        Args:
            config: Konfigurasi format, bitrate, folder keluaran, dan FFmpeg.
        """

        config.validate()
        self.config = config

    def download(self, sources: Sequence[str]) -> DownloadResult:
        """Download satu atau beberapa sumber Spotify.

        Args:
            sources: URL Spotify atau path file ``.txt`` berisi daftar URL.

        Returns:
            Hasil download berisi file yang dibuat dan error per format.

        Raises:
            DownloadError: Jika dependency tidak tersedia atau semua format gagal.
        """

        urls = expand_sources(sources)
        if not urls:
            raise DownloadError("Minimal satu URL Spotify harus diberikan.")

        self._validate_dependencies()
        output_dir = Path(self.config.output_dir).resolve()
        output_dir.mkdir(parents=True, exist_ok=True)

        result = DownloadResult()

        for output_format in self.config.formats:
            before = self._snapshot_files(output_dir, output_format)
            command = self._build_spotdl_command(urls, output_dir, output_format)
            returncode, output_lines, downloaded = self._run_command(
                command, output_format
            )
            produced = self._changed_files(output_dir, before, output_format)

            if returncode != 0:
                result.errors.append(
                    f"Format {output_format} gagal (exit code {returncode})."
                )
            elif not produced:
                detail = self._extract_error(output_lines)
                message = f"Format {output_format} tidak menghasilkan file."
                if detail:
                    message = f"{message} {detail}"
                result.errors.append(message)
            else:
                result.files.extend(produced)
                result.downloaded.extend(downloaded)

        result.files = sorted(set(result.files))
        if result.errors and not result.files:
            raise DownloadError(" ".join(result.errors))
        return result

    def _validate_dependencies(self) -> None:
        """Memastikan spotDL dan FFmpeg tersedia.

        Raises:
            DownloadError: Jika spotDL atau FFmpeg tidak dapat ditemukan.
        """

        try:
            from spotdl.utils.ffmpeg import download_ffmpeg, is_ffmpeg_installed
        except ImportError as error:
            raise DownloadError(
                "Dependency spotDL belum tersedia. Instal dengan "
                "`python -m pip install -r requirements.txt`."
            ) from error

        ffmpeg = self.config.ffmpeg_path or "ffmpeg"
        if is_ffmpeg_installed(ffmpeg):
            return

        if self.config.download_ffmpeg and not self.config.ffmpeg_path:
            try:
                path = download_ffmpeg()
            except Exception as error:  # pragma: no cover - tergantung jaringan
                raise DownloadError(f"Gagal mengunduh FFmpeg otomatis: {error}") from error
            print(f"FFmpeg diunduh ke {path}")
            return

        raise DownloadError(
            "FFmpeg tidak ditemukan. Jalankan `python -m spotdl --download-ffmpeg`, "
            "instal FFmpeg dan pastikan ada di PATH, atau berikan path lewat "
            "opsi --ffmpeg."
        )

    def _build_spotdl_command(
        self,
        urls: Sequence[str],
        output_dir: Path,
        output_format: str,
    ) -> list[str]:
        """Menyusun command spotDL untuk satu format output.

        Args:
            urls: URL Spotify yang akan diproses.
            output_dir: Folder output absolut.
            output_format: Format target, ``mp3`` atau ``opus``.

        Returns:
            Command list yang aman untuk ``subprocess``.
        """

        command = [
            sys.executable,
            "-m",
            "spotdl",
            "download",
            *urls,
            "--format",
            output_format,
            "--bitrate",
            f"{self.config.bitrate}k",
            "--output",
            str(output_dir / OUTPUT_TEMPLATE),
            "--overwrite",
            "force",
            "--threads",
            str(self.config.threads),
            "--simple-tui",
            "--log-level",
            self.config.log_level,
        ]

        if self.config.ffmpeg_path:
            command.extend(["--ffmpeg", self.config.ffmpeg_path])

        return command

    def _run_command(
        self, command: Sequence[str], output_format: str
    ) -> tuple[int, list[str], list[str]]:
        """Menjalankan command spotDL sambil menampilkan progresnya.

        Args:
            command: Command yang akan dijalankan.
            output_format: Nama format untuk header log.

        Returns:
            Pasangan exit code, daftar baris output, dan daftar track yang
            berhasil diunduh.
        """

        if not self.config.quiet:
            print(f"[Spotidown] Memproses format {output_format} ...", flush=True)

        process = subprocess.Popen(
            list(command),
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            encoding="utf-8",
            errors="replace",
            bufsize=1,
        )

        lines: list[str] = []
        parser = SpotdlProgressParser()
        last_progress = ""

        assert process.stdout is not None
        for line in process.stdout:
            stripped = line.rstrip()
            lines.append(stripped)

            if self.config.verbose:
                print(stripped, flush=True)
                parser.feed(stripped)
                continue

            parser.feed(stripped)
            if not has_progress(parser.snapshot):
                continue

            progress_line = format_status_line(parser.snapshot, output_format)
            if progress_line and progress_line != last_progress:
                last_progress = progress_line
                if not self.config.quiet:
                    print(progress_line, flush=True)

        process.stdout.close()
        returncode = process.wait()
        final = parser.finish()
        if not self.config.quiet and has_progress(final):
            final_line = format_status_line(final, output_format)
            if final_line != last_progress:
                print(final_line, flush=True)
        return returncode, lines, final.downloaded

    @staticmethod
    def _extract_error(lines: Sequence[str]) -> str:
        """Mengambil pesan error penting dari output spotDL.

        Args:
            lines: Baris output spotDL.

        Returns:
            Ringkasan pesan error, atau string kosong bila tidak ditemukan.
        """

        for line in reversed(lines):
            lowered = line.lower()
            if "error" in lowered or "require deno" in lowered:
                return line.strip()
        return ""

    def _snapshot_files(
        self, output_dir: Path, output_format: str
    ) -> dict[Path, tuple[int, int]]:
        """Mencatat kondisi file audio dengan ekstensi tertentu.

        Args:
            output_dir: Folder output.
            output_format: Format yang dipantau, ``mp3`` atau ``opus``.

        Returns:
            Mapping path ke pasangan (mtime_ns, ukuran file).
        """

        snapshot: dict[Path, tuple[int, int]] = {}
        for path in output_dir.rglob(f"*.{output_format}"):
            try:
                stat = path.stat()
            except OSError:
                continue
            snapshot[path] = (stat.st_mtime_ns, stat.st_size)
        return snapshot

    @staticmethod
    def _changed_files(
        output_dir: Path,
        before: dict[Path, tuple[int, int]],
        output_format: str,
    ) -> list[Path]:
        """Mengumpulkan file audio yang baru atau berubah.

        Args:
            output_dir: Folder output.
            before: Snapshot kondisi sebelum download.
            output_format: Format yang dipantau.

        Returns:
            Daftar path file yang dibuat atau diperbarui.
        """

        changed: list[Path] = []
        for path in output_dir.rglob(f"*.{output_format}"):
            try:
                stat = path.stat()
            except OSError:
                continue
            current = (stat.st_mtime_ns, stat.st_size)
            if before.get(path) != current:
                changed.append(path)
        return sorted(changed)