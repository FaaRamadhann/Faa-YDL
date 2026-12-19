#!/system/bin/sh
# fdl - CLI Faa YTDownloader (FYDL) untuk shell / adb shell / Termux.
#
#   fdl <URL>                           download video (MP4) otomatis
#   fdl mp3 <URL> [--quality 192K]      download audio -> /sdcard/Download/FaaDL/*.mp3
#   fdl mp4 <URL> [--quality 1080p]     download video -> /sdcard/Download/FaaDL/*.mp4
#   fdl playlist <URL> [mp3|mp4]        download seluruh playlist/channel
#   fdl -F <URL>                        tampilkan daftar format tersedia
#   fdl --test [URL]                    diagnostik python/ffmpeg/yt-dlp/innertube
#   fdl help                            bantuan ini

OUTDIR=/sdcard/Download/FaaDL
YTM=/system/bin/faadl-ytdlp
PY=/system/bin/faadl-python
QJS=/system/bin/faadl-qjs
FFMPEG=/system/bin/faadl-ffmpeg

usage() {
  echo "Faa YTDownloader - Magisk CLI"
  echo ""
  echo "Usage:"
  echo "  fdl <URL>"
  echo "  fdl mp3 <URL> [--quality <128K|192K|320K>]"
  echo "  fdl mp4 <URL> [--quality <best|1080p|720p|480p>]"
  echo "  fdl playlist <URL> [mp3|mp4] [--quality <...>]"
  echo "  fdl -F <URL>"
  echo "  fdl --test [URL]"
  echo "  fdl help"
  echo ""
  echo "Examples:"
  echo "  fdl mp3 https://www.youtube.com/watch?v=Oreek8z0yxk --quality 320K"
  echo "  fdl mp4 https://youtu.be/Oreek8z0yxk --quality 1080p"
  echo "  fdl playlist https://www.youtube.com/playlist?list=... mp3"
  echo "Output: $OUTDIR"
}

do_test() {
  URL=${1:-https://www.youtube.com/watch?v=Oreek8z0yxk}
  echo "== FYDL self-test =="
  echo "-- arch: $(getprop ro.product.cpu.abi 2>/dev/null)  sdk: $(getprop ro.build.version.sdk 2>/dev/null)"
  echo "-- file:"
  ls -l /system/bin/faadl-ffmpeg /system/bin/faadl-python /system/bin/faadl-ytdlp /system/bin/faadl-qjs 2>&1
  echo "-- python:"
  "$PY" --version 2>&1
  "$PY" -c "import ssl,json,urllib.request;print('ssl+json+urllib ok')" 2>&1
  echo "-- ffmpeg:"
  "$FFMPEG" -version 2>&1 | head -n 2
  echo "-- yt-dlp:"
  "$PY" "$YTM" --version --no-cache-dir 2>&1
  echo "-- innertube ($URL):"
  "$PY" - "$URL" 2>&1 <<'PYEOF'
import json, re, sys, urllib.request
url = sys.argv[1] if len(sys.argv) > 1 else ''
m = (re.search(r'[?&]v=([A-Za-z0-9_-]{11})', url) or re.search(r'youtu\.be/([A-Za-z0-9_-]{11})', url)
     or re.search(r'/shorts/([A-Za-z0-9_-]{11})', url))
if not m:
    print('ID video tidak ketemu di URL');
    sys.exit(2)
body = {'context': {'client': {
    'clientName': 'ANDROID', 'clientVersion': '21.26.364',
    'androidSdkVersion': 30, 'hl': 'en', 'gl': 'US',
    'osName': 'Android', 'osVersion': '11'}},
    'videoId': m.group(1), 'racyCheckOk': True, 'contentCheckOk': True}
req = urllib.request.Request(
    'https://www.youtube.com/youtubei/v1/player?key=AIzaSyAO_FJ2SlqU8Q4STEHLGCilw_Y9_11qcW8&prettyPrint=false',
    data=json.dumps(body).encode(),
    headers={'Content-Type': 'application/json',
             'User-Agent': 'com.google.android.youtube/21.26.364 (Linux; U; Android 11) gzip'})
try:
    p = json.load(urllib.request.urlopen(req, timeout=30))
except Exception as e:
    print('HTTP gagal: %s: %s' % (type(e).__name__, str(e)[:200]))
    sys.exit(3)
ps = p.get('playabilityStatus', {})
print('status:', ps.get('status'), '| reason:', ps.get('reason', '-'))
print('judul:', p.get('videoDetails', {}).get('title'))
sd = p.get('streamingData', {}) or {}
fmts, adap = sd.get('formats', []), sd.get('adaptiveFormats', [])
print('formats:', len(fmts), 'adaptive:', len(adap),
      'direct:', sum(1 for f in fmts + adap if f.get('url')))
for f in fmts[:4]:
    print('  prog:', str(f.get('mimeType', ''))[:32], f.get('qualityLabel'),
          'url' if f.get('url') else 'CIPHER')
PYEOF
  echo "== selesai =="
}

do_formats() {
  URL="$1"
  [ -z "$URL" ] && { usage; return 1; }
  echo "== Format tersedia: $URL =="
  set -- --no-cache-dir --no-playlist --list-formats
  if [ -x "$QJS" ]; then
    set -- "$@" --js-runtimes "quickjs:$QJS"
  fi
  if "$PY" "$YTM" --help 2>&1 | grep -q "remote-components"; then
    set -- "$@" --remote-components ejs:github
  fi
  "$PY" "$YTM" "$@" "$URL" 2>&1
}

do_dl() {
  FMT="$1"
  URL="$2"
  IS_PLAYLIST="$3"
  shift 3

  QUALITY=""
  FORMAT_OVERRIDE=""
  while [ $# -gt 0 ]; do
    case "$1" in
      --quality)
        if [ $# -ge 2 ]; then QUALITY="$2"; shift 2; else shift; fi
        ;;
      --quality=*) QUALITY="${1#--quality=}"; shift ;;
      --format|-f)
        if [ $# -ge 2 ]; then FORMAT_OVERRIDE="$2"; shift 2; else shift; fi
        ;;
      --format=*) FORMAT_OVERRIDE="${1#--format=}"; shift ;;
      *) shift ;;
    esac
  done

  [ -z "$URL" ] && { usage; return 1; }
  mkdir -p "$OUTDIR" 2>/dev/null

  set -- --no-cache-dir --newline --ffmpeg-location "$FFMPEG"
  if [ -x "$QJS" ]; then
    set -- "$@" --js-runtimes "quickjs:$QJS"
  fi
  if "$PY" "$YTM" --help 2>&1 | grep -q "remote-components"; then
    set -- "$@" --remote-components ejs:github
  fi

  if [ "$IS_PLAYLIST" = "true" ]; then
    echo "Mode Playlist/Channel diaktifkan."
    set -- "$@" --ignore-errors
  else
    set -- "$@" --no-playlist
  fi
  set -- "$@" --download-archive "$OUTDIR/.downloaded_archive.txt" \
    -o "$OUTDIR/%(title)s.%(ext)s"

  if [ "$FMT" = "mp3" ]; then
    AUDIO_Q="${QUALITY:-192K}"
    FMT_SEL="${FORMAT_OVERRIDE:-ba/b}"
    set -- "$@" -f "$FMT_SEL" -x --audio-format mp3 --audio-quality "$AUDIO_Q" "$URL"
  elif [ "$FMT" = "mp4" ]; then
    if [ -n "$FORMAT_OVERRIDE" ]; then
      FORMAT_ARG="$FORMAT_OVERRIDE"
    else
      VID_Q="${QUALITY:-best}"
      case "$VID_Q" in
        best|auto|terbaik|"") FORMAT_ARG="bv*+ba/b" ;;
        [0-9]*p|[0-9]*P)
          H="${VID_Q%?}"
          FORMAT_ARG="bv*[height<=$H]+ba/b[height<=$H]"
          ;;
        [0-9]*) FORMAT_ARG="bv*[height<=$VID_Q]+ba/b[height<=$VID_Q]" ;;
        *) FORMAT_ARG="$VID_Q" ;;
      esac
    fi
    # Sort agar hasil gabungan paling kompatibel (H.264 + AAC) dan merge ke mp4.
    set -- "$@" -f "$FORMAT_ARG" -S "vcodec:h264,res,acodec:m4a" \
      --merge-output-format mp4 "$URL"
  else
    echo "format harus mp3/mp4"; return 1
  fi

  "$PY" "$YTM" "$@" 2>&1
  return $?
}

case "$1" in
  --test|test)
    shift
    URL_TEST="https://www.youtube.com/watch?v=Oreek8z0yxk"
    for arg in "$@"; do
      case "$arg" in
        -*) ;;
        *) URL_TEST="$arg"; break ;;
      esac
    done
    do_test "$URL_TEST"
    ;;
  -F|--list-formats|formats)
    shift
    URL_F=""
    for arg in "$@"; do
      case "$arg" in
        -*) ;;
        *) URL_F="$arg"; break ;;
      esac
    done
    do_formats "$URL_F"
    ;;
  mp3|mp4)
    FMT="$1"
    URL="$2"
    shift 2 2>/dev/null || shift $#
    do_dl "$FMT" "$URL" "false" "$@"
    ;;
  playlist)
    URL="$2"
    shift 2 2>/dev/null || shift $#
    FMT="${1:-mp4}"
    case "$1" in
      mp3|mp4) shift ;;
      *) FMT="mp4" ;;
    esac
    do_dl "$FMT" "$URL" "true" "$@"
    ;;
  http://*|https://*)
    do_dl "mp4" "$1" "false"
    ;;
  help|-h|--help|"")
    usage
    ;;
  *)
    echo "perintah '$1' tidak dikenal"
    usage
    exit 1
    ;;
esac
