"""Susun payload system-wide Faa YTDownloader (FYDL) dari bins/ milik FaaDL-Standalone.

Dua varian modul (id sama: faadl, jadi saling menggantikan):
  full      -> system/          : ffmpeg + Python 3.15 bundel + yt-dlp + QuickJS + CLI fdl
  terpisah  -> system-terpisah/ : ffmpeg + yt-dlp + QuickJS + CLI fdl (tanpa Python;
                                   faadl-python mencari Python eksternal dari modul
                                   Faa-Python / Magisk-Python / Termux)

Jalankan dari root modul:
    python prepare_payload.py            # rakitan full + terpisah
    python prepare_payload.py full
    python prepare_payload.py terpisah
"""
import os
import shutil
import sys
import zipfile

ROOT = os.path.dirname(os.path.abspath(__file__))
BINS = os.path.normpath(os.path.join(ROOT, "..", "FaaDL-Standalone", "bins"))
FDL_SH = os.path.join(ROOT, "fdl.sh")

WRAPPER_64 = """#!/system/bin/sh
# faadl-python - wrapper Python 3.15 bundel (FYDL, arm64)
export PYTHONHOME=/system/lib64/faadl
export LD_LIBRARY_PATH=/system/lib64/faadl/lib/python3.15/lib-dynload:/system/lib64/faadl${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}
export SSL_CERT_DIR=/system/etc/security/cacerts
export SSL_CERT_FILE=/system/lib64/faadl/etc/tls/cert.pem
export PIP_ROOT_USER_ACTION=ignore
exec /system/bin/faadl-python3.15 "$@"
"""

WRAPPER_EXT = """#!/system/bin/sh
# faadl-python - wrapper Python eksternal (FYDL edisi Terpisah, arm64)
# Mencari Python dari modul Faa-Python (3.15) / Magisk-Python (3.14) / Termux.
find_py() {
  for p in /system/bin/python3 /system/bin/python3.15 /system/bin/python3.14 /system/bin/python; do
    [ -x "$p" ] && { echo "$p"; return 0; }
  done
  for p in "$PREFIX/bin/python3" /data/data/com.termux/files/usr/bin/python3 /data/data/com.termux/files/usr/bin/python; do
    [ -n "$p" ] && [ -x "$p" ] && { echo "$p"; return 0; }
  done
  return 1
}

PY="$(find_py)" || {
  echo "faadl-python: Python eksternal tidak ditemukan." >&2
  echo "Edisi Terpisah butuh modul Faa-Python (3.15) / Magisk-Python (3.14)," >&2
  echo "atau Termux + python. Pasang salah satunya lalu coba lagi." >&2
  exit 127
}

case "$PY" in
  /system/bin/python3.15)
    export PYTHONHOME=/system/lib64
    export LD_LIBRARY_PATH=/system/lib64/lib/python3.15/lib-dynload:/system/lib64${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}
    ;;
  /system/bin/python3.14)
    export PYTHONHOME=/system/lib64
    export LD_LIBRARY_PATH=/system/lib64/lib/python3.14/lib-dynload:/system/lib64${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}
    ;;
  */com.termux/*)
    _tp="${PY%/bin/python*}"
    export PREFIX="$_tp"
    export LD_LIBRARY_PATH="$_tp/lib${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
    ;;
esac

export SSL_CERT_DIR=/system/etc/security/cacerts
export PIP_ROOT_USER_ACTION=ignore
exec "$PY" "$@"
"""

WRAPPER_FFMPEG = """#!/system/bin/sh
# faadl-ffmpeg - wrapper agar libc++ pendamping ketemu linker
export LD_LIBRARY_PATH=/system/lib64/faadl${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}
exec /system/bin/faadl-ffmpeg.bin "$@"
"""


def put(src, dst, exec_ok=False):
    if not os.path.isfile(src):
        raise SystemExit("file sumber tidak ada: " + src)
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    shutil.copyfile(src, dst)
    if exec_ok:
        os.chmod(dst, 0o755)


def put_text(text, dst):
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    with open(dst, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)
    os.chmod(dst, 0o755)


def copytree(src, dst):
    if os.path.isdir(dst):
        shutil.rmtree(dst)
    shutil.copytree(src, dst)


def write_common(out):
    """Binary yang sama untuk kedua varian: ffmpeg, yt-dlp, QuickJS, CLI fdl."""
    b = os.path.join(BINS, "arm64")
    sysbin = os.path.join(out, "bin")
    syslib = os.path.join(out, "lib64", "faadl")

    # ffmpeg + libc++ pendamping (dipakai juga oleh varian Terpisah).
    put(os.path.join(b, "ffmpeg"), os.path.join(sysbin, "faadl-ffmpeg.bin"), True)
    put_text(WRAPPER_FFMPEG, os.path.join(sysbin, "faadl-ffmpeg"))
    put(os.path.join(b, "fflib", "libc++_shared.so"),
        os.path.join(syslib, "libc++_shared.so"))

    put(os.path.join(BINS, "common", "yt-dlp"),
        os.path.join(sysbin, "faadl-ytdlp"), True)
    put(os.path.join(b, "py", "libqjs.so"),
        os.path.join(sysbin, "faadl-qjs"), True)
    shutil.copyfile(FDL_SH, os.path.join(sysbin, "fdl"))
    os.chmod(os.path.join(sysbin, "fdl"), 0o755)
    return sysbin, syslib


def build_full():
    out = os.path.join(ROOT, "system")
    if os.path.isdir(out):
        shutil.rmtree(out)
    b = os.path.join(BINS, "arm64")
    sysbin, syslib = write_common(out)

    put(os.path.join(b, "faapy", "bin", "python3.15"),
        os.path.join(sysbin, "faadl-python3.15"), True)
    put_text(WRAPPER_64, os.path.join(sysbin, "faadl-python"))
    copytree(os.path.join(b, "faapy", "lib64"), syslib)
    # copytree mengganti isi lib64/faadl; kembalikan libc++ pendamping ffmpeg.
    put(os.path.join(b, "fflib", "libc++_shared.so"),
        os.path.join(syslib, "libc++_shared.so"))

    # Bundel CA sendiri (system CA store tak bisa dipakai openssl di semua ROM).
    certzip = os.path.join(b, "py", "stdlib.zip")
    try:
        z = zipfile.ZipFile(certzip)
        cert = z.read("usr/etc/tls/cert.pem")
        z.close()
        cdst = os.path.join(syslib, "etc", "tls", "cert.pem")
        os.makedirs(os.path.dirname(cdst), exist_ok=True)
        with open(cdst, "wb") as f:
            f.write(cert)
        print("  cert.pem %d KB" % (len(cert) // 1024), flush=True)
    except Exception as e:
        print("  ! cert.pem gagal: %s" % e, flush=True)
    return out


def build_terpisah():
    out = os.path.join(ROOT, "system-terpisah")
    if os.path.isdir(out):
        shutil.rmtree(out)
    sysbin, syslib = write_common(out)
    put_text(WRAPPER_EXT, os.path.join(sysbin, "faadl-python"))
    # Tanpa Python bundel: hanya libc++_shared.so yang ikut di lib64/faadl.
    keep = os.path.join(syslib, "libc++_shared.so")
    if not os.path.isfile(keep):
        raise SystemExit("libc++_shared.so tidak ada di " + syslib)
    return out


def summarize(out):
    total = 0
    nfiles = 0
    for dp, _, fns in os.walk(out):
        for f in fns:
            total += os.path.getsize(os.path.join(dp, f))
            nfiles += 1
    print("%s: %d file, %d KB" % (os.path.basename(out), nfiles, total // 1024), flush=True)


def main():
    arg = (sys.argv[1] if len(sys.argv) > 1 else "all").lower()
    if arg in ("all", "full"):
        summarize(build_full())
    if arg in ("all", "terpisah"):
        summarize(build_terpisah())
    if arg not in ("all", "full", "terpisah"):
        raise SystemExit("Pakai: python prepare_payload.py [all|full|terpisah]")
    print("SELESAI payload.", flush=True)


if __name__ == "__main__":
    main()
