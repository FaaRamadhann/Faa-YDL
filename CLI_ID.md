# FDL-CLI

Antarmuka baris perintah (CLI) universal untuk **Faa YTDownloader**. Implementasi CLI Python yang sama dirancang agar dapat dijalankan pada:

* Windows
* Linux
* Android melalui Termux

CLI ini menggunakan `yt-dlp` untuk mengunduh media dan `ffmpeg` untuk mengekstrak serta mengonversi audio.

## Fitur

* Mengunduh audio dalam format MP3 (`192K`, atau `128K`/`192K`/`320K`).
* Mengunduh video dalam format MP4 dengan pemilihan format otomatis (`bv*+ba/b`, mengutamakan H.264/AAC, lalu menggabungkannya menjadi MP4), atau membatasi kualitas (`1080p`, `720p`, `480p`, dan seterusnya).
* Tidak pernah memaksakan penggunaan YouTube player client tertentu. Dengan demikian, yt-dlp akan memilih client yang saat itu menyediakan format untuk diunduh (menghindari kegagalan `android` yang hanya menyediakan SABR).
* Mendeteksi dan mengaktifkan JavaScript runtime secara otomatis (`deno` > `node` > `quickjs` > `bun`) yang diperlukan untuk YouTube nsig/PO-token, serta mengaktifkan EJS challenge solver milik yt-dlp jika didukung.
* Menampilkan semua format yang tersedia untuk sebuah URL menggunakan `fdl -F URL`, atau menentukan format secara manual dengan `--format FORMAT`.
* Perintah `fdl URL` otomatis mengunduh MP4 dengan kualitas terbaik (tidak perlu menambahkan kata kunci `mp4`).
* Mencoba kembali secara otomatis menggunakan YouTube client alternatif ketika suatu format tidak tersedia.
* Menjalankan diagnostik menggunakan `--test`.
* Mendeteksi `yt-dlp` dan `ffmpeg` melalui system `PATH`.
* Menggunakan `python -m yt_dlp` sebagai alternatif ketika executable `yt-dlp` tidak tersedia, tetapi modul Python-nya sudah terpasang.
* Memilih direktori output default yang sesuai dengan platform.
* Mengganti direktori output menggunakan `FDL_OUTPUT_DIR`.

## File proyek

```text
FDL-CLI/
├── fdl.py       # Implementasi CLI lintas platform
├── fdl          # Executable tanpa ekstensi untuk Linux / Termux
└── install.sh   # Skrip installer satu perintah untuk Linux / Termux
```

## ⚡ Instalasi Cepat (Linux & Termux)

Anda dapat menginstal `fdl` secara otomatis menggunakan satu perintah `curl`.

### 1. Instal dependensi

**Termux:**

```bash
pkg update && pkg install python ffmpeg curl nodejs -y
python -m pip install -U yt-dlp
termux-setup-storage
```

> `nodejs` (atau `deno`) direkomendasikan: yt-dlp menggunakan JavaScript runtime untuk
> membuka format YouTube. Tanpa JS runtime, YouTube mungkin hanya menyediakan gambar/HLS.

**Linux (Debian/Ubuntu):**

```bash
sudo apt update && sudo apt install python3 ffmpeg curl nodejs -y
python3 -m pip install -U yt-dlp
```

### 2. Jalankan installer satu perintah

Jalankan perintah berikut di terminal:

```bash
bash -c "$(curl -sSL https://raw.githubusercontent.com/FaaRamadhann/Faa-YDL/refs/heads/main/FDL-CLI/install.sh)"
```

Atau:

```bash
curl -fsSL https://raw.githubusercontent.com/FaaRamadhann/Faa-YDL/refs/heads/main/FDL-CLI/install.sh | bash
```

---

## Instalasi Manual

### Termux (Manual)

```bash
mkdir -p "$PREFIX/bin"
curl -sSL "https://raw.githubusercontent.com/FaaRamadhann/Faa-YDL/refs/heads/main/FDL-CLI/fdl" -o "$PREFIX/bin/fdl"
chmod 755 "$PREFIX/bin/fdl"
hash -r
```

### Linux (Manual)

1. Unduh file dan berikan izin eksekusi:

```bash
mkdir -p "$HOME/.local/bin"
curl -sSL "https://raw.githubusercontent.com/FaaRamadhann/Faa-YDL/refs/heads/main/FDL-CLI/fdl" -o "$HOME/.local/bin/fdl"
chmod +x "$HOME/.local/bin/fdl"
```

2. Tambahkan `$HOME/.local/bin` ke `PATH`:

Tambahkan blok berikut ke file konfigurasi shell (`~/.bashrc` atau `~/.zshrc`):

```bash
add_to_path() {
    if [ -d "$1" ]; then
        case ":$PATH:" in
            *:"$1":*) ;;
            *) export PATH="$1:$PATH" ;;
        esac
    fi
}

# Tambahkan direktori bin kustom ke PATH
add_to_path "$HOME/.local/bin"
```

Perintah untuk menambahkan konfigurasi:

```bash
cat << 'EOF' >> ~/.bashrc
add_to_path() {
    if [ -d "$1" ]; then
        case ":$PATH:" in
            *:"$1":*) ;;
            *) export PATH="$1:$PATH" ;;
        esac
    fi
}

# Tambahkan direktori bin kustom ke PATH
add_to_path "$HOME/.local/bin"
EOF
```

> **📌 Catatan:** Jika `~/.bashrc` maupun `~/.zshrc` belum tersedia di direktori home Anda, buat salah satunya terlebih dahulu (misalnya, `touch ~/.bashrc`), tempelkan blok kode di atas ke dalamnya, lalu terapkan perubahan:
> ```bash
> source ~/.bashrc
> ```

---

### Windows

Simpan `fdl.py` dan `fdl.bat` di direktori yang sama.

Instal Python 3, yt-dlp, dan ffmpeg. Pastikan path executable masing-masing tersedia melalui `PATH`.

Jalankan dari Command Prompt atau PowerShell:

```powershell
.\fdl.bat help
.\fdl.bat --test
```

Agar `fdl` dapat dijalankan dari direktori mana pun, tambahkan direktori yang berisi kedua file tersebut ke Windows `PATH`.

---

## Penggunaan

```bash
fdl help
fdl --test
fdl --test "URL"
fdl mp3 "URL"
fdl mp4 "URL"
fdl "URL"
fdl -F "URL"
```

Contoh:

```bash
fdl mp3 "https://www.youtube.com/watch?v=VIDEO_ID"
fdl mp4 "https://youtu.be/VIDEO_ID" --quality 1080p
fdl mp4 "https://youtu.be/VIDEO_ID" --format "bv*[height<=1440]+ba"
fdl -F "https://www.youtube.com/watch?v=k_mTak4c_pA"
```

### Daftar perintah

| Perintah | Deskripsi |
| :--- | :--- |
| `fdl` | Menampilkan informasi penggunaan |
| `fdl help` | Menampilkan bantuan |
| `fdl --test` | Menjalankan diagnostik menggunakan URL pengujian bawaan |
| `fdl --test URL` | Menjalankan diagnostik menggunakan URL yang diberikan |
| `fdl mp3 URL [--quality 192K]` | Mengekstrak audio dan menyimpannya sebagai MP3 (`128K`/`192K`/`320K`) |
| `fdl mp4 URL [--quality best]` | Mengunduh video dengan format otomatis `bv*+ba/b` (atau membatasi tinggi video, misalnya `1080p`/`720p`) |
| `fdl URL` | Otomatis mengunduh MP4 dengan kualitas terbaik |
| `fdl playlist URL [mp3\|mp4]` | Mengunduh seluruh playlist/channel |
| `fdl -F URL` | Menampilkan semua format yang tersedia dari yt-dlp |
| `fdl mp4 URL --format FORMAT` | Menggunakan format selector mentah milik yt-dlp |

---

## Direktori output

Direktori output default dipilih secara otomatis:

| Platform | Direktori default |
| :--- | :--- |
| **Termux** | `/sdcard/Download/FaaDL` |
| **Linux** | `~/Downloads/FaaDL` |
| **Windows** | `%USERPROFILE%\Downloads\FaaDL` |

Direktori tersebut akan dibuat secara otomatis ketika proses unduhan dimulai.

### Direktori output kustom

Atur `FDL_OUTPUT_DIR` untuk mengganti direktori default.

Linux / Termux:

```bash
export FDL_OUTPUT_DIR="$HOME/Videos/FaaDL"
fdl mp4 "URL"
```

Windows PowerShell:

```powershell
$env:FDL_OUTPUT_DIR = "$HOME\Downloads\My-FaaDL"
.\fdl.bat mp4 "URL"
```

---

## Diagnostik

Jalankan:

```bash
fdl --test
```

Perintah diagnostik akan menampilkan:

* Sistem operasi dan arsitektur CPU.
* Versi Python.
* Ketersediaan serta versi executable/modul yt-dlp.
* Ketersediaan serta versi ffmpeg.
* Direktori output yang dipilih.
* Respons YouTube Innertube player untuk URL yang diberikan, termasuk status pemutaran dan jumlah format yang tersedia.

---

## Pemecahan masalah

### `fdl: command not found`

Pastikan `$HOME/.local/bin` sudah tercantum di `PATH`, lalu jalankan `source ~/.bashrc` (atau `source ~/.zshrc`), atau mulai ulang terminal.

### `Permission denied` pada Linux / Termux

Pastikan executable tanpa ekstensi memiliki izin untuk dijalankan:

```bash
chmod 755 "$PREFIX/bin/fdl"
# atau untuk binary pengguna Linux:
chmod +x ~/.local/bin/fdl
```

### `yt-dlp: NOT FOUND`

Instal atau perbarui yt-dlp:

```bash
python -m pip install -U yt-dlp
```

### `ffmpeg: NOT FOUND`

Instal ffmpeg dan pastikan executable-nya tersedia melalui `PATH`.

Termux:

```bash
pkg install ffmpeg
```

Debian / Ubuntu:

```bash
sudo apt install ffmpeg
```

### Termux tidak dapat menulis ke `/sdcard/Download/FaaDL`

Jalankan `termux-setup-storage` dan berikan izin akses penyimpanan.

---

## Lisensi

Lihat lisensi yang dinyatakan di repositori induk **Faa-YDL**. Jika tidak ada lisensi yang tersedia, seluruh hak tetap dimiliki oleh pemegang hak cipta masing-masing.
