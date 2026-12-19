# Changelog

Semua perubahan penting pada proyek ini dicatat di berkas ini.

## [1.0.0] - 2026-12-19

### Ditambahkan

- CLI Python `spotidown` untuk mengunduh audio dari tautan Spotify.
- Dukungan output MP3 320 kbps dan Opus, termasuk mode `both`.
- Dukungan playlist, album, artist, dan banyak URL sekaligus.
- File daftar URL `.txt` (satu URL per baris, komentar `#` diabaikan,
  duplikat dibuang otomatis).
- Progress ringkas per track, termasuk hitungan `n/total` untuk playlist.
- Opsi `--verbose` untuk log mentah spotDL dan `--quiet` untuk ringkasan saja.
- Validasi bitrate, format, dan jumlah thread.
- Deteksi file hasil download berdasarkan perubahan file nyata, bukan hanya
  exit code spotDL.
- Opsi `--download-ffmpeg` untuk mengunduh FFmpeg otomatis.
- Unit test untuk parser CLI, validasi konfigurasi, penyusunan command,
  deteksi file, ekspansi sumber, dan parser progress.
- Dokumentasi instalasi, kebutuhan FFmpeg/Deno, dan catatan kualitas pada
  `README.md`.