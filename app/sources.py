"""Ekspansi sumber URL Spotidown dari argumen dan file teks."""

from __future__ import annotations

from pathlib import Path
from typing import Sequence


class SourceError(ValueError):
    """Error ketika daftar sumber tidak valid atau file tidak ditemukan."""


def read_source_file(path: Path) -> list[str]:
    """Membaca daftar URL dari file teks.

    Baris kosong dan baris yang diawali ``#`` diabaikan. Komentar di akhir
    baris juga dibuang.

    Args:
        path: Path file teks berisi URL, satu per baris.

    Returns:
        Daftar URL sesuai urutan kemunculan.

    Raises:
        SourceError: Jika file tidak dapat dibaca.
    """

    try:
        try:
            content = path.read_text(encoding="utf-8-sig")
        except UnicodeDecodeError:
            content = path.read_text(encoding="latin-1")
    except OSError as error:
        raise SourceError(f"Gagal membaca file {path}: {error}") from error

    entries: list[str] = []
    for raw_line in content.splitlines():
        line = raw_line.split("#", 1)[0].strip()
        if line:
            entries.append(line)
    return entries


def expand_sources(sources: Sequence[str]) -> list[str]:
    """Mengubah argumen CLI menjadi daftar URL unik.

    Setiap item boleh berupa URL Spotify langsung atau path file ``.txt`` yang
    berisi satu URL per baris. Duplikat dibuang dengan mempertahankan urutan
    kemunculan pertama.

    Args:
        sources: Argumen posisi dari CLI.

    Returns:
        Daftar URL unik sesuai urutan.

    Raises:
        SourceError: Jika file daftar URL disebutkan tetapi tidak ditemukan.
    """

    expanded: list[str] = []
    for source in sources:
        item = source.strip()
        if not item:
            continue

        path = Path(item)
        if path.is_file():
            expanded.extend(read_source_file(path))
        elif _looks_like_text_file(item):
            raise SourceError(f"File daftar URL tidak ditemukan: {item}")
        else:
            expanded.append(item)

    return deduplicate(expanded)


def deduplicate(items: Sequence[str]) -> list[str]:
    """Membuang duplikat dari daftar tanpa mengubah urutan.

    Args:
        items: Daftar string.

    Returns:
        Daftar unik sesuai urutan kemunculan pertama.
    """

    seen: set[str] = set()
    unique: list[str] = []
    for item in items:
        if item in seen:
            continue
        seen.add(item)
        unique.append(item)
    return unique


def _looks_like_text_file(item: str) -> bool:
    """Menebak apakah item adalah path file teks, bukan URL.

    Args:
        item: Nilai argumen.

    Returns:
        ``True`` bila item berakhiran ``.txt`` dan bukan URL.
    """

    lowered = item.lower()
    if lowered.startswith(("http://", "https://", "spotify:")):
        return False
    return lowered.endswith(".txt")