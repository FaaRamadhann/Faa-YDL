# FaaDL — Faa YTDownloader

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Android](https://img.shields.io/badge/Android-7.0%2B-3DDC84?logo=android&logoColor=white)](FaaDL-Standalone/REQUIREMENTS.md)
[![Root](https://img.shields.io/badge/Root-Magisk%20%7C%20KernelSU%20%7C%20APatch-red)](FaaDL-Module/)
[![Python](https://img.shields.io/badge/Python-3.15-3776AB?logo=python&logoColor=white)](FaaDL-Module/)
[![yt-dlp](https://img.shields.io/github/v/release/yt-dlp/yt-dlp?label=yt-dlp&color=FF0000)](https://github.com/yt-dlp/yt-dlp)
[![FFmpeg](https://img.shields.io/badge/FFmpeg-9.1-007808?logo=ffmpeg&logoColor=white)](FaaDL-Module/)
[![Node.js](https://img.shields.io/badge/Node.js-18%2B-339933?logo=node.js&logoColor=white)](FaaDL-termux/REQUIREMENTS.md)
[![Build](https://img.shields.io/badge/Build-JDK%2BSDK_(no_Gradle)-blue)](FaaDL-Standalone/REQUIREMENTS.md)
[![Termux](https://img.shields.io/badge/Termux-F--Droid-000000?logo=android&logoColor=white)](FaaDL-termux/REQUIREMENTS.md)

Download audio (MP3) / video (MP4) dari YouTube, plus scan QR. Hasil selalu ke
`/sdcard/Download/FaaDL/` layaknya hasil download biasa.

Tiga varian, satu repo:

| Folder | Untuk siapa | Butuh root? |
|---|---|---|
| `FaaDL-termux/` | Versi pertama (Web UI, jalan di Termux) | Tidak |
| `FaaDL-Win/` | Versi Windows/Linux (Web UI, jalan di PC) | Tidak |
| `FaaDL-Standalone/` | APK langsung install (64-bit / 32-bit / universal) | Tidak (opsional, buat superpower) |
| `FaaDL-Module/` | Modul Magisk/KernelSU/APatch + aplikasi FYDL + CLI `fdl` | **Ya** |

## Download

Semua file jadi ada di **1 release**:
[https://github.com/FaaRamadhann/Faa-YDL/releases/tag/v1.2.4](https://github.com/FaaRamadhann/Faa-YDL/releases/tag/v1.2.4)

| File | Buat apa |
|---|---|
| `faadl-v1.2.4.zip` | Modul Magisk/KernelSU/APatch **Full** — Python 3.15 terbundel (install dari aplikasi Magisk, lalu reboot) |
| `faadl-terpisah-v1.2.4.zip` | Modul **Terpisah** — tanpa Python (butuh modul Faa-Python 3.15 / Magisk-Python 3.14 atau Termux); ffmpeg tetap terbundel |
| `faa-dl_v1.0.8_arm64.apk` | APK standalone HP 64-bit (kebanyakan HP baru) |
| `faa-dl_v1.0.8_arm32.apk` | APK standalone HP 32-bit (HP lama) |
| `faa-dl_v1.0.8_universal.apk` | APK standalone semua HP (lebih besar) |
| `faa-ytdownloader-termux-v1.0.2.zip` | Web UI Termux + CLI `fdl` (ekstrak, `npm install`, `node server.js`) |
| `faa-ytdownloader-win-v1.0.2.zip` | Web UI Windows + CLI `fdl`/`fydl` (ekstrak, `install.bat` Run as admin, ketik `fydl`) |

## CLI ONLY

Antarmuka baris perintah (CLI) universal untuk **Faa YTDownloader**. Implementasi CLI berbasis Python yang sama dirancang untuk dijalankan pada:

* Windows
* Linux
* Android through Termux

CLI ini menggunakan `yt-dlp` untuk mengunduh media serta `ffmpeg` untuk ekstraksi/konversi audio.

ID: [`FaaDL-CLI-ID`](CLI_ID.md).

EN: [`FaaDL-CLI-EN`](CLI_EN.md).

## Clone

```bash
git clone https://github.com/FaaRamadhann/Faa-YDL.git
cd Faa-YDL
```

## 1. FaaDL-termux (versi awal)

Web UI (Manual / Scan QR / History), cocok untuk yang suka ngoprek.

Syarat: Termux + Node.js + `yt-dlp` + `ffmpeg`:
```bash
pkg install -y nodejs python ffmpeg
termux-setup-storage   # sekali saja, agar bisa tulis /sdcard
```

Cara pakai:
```bash
cd FaaDL-termux
npm install
node server.js
```

Buka di browser HP: `http://localhost:2080` (atau URL HTTPS di log untuk scan QR
dari kamera). Hasil: `/sdcard/Download/FaaDL/`.

> Syarat lengkap + troubleshooting: [`FaaDL-termux/REQUIREMENTS.md`](FaaDL-termux/REQUIREMENTS.md).

## 1b. FaaDL-Win (Windows / Linux)

Sama kayak versi Termux tapi jalan di PC. Hasil:
`%USERPROFILE%\Downloads\FaaDL` (Windows) atau `~/Downloads/FaaDL` (Linux).

Syarat: Node.js LTS + `yt-dlp` + `ffmpeg` (semuanya kebaca dari PATH).
Klik 2x `FaaDL-Win/start.bat`, atau install permanen: klik kanan
`FaaDL-Win/install.bat` → Run as administrator, lalu ketik `fydl` di cmd
mana saja (`fydl mp3 URL`, `fydl mp4 URL`, `fydl --test`).

> Syarat lengkap + troubleshooting: [`FaaDL-Win/REQUIREMENTS.md`](FaaDL-Win/REQUIREMENTS.md).

## 2. FaaDL-Standalone (APK non-module)

APK `com.faa.faadl` yang bawa sendiri ffmpeg + python + yt-dlp di dalamnya.
Tanpa root bisa jalan; kalau ada root, exec yang ditolak sistem otomatis
diulang via `su`.

> Syarat + troubleshooting build: [`FaaDL-Standalone/REQUIREMENTS.md`](FaaDL-Standalone/REQUIREMENTS.md).

Syarat build (tanpa Android Studio / Gradle): JDK 17+ dan Android SDK
build-tools + 1 platform (lihat `FaaDL-Standalone/`).

Cara build:
```bat
cd FaaDL-Standalone
python tools\prepare_bins.py      :: ffmpeg 9.1 + yt-dlp (sekali saja)
python tools\prepare_faapy.py     :: Python 3.15 bundel dari Faa-Python (sekali saja)
python tools\prepare_python.py    :: runtime python 32-bit (sekali saja)
python build.py all               :: hasil: build\faa-dl_v<ver>_{arm64,arm32,universal}.apk
```

Install APK sesuai HP (kebanyakan `*_arm64.apk`), buka, download MP3/MP4 atau
scan QR dari tab-nya. File built-in yang besar (`bins/`, hasil `build/`)
tidak ikut repo — diambil/dibangun ulang lewat script di atas.

## 3. FaaDL-Module (Magisk / KernelSU / APatch, arm64)

Dua edisi dengan id modul sama (`faadl`, jadi saling menggantikan):

| Edisi | Isi | Kapan dipakai |
|---|---|---|
| **Full** (`faadl-v<ver>.zip`) | ffmpeg 9.1 + Python 3.15 terbundel + yt-dlp + QuickJS + CLI `fdl` + manager FYDL | Ingin langsung jalan tanpa modul Python lain |
| **Terpisah** (`faadl-terpisah-v<ver>.zip`) | ffmpeg 9.1 + yt-dlp + QuickJS + CLI `fdl` + manager FYDL, **tanpa Python** | Sudah pakai modul [Faa-Python 3.15](https://github.com/FaaRamadhann/Faa-Python) / [Magisk-Python 3.14](https://github.com/FaaRamadhann/Magisk-Python) atau Termux + Python |

Paket lengkap: binary system-wide (`/system/bin/faadl-*`), aplikasi manager
FYDL (`com.faa.faadlmod`, otomatis terinstall), dan CLI `fdl`.

Syarat: HP arm64 yang sudah root (Magisk/KernelSU/APatch). Untuk edisi
Terpisah, pasang salah satu sumber Python eksternal (Faa-Python 3.15.3
disarankan) atau Termux + `python`.

Cara build zip modul:
```bat
cd FaaDL-Module\manager && build.bat   :: hasilkan manager/build/manager.apk
cd ..
python prepare_payload.py              :: rakit system/ (full) + system-terpisah/
python zip.py                          :: hasil: build/faadl-v<ver>.zip
python zip.py --variant terpisah       :: hasil: build/faadl-terpisah-v<ver>.zip
```

Manager juga bisa dibangun lewat Gradle (wrapper sudah disertakan):
```bat
cd FaaDL-Module\manager
set ANDROID_HOME=C:\AndroidSDK
gradlew.bat assembleRelease            :: hasil sama: build\manager.apk
```

Cara install: Magisk/KernelSU → Modul → Install dari penyimpanan → pilih
`faadl-v<ver>.zip` (Full) atau `faadl-terpisah-v<ver>.zip` (Terpisah) → **reboot**.

Cara pakai:
- Buka aplikasi **FYDL** (download MP3/MP4 + scan QR + tab Debug).
- Atau dari terminal/adb shell:
  ```sh
  fdl --test [URL]        # diagnostik python/ffmpeg/yt-dlp/innertube
  fdl <URL>               # download video MP4 otomatis
  fdl mp3 <URL>           # download MP3 (default 192K)
  fdl mp4 <URL>           # download video MP4 (default best)
  fdl -F <URL>            # lihat semua format tersedia
  fdl help                # bantuan lengkap
  ```

Format otomatis: `fdl` tidak lagi memaksa `player_client=android` (yang
sekarang SABR-only), memakai `ba/b` untuk audio, `bv*+ba/b` (+ H.264/AAC,
merge MP4) untuk video, dan runtime QuickJS terbundel untuk YouTube.

## Lisensi

[MIT](LICENSE) — © 2026 Faa Ramadhan.
