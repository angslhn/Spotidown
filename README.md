# Spotidown

Spotidown adalah CLI Python untuk mengunduh audio dari tautan Spotify dan
mengonversinya ke format MP3 320 kbps serta Opus.

## Arsitektur

Spotidown memakai `spotDL` sebagai downloader dan engine metadata. Spotify
dipakai sebagai sumber metadata, sedangkan audio diperoleh dari provider
publik yang didukung `spotDL` (default: YouTube). FFmpeg dipakai untuk proses
encoding ke MP3 atau Opus.

Karena `spotDL` hanya menerima satu format output per proses, Spotidown
menjalankan `spotDL` sekali untuk setiap format yang diminta. Pada mode `both`,
audio diunduh dua kali agar setiap format di-encode langsung oleh FFmpeg dari
sumbernya, bukan hasil transcode ganda.

```text
Spotidown
├─ app/
│  ├─ __init__.py
│  ├─ cli.py          # argumen CLI
│  ├─ config.py       # konfigurasi + validasi
│  ├─ downloader.py   # runner spotDL per format
│  ├─ progress.py     # parser progress ringkas
│  └─ sources.py      # ekspansi URL dan file .txt
├─ tests/
│  ├─ test_progress.py
│  ├─ test_sources.py
│  └─ test_spotidown.py
├─ requirements.txt
├─ pyproject.toml
└─ README.md
```

## Kebutuhan

- Python 3.11 atau lebih baru.
- FFmpeg. Jika belum ada, Spotidown dapat mengunduhnya lewat spotDL:
  `python -m spotdl --download-ffmpeg`, atau jalankan Spotidown dengan
  `--download-ffmpeg`.
- Deno. Sebagian download YouTube membutuhkan Deno:
  `python -m spotdl --download-deno`.
- Dependency Python dari `requirements.txt`.

## Instalasi

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

Siapkan FFmpeg dan Deno (sekali saja):

```powershell
python -m spotdl --download-ffmpeg
python -m spotdl --download-deno
```

Keduanya disimpan di folder `~/.spotdl` dan otomatis dipakai spotDL.

## Penggunaan

Download MP3 320 kbps dan Opus sekaligus (default):

```powershell
python -m app.cli "https://open.spotify.com/track/CONTOH_TRACK_ID"
```

Hanya MP3 320 kbps:

```powershell
python -m app.cli "https://open.spotify.com/track/CONTOH_TRACK_ID" --format mp3 --bitrate 320
```

Hanya Opus:

```powershell
python -m app.cli "https://open.spotify.com/track/CONTOH_TRACK_ID" --format opus --bitrate 320
```

Playlist, album, atau artist:

```powershell
python -m app.cli "https://open.spotify.com/playlist/CONTOH_PLAYLIST_ID"
```

Banyak URL sekaligus lewat file teks:

```powershell
python -m app.cli daftar-url.txt
```

File `.txt` berisi satu URL per baris. Baris kosong dan komentar `#`
diabaikan, termasuk komentar di akhir baris:

```text
# daftar lagu favorit
https://open.spotify.com/track/AAA   # lagu pertama
https://open.spotify.com/track/BBB
https://open.spotify.com/playlist/CCC
```

File `.txt` bisa dikombinasikan dengan URL langsung:

```powershell
python -m app.cli daftar-url.txt "https://open.spotify.com/track/DDD"
```

Menentukan folder output:

```powershell
python -m app.cli "https://open.spotify.com/track/CONTOH_TRACK_ID" --output ./downloads
```

Mengunduh FFmpeg otomatis bila belum tersedia:

```powershell
python -m app.cli "https://open.spotify.com/track/CONTOH_TRACK_ID" --download-ffmpeg
```

Memakai FFmpeg dari path tertentu:

```powershell
python -m app.cli "https://open.spotify.com/track/CONTOH_TRACK_ID" --ffmpeg "C:\tools\ffmpeg\bin\ffmpeg.exe"
```

Setelah terinstal sebagai package (`python -m pip install -e .`), CLI juga
tersedia sebagai perintah `spotidown`.

## Opsi CLI

| Opsi | Default | Keterangan |
| --- | --- | --- |
| `urls` | wajib | URL Spotify dan/atau file `.txt` berisi daftar URL. |
| `--format` | `both` | `mp3`, `opus`, atau `both`. |
| `--bitrate` | `320` | Bitrate target dalam kbps (8–320, nilai standar spotDL). |
| `--output` | `downloads` | Folder hasil download. |
| `--threads` | `4` | Jumlah proses paralel. |
| `--ffmpeg` | kosong | Path FFmpeg opsional. |
| `--download-ffmpeg` | nonaktif | Unduh FFmpeg otomatis bila belum ada. |
| `--log-level` | `INFO` | `DEBUG`, `INFO`, `WARNING`, atau `ERROR`. |
| `--verbose` | nonaktif | Tampilkan seluruh output mentah spotDL. |
| `--quiet` | nonaktif | Sembunyikan progress, hanya ringkasan akhir. |

`--verbose` dan `--quiet` tidak dapat dipakai bersamaan.

## Tampilan Progress

Secara default Spotidown menampilkan progress ringkas per track:

```text
[Spotidown] Memproses format mp3 ...
[mp3] | Alan Walker - Fade - mencari sumber
[mp3] | Alan Walker - Fade - mengunduh
[mp3] | 1/1 (100%) | Alan Walker - Fade - selesai
[mp3] | 1/1 (100%) | selesai
Selesai. 2 file audio tersedia di downloads.
```

Untuk playlist, hitungannya mengikuti total track:

```text
[mp3] | 3/50 (6%) | Artist - Song - mengunduh
```

Gunakan `--verbose` untuk melihat log mentah spotDL, atau `--quiet` bila hanya
ingin ringkasan akhir.

## Catatan Kualitas

MP3 320 kbps adalah bitrate maksimum standar MP3. Opus pada 320 kbps memiliki
bitrate kontainer sedikit di atas 320 kbps karena overhead kontainer.

Sumber audio yang diunduh spotDL umumnya berasal dari YouTube dengan bitrate
di bawah 320 kbps. Encoding ke 320 kbps membuat file berukuran besar dan
kompatibel, tetapi tidak menambah detail audio yang tidak ada di sumbernya.
Opus lebih efisien pada bitrate setara, sehingga sering menjadi pilihan lebih
baik untuk ukuran file.

## Perilaku File

Pola nama file:

```text
{artist} - {title}.{output-ext}
```

File dengan nama sama akan ditimpa karena Spotidown memakai kebijakan
`--overwrite force` dari spotDL.

## Pengujian

```powershell
python -m unittest discover -s tests -v
```
