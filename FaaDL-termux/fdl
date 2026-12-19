#!/usr/bin/env python3
"""fdl - Cross-platform CLI for Faa YTDownloader.

Commands:
    fdl --test [URL]              Diagnose Python, yt-dlp, ffmpeg and YouTube Innertube
    fdl mp3 URL [--quality 192K]  Download audio as MP3 (default: 192K -> 128K/192K/320K)
    fdl mp4 URL [--quality best]  Download video (default: best/auto -> 1080p, 720p, 480p, ...)
    fdl playlist URL [mp3|mp4]    Download entire playlist or channel
    fdl -F URL                    List all available formats for a URL
    fdl help                      Help menu

Formats are auto-detected. No YouTube player client is forced, so yt-dlp can
pick whichever client YouTube currently allows (tv/mweb/web). A JavaScript
runtime (deno/node/bun) is used automatically when installed.

Supported platforms: Windows, Linux and Termux.
Optional output override: FDL_OUTPUT_DIR=/path/to/folder
"""

import importlib.util
import json
import os
import platform
import re
import shlex
import shutil
import subprocess
import sys
import urllib.request
from pathlib import Path

TEST_URL = "https://www.youtube.com/watch?v=Oreek8z0yxk"
SYSTEM = platform.system().lower()
IS_TERMUX = (
    "com.termux" in os.environ.get("PREFIX", "").lower()
    or bool(os.environ.get("TERMUX_VERSION"))
)

# FDL_OUTPUT_DIR overrides the platform-specific default output directory.
if os.environ.get("FDL_OUTPUT_DIR"):
    OUTDIR = Path(os.path.expandvars(os.path.expanduser(os.environ["FDL_OUTPUT_DIR"])))
elif IS_TERMUX:
    OUTDIR = Path("/sdcard/Download/FaaDL")
else:
    OUTDIR = Path.home() / "Downloads" / "FaaDL"

YTDLP_PATH = shutil.which("yt-dlp")
FFMPEG_PATH = shutil.which("ffmpeg")

# Support both the yt-dlp executable and Python-module installations.
if YTDLP_PATH:
    YTDLP_CMD = [YTDLP_PATH]
elif importlib.util.find_spec("yt_dlp") is not None:
    YTDLP_CMD = [sys.executable, "-m", "yt_dlp"]
else:
    YTDLP_CMD = None

# yt-dlp needs a JavaScript runtime for YouTube nsig/PO-token work. Only deno
# is enabled by default, so detect the best installed runtime and enable it
# explicitly under the runtime name yt-dlp expects (deno > node > quickjs > bun).
JS_RUNTIMES = (
    ("deno", ("deno",)),
    ("node", ("node",)),
    ("quickjs", ("qjs", "quickjs")),
    ("bun", ("bun",)),
)
JS_RUNTIME = None
for _name, _bins in JS_RUNTIMES:
    _found = None
    for _bin in _bins:
        _found = shutil.which(_bin)
        if _found:
            break
    if _found:
        JS_RUNTIME = (_name, _found)
        break

# YouTube player clients tried in order when the default client has no
# downloadable formats (SABR-only experiment). None = let yt-dlp decide.
CLIENT_CHAIN = (None, "tv", "mweb", "web_safari")


def display_command(command):
    if os.name == "nt":
        return subprocess.list2cmdline(command)
    return shlex.join(command)


def install_hint(package):
    if IS_TERMUX:
        return "pkg install " + package
    if SYSTEM == "windows":
        hints = {
            "yt-dlp": "winget install yt-dlp.yt-dlp",
            "ffmpeg": "winget install Gyan.FFmpeg",
            "deno": "winget install DenoLand.Deno",
            "node": "winget install OpenJS.NodeJS.LTS",
        }
        return hints.get(package, "install " + package + " and add it to PATH")
    if SYSTEM == "linux":
        if package == "yt-dlp":
            return "python3 -m pip install -U yt-dlp (or use your distro package manager)"
        if package == "ffmpeg":
            return "sudo apt install ffmpeg  # Debian/Ubuntu"
        if package == "deno":
            return "curl -fsSL https://deno.land/install.sh | sh"
        if package == "node":
            return "sudo apt install nodejs  # Debian/Ubuntu"
    return "install " + package + " and add it to PATH"


def usage():
    print("Faa YTDownloader - universal CLI")
    print("\nUsage:")
    print("  fdl --test [URL]")
    print("  fdl mp3 <URL> [--quality 192K]")
    print("  fdl mp4 <URL> [--quality best] [--format FORMAT]")
    print("  fdl playlist <URL> [mp3|mp4] [--quality ...]")
    print("  fdl -F <URL>                 list all formats")
    print("  fdl <URL>                    auto: download best MP4")
    print("  fdl help")
    print("\nExamples:")
    print("  fdl mp3 https://www.youtube.com/watch?v=Oreek8z0yxk --quality 320K")
    print("  fdl mp4 https://youtu.be/Oreek8z0yxk --quality 1080p")
    print("  fdl mp4 https://youtu.be/Oreek8z0yxk --format 'bv*[height<=1440]+ba'")
    print("  fdl playlist https://www.youtube.com/playlist?list=... mp3")
    print("\nOutput: " + str(OUTDIR))
    print("Override: FDL_OUTPUT_DIR=/custom/path")
    if JS_RUNTIME:
        print("JS runtime: %s (%s)" % (JS_RUNTIME[0], JS_RUNTIME[1]))
    else:
        print("JS runtime: tidak ada (pasang deno/node agar YouTube stabil)")


def run(command, timeout=60):
    try:
        process = subprocess.run(
            command, capture_output=True, text=True, timeout=timeout, check=False
        )
        return process.returncode, (process.stdout + process.stderr).strip()
    except FileNotFoundError:
        return 127, "command not found: " + command[0]
    except subprocess.TimeoutExpired:
        return 124, "command timed out"
    except Exception as exc:
        return 1, str(exc)


def _supports_flag(flag):
    """True if this yt-dlp build understands the given option."""
    if not YTDLP_CMD:
        return False
    rc, output = run(YTDLP_CMD + ["--help"], timeout=30)
    return flag in output


_REMOTE_SUPPORT = None


def has_remote_components():
    """True if this yt-dlp build understands --remote-components (lazy)."""
    global _REMOTE_SUPPORT
    if _REMOTE_SUPPORT is None:
        _REMOTE_SUPPORT = _supports_flag("--remote-components")
    return _REMOTE_SUPPORT


def js_args():
    """Extra yt-dlp args for the JS runtime and its EJS challenge solver."""
    extra = []
    if JS_RUNTIME:
        extra += ["--js-runtimes", "%s:%s" % JS_RUNTIME]
        if has_remote_components():
            # Some yt-dlp builds need the EJS challenge solver for https
            # formats; without it YouTube may only expose images/HLS.
            extra += ["--remote-components", "ejs:github"]
    return extra


def run_streamed(command):
    """Run a command, echo its output live and also return it for retries."""
    try:
        process = subprocess.Popen(
            command,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            encoding="utf-8",
            errors="replace",
            bufsize=1,
        )
    except FileNotFoundError:
        return 127, "command not found: " + command[0]
    except Exception as exc:
        return 1, str(exc)
    lines = []
    try:
        for line in process.stdout:
            sys.stdout.write(line)
            sys.stdout.flush()
            lines.append(line)
        process.wait()
    except KeyboardInterrupt:
        process.terminate()
        raise
    return process.returncode, "".join(lines)


def is_format_failure(output):
    text = (output or "").lower()
    return any(
        marker in text
        for marker in (
            "requested format is not available",
            "only images are available",
            "sabr",
            "formats have been skipped",
            "no video formats found",
        )
    )


def extract_video_id(url):
    patterns = (
        r"[?&]v=([A-Za-z0-9_-]{11})",
        r"youtu\.be/([A-Za-z0-9_-]{11})",
        r"/shorts/([A-Za-z0-9_-]{11})",
        r"/embed/([A-Za-z0-9_-]{11})",
        r"/live/([A-Za-z0-9_-]{11})",
    )
    for pattern in patterns:
        match = re.search(pattern, url)
        if match:
            return match.group(1)
    return None


def do_test(url=TEST_URL):
    print("== FDL self-test ==")
    print("-- platform: %s (%s)" % (platform.system(), platform.machine()))
    print("-- python: %s" % sys.version.split()[0])
    print("-- runtime: %s" % ("Termux" if IS_TERMUX else platform.system()))

    print("-- tools:")
    if YTDLP_CMD:
        print("   yt-dlp: " + display_command(YTDLP_CMD))
        rc, output = run(YTDLP_CMD + ["--version"])
        print("   yt-dlp version: " + (output.splitlines()[0] if output else "unavailable (exit %d)" % rc))
    else:
        print("   yt-dlp: NOT FOUND")
        print("   install: " + install_hint("yt-dlp"))

    if FFMPEG_PATH:
        print("   ffmpeg: " + FFMPEG_PATH)
        rc, output = run([FFMPEG_PATH, "-version"])
        print("   ffmpeg version: " + (output.splitlines()[0] if output else "unavailable (exit %d)" % rc))
    else:
        print("   ffmpeg: NOT FOUND")
        print("   install: " + install_hint("ffmpeg"))

    if JS_RUNTIME:
        print("   js runtime: %s (%s)" % (JS_RUNTIME[0], JS_RUNTIME[1]))
        rc, output = run([JS_RUNTIME[1], "--version"])
        print("   js runtime version: " + (output.splitlines()[0] if output else "unavailable (exit %d)" % rc))
    else:
        print("   js runtime: NOT FOUND (YouTube may fail to decipher formats)")
        print("   install: " + install_hint("deno"))

    print("-- output directory: " + str(OUTDIR))
    print("-- innertube (%s):" % url)
    video_id = extract_video_id(url)
    if not video_id:
        print("Video ID tidak ditemukan di URL.")
        return 2

    body = {
        "context": {"client": {
            "clientName": "ANDROID", "clientVersion": "21.26.364",
            "androidSdkVersion": 30, "hl": "en", "gl": "US",
            "osName": "Android", "osVersion": "11"
        }},
        "videoId": video_id, "racyCheckOk": True, "contentCheckOk": True
    }
    request = urllib.request.Request(
        "https://www.youtube.com/youtubei/v1/player?key=AIzaSyAO_FJ2SlqU8Q4STEHLGCilw_Y9_11qcW8&prettyPrint=false",
        data=json.dumps(body).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            "User-Agent": "com.google.android.youtube/21.26.364 (Linux; U; Android 11) gzip"
        },
    )
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            payload = json.load(response)
    except Exception as exc:
        print("HTTP gagal: %s: %s" % (type(exc).__name__, str(exc)[:200]))
        return 3

    playability = payload.get("playabilityStatus", {})
    print("status:", playability.get("status"), "| reason:", playability.get("reason", "-"))
    print("judul:", payload.get("videoDetails", {}).get("title"))
    streaming = payload.get("streamingData") or {}
    formats = streaming.get("formats", [])
    adaptive = streaming.get("adaptiveFormats", [])
    direct_count = sum(1 for item in formats + adaptive if item.get("url"))
    print("formats:", len(formats), "adaptive:", len(adaptive), "direct:", direct_count)
    for item in formats[:4]:
        print("  prog:", str(item.get("mimeType", ""))[:32], item.get("qualityLabel"),
              "url" if item.get("url") else "CIPHER")
    print("== selesai ==")
    return 0


def parse_args_options(argv):
    """Parse --quality and --format/-f overrides."""
    quality = None
    yt_format = None
    i = 0
    while i < len(argv):
        arg = argv[i]
        if arg in ("--quality", "-q") and i + 1 < len(argv):
            quality = argv[i + 1]
            i += 2
            continue
        if arg in ("--format", "-f") and i + 1 < len(argv):
            yt_format = argv[i + 1]
            i += 2
            continue
        i += 1
    return quality, yt_format


def choose_format(fmt, quality, override=None):
    """Pick a robust yt-dlp -f expression. Empty/auto = best available."""
    if override:
        return override
    if fmt == "mp3":
        return "ba/b"
    value = (quality or "").strip().lower()
    if value in ("", "best", "auto", "terbaik"):
        return "bv*+ba/b"
    match = re.fullmatch(r"(\d{3,4})p?", value)
    if match:
        height = match.group(1)
        return "bv*[height<=%s]+ba/b[height<=%s]" % (height, height)
    # Allow a raw yt-dlp format expression, e.g. "299+140" or "137".
    return quality


def base_args(fmt, is_playlist):
    args = ["--newline"]
    if is_playlist:
        args.append("--ignore-errors")
    else:
        args.append("--no-playlist")
    args += ["--download-archive", str(OUTDIR / ".downloaded_archive.txt")]
    if FFMPEG_PATH:
        args += ["--ffmpeg-location", FFMPEG_PATH]
    args += js_args()
    if fmt == "mp4":
        args += ["-S", "vcodec:h264,res,acodec:m4a", "--merge-output-format", "mp4"]
    return args


def list_formats(url):
    if not url:
        print("URL belum diberikan.")
        return 1
    if not YTDLP_CMD:
        print("yt-dlp tidak ditemukan.")
        print("Install: " + install_hint("yt-dlp"))
        return 1
    command = list(YTDLP_CMD) + js_args() + ["--no-playlist", "--list-formats", url]
    print("$ " + display_command(command))
    rc, _ = run_streamed(command)
    return rc


def do_dl(fmt, url, is_playlist=False, quality=None, yt_format=None):
    if not url:
        print("URL belum diberikan.")
        usage()
        return 1
    if not YTDLP_CMD:
        print("yt-dlp tidak ditemukan.")
        print("Install: " + install_hint("yt-dlp"))
        return 1
    if fmt not in ("mp3", "mp4"):
        print("Format harus mp3 atau mp4.")
        return 1

    try:
        OUTDIR.mkdir(parents=True, exist_ok=True)
        if not OUTDIR.is_dir():
            raise OSError("output path bukan directory")
    except OSError as exc:
        print("Gagal mengakses output directory: %s" % exc)
        if IS_TERMUX:
            print("Jalankan: termux-setup-storage")
            print("Lalu izinkan akses storage dan ulangi command.")
        print("Atau set FDL_OUTPUT_DIR ke folder yang dapat ditulis.")
        return 1

    if is_playlist:
        print("Mode Playlist/Channel diaktifkan.")
    if fmt == "mp3" and not FFMPEG_PATH:
        print("WARNING: ffmpeg tidak ditemukan; konversi MP3 mungkin gagal.")
        print("Install: " + install_hint("ffmpeg"))
    if not JS_RUNTIME:
        print("WARNING: JavaScript runtime (deno/node) tidak ditemukan.")
        print("         YouTube bisa membatasi format. Install: " + install_hint("deno"))

    args = base_args(fmt, is_playlist)
    if fmt == "mp3":
        audio_quality = quality if quality else "192K"
        args += ["-f", choose_format("mp3", quality),
                 "-x", "--audio-format", "mp3", "--audio-quality", audio_quality]
    else:
        args += ["-f", choose_format("mp4", quality, yt_format)]

    args += ["-o", str(OUTDIR / "%(title)s.%(ext)s")]

    print("Output: " + str(OUTDIR))
    last_rc = 1
    last_output = ""
    for client in CLIENT_CHAIN:
        command = list(YTDLP_CMD) + args
        if client:
            command += ["--extractor-args", "youtube:player_client=" + client]
        command.append(url)
        print("$ " + display_command(command))
        rc, output = run_streamed(command)
        if rc == 0:
            return 0
        last_rc = rc
        last_output = output
        if not is_format_failure(output):
            return rc
        print("Format tidak tersedia dengan client '%s', mencoba client lain..."
              % (client or "default"))
    if last_output:
        print("Semua client gagal. Coba: fdl -F \"%s\" untuk melihat format." % url)
    return last_rc


def main(argv):
    if len(argv) < 2:
        usage()
        return 0
    raw = argv[1]
    command = raw.lower()

    if command in ("--test", "test"):
        return do_test(argv[2] if len(argv) > 2 and not argv[2].startswith("-") else TEST_URL)

    if raw == "-F" or command in ("--list-formats", "formats"):
        return list_formats(argv[2] if len(argv) > 2 else "")

    if command in ("mp3", "mp4"):
        url = argv[2] if len(argv) > 2 and not argv[2].startswith("-") else ""
        quality, yt_format = parse_args_options(argv[2:])
        return do_dl(command, url, is_playlist=False, quality=quality, yt_format=yt_format)

    if command == "playlist":
        # fdl playlist <URL> [mp3|mp4] [--quality ...]
        url = argv[2] if len(argv) > 2 and not argv[2].startswith("-") else ""
        fmt = "mp4"
        if len(argv) > 3 and argv[3].lower() in ("mp3", "mp4"):
            fmt = argv[3].lower()
        quality, yt_format = parse_args_options(argv[2:])
        return do_dl(fmt, url, is_playlist=True, quality=quality, yt_format=yt_format)

    if command in ("help", "-h", "--help"):
        usage()
        return 0

    # fdl <URL> -> auto download best video
    if command.startswith(("http://", "https://")):
        quality, yt_format = parse_args_options(argv[1:])
        return do_dl("mp4", argv[1], is_playlist=False, quality=quality, yt_format=yt_format)

    print("Perintah tidak dikenal: %s" % argv[1])
    usage()
    return 1


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv))
    except KeyboardInterrupt:
        print("\nDibatalkan.")
        sys.exit(130)
