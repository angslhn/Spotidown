"""Pemantau progress ringkas untuk output spotDL."""

from __future__ import annotations

import re
from dataclasses import dataclass, field

TRACK_STATUS_RE = re.compile(r"^(?P<name>.+): (?P<status>[^:]+?)\s*$")
COMPLETE_RE = re.compile(r"^(?P<done>\d+)/(?P<total>\d+) complete\s*$")
DOWNLOADED_RE = re.compile(r'^Downloaded "(?P<name>.+?)": (?P<url>\S+)\s*$')
ERROR_RE = re.compile(r"^(?P<type>[A-Za-z_][A-Za-z0-9_.]*(?:Error|Exception)): (?P<msg>.*)$")
QUERY_RE = re.compile(r"^Processing query: (?P<query>.+?)\s*$")
SKIPPED_RE = re.compile(r"^Skipping (?P<name>.+?) \(.*\)\s*$")

STATUS_LABELS = {
    "Searching for song": "mencari sumber",
    "Getting audio meta": "mengambil metadata audio",
    "Downloading": "mengunduh",
    "Converting": "mengonversi",
    "Embedding metadata": "menulis metadata",
    "Done": "selesai",
    "Skipped": "dilewati",
}


@dataclass
class ProgressSnapshot:
    """Ringkasan progress satu proses spotDL.

    Attributes:
        total: Jumlah track yang dikenali spotDL, bila diketahui.
        completed: Jumlah track yang sudah selesai.
        current: Nama track yang sedang diproses.
        status: Status terakhir track aktif.
        downloaded: Daftar nama track yang berhasil diunduh.
        errors: Daftar pesan error yang terlihat.
    """

    total: int | None = None
    completed: int = 0
    current: str | None = None
    status: str = ""
    downloaded: list[str] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)

    def percent(self) -> int | None:
        """Menghitung persentase penyelesaian kasar.

        Returns:
            Persentase 0-100, atau ``None`` bila total belum diketahui.
        """

        if not self.total:
            return None
        value = int(self.completed / self.total * 100)
        return max(0, min(100, value))


def format_status_line(snapshot: ProgressSnapshot, label: str) -> str:
    """Membuat satu baris progress yang ringkas.

    Args:
        snapshot: Ringkasan progress saat ini.
        label: Label format, misalnya ``mp3``.

    Returns:
        Baris progress yang siap dicetak.
    """

    parts = [f"[{label}]"]
    percent = snapshot.percent()
    if percent is not None:
        parts.append(f"{snapshot.completed}/{snapshot.total} ({percent}%)")
    elif snapshot.completed:
        parts.append(f"{snapshot.completed} selesai")

    if snapshot.current:
        status = STATUS_LABELS.get(snapshot.status, snapshot.status)
        if status:
            parts.append(f"{snapshot.current} - {status}")
        else:
            parts.append(snapshot.current)
    elif snapshot.total and snapshot.completed >= snapshot.total:
        parts.append("selesai")
    elif snapshot.total and snapshot.completed == 0:
        parts.append("menyiapkan")

    return " | ".join(parts)


def has_progress(snapshot: ProgressSnapshot) -> bool:
    """Menentukan apakah snapshot sudah punya informasi untuk ditampilkan.

    Args:
        snapshot: Ringkasan progress.

    Returns:
        ``True`` bila ada total, track aktif, atau track yang selesai.
    """

    return bool(
        snapshot.total is not None
        or snapshot.current
        or snapshot.completed
        or snapshot.downloaded
    )


class SpotdlProgressParser:
    """Mengurai baris output spotDL menjadi :class:`ProgressSnapshot`.

    Parser ini bersifat murni: tidak mencetak apa pun dan tidak menyentuh
    proses eksternal, sehingga mudah diuji.
    """

    def __init__(self) -> None:
        """Inisialisasi parser dengan snapshot kosong."""

        self.snapshot = ProgressSnapshot()
        self.queries: list[str] = []

    def feed(self, line: str) -> ProgressSnapshot:
        """Memproses satu baris output spotDL.

        Args:
            line: Baris output mentah dari spotDL.

        Returns:
            Snapshot terbaru setelah baris diproses.
        """

        text = line.strip()
        if not text:
            return self.snapshot

        query_match = QUERY_RE.match(text)
        if query_match:
            self.queries.append(query_match.group("query"))
            return self.snapshot

        complete_match = COMPLETE_RE.match(text)
        if complete_match:
            self.snapshot.completed = int(complete_match.group("done"))
            self.snapshot.total = int(complete_match.group("total"))
            return self.snapshot

        downloaded_match = DOWNLOADED_RE.match(text)
        if downloaded_match:
            self.snapshot.downloaded.append(downloaded_match.group("name"))
            self.snapshot.current = None
            self.snapshot.status = ""
            return self.snapshot

        skipped_match = SKIPPED_RE.match(text)
        if skipped_match:
            self.snapshot.current = skipped_match.group("name")
            self.snapshot.status = "Skipped"
            return self.snapshot

        error_match = ERROR_RE.match(text)
        if error_match:
            self.snapshot.errors.append(text)
            self.snapshot.current = None
            self.snapshot.status = ""
            return self.snapshot

        track_match = TRACK_STATUS_RE.match(text)
        if track_match:
            name = track_match.group("name").strip()
            status = track_match.group("status").strip()
            if name and status:
                self.snapshot.current = name
                self.snapshot.status = status
                if status == "Done":
                    self.snapshot.completed = max(self.snapshot.completed, 0)
            return self.snapshot

        return self.snapshot

    def finish(self) -> ProgressSnapshot:
        """Menyelesaikan parsing dan menyelaraskan hitungan akhir.

        Returns:
            Snapshot final dengan status track aktif dibersihkan.
        """

        if self.snapshot.total is None and self.snapshot.downloaded:
            self.snapshot.total = len(self.snapshot.downloaded)
        if (
            self.snapshot.total is not None
            and self.snapshot.completed == 0
            and self.snapshot.downloaded
        ):
            self.snapshot.completed = len(self.snapshot.downloaded)
        self.snapshot.current = None
        self.snapshot.status = ""
        return self.snapshot