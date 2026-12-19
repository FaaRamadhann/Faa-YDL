"""Ambil Python 3.15 arm64 dari modul Faa-Python milik sendiri.
Sumber: faapython-3.15.3-arm64-Magisk.zip (GitHub FaaRamadhann/Faa-Python).
Hasil di bins/arm64/faapy/{bin,lib64} (siap di-bundle ke assets/faapy/).
"""
import os
import shutil
import urllib.request
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BINS = os.path.join(ROOT, "bins")
TMP = os.path.join(BINS, "_tmp")
ZIP_URL = ("https://github.com/FaaRamadhann/Faa-Python"
           "/releases/download/v3.15.3/faapython-3.15.3-arm64-Magisk.zip")
ZIP_PATH = os.path.join(TMP, "faapython-3.15.3-arm64-Magisk.zip")
DEST = os.path.join(BINS, "arm64", "faapy")

# Header include/ dan wheel pip tidak dibutuhkan untuk runtime yt-dlp.
SKIP_SUBSTR = ("ensurepip/_bundled", "__pycache__", "system/lib64/include/")


def main():
    os.makedirs(TMP, exist_ok=True)
    if not os.path.exists(ZIP_PATH):
        print("DL faapython...", flush=True)
        req = urllib.request.Request(ZIP_URL, headers={"User-Agent": "FaaDL/1.0"})
        with urllib.request.urlopen(req, timeout=300) as r, open(ZIP_PATH, "wb") as f:
            while True:
                b = r.read(1 << 20)
                if not b:
                    break
                f.write(b)
    print(f"zip: {os.path.getsize(ZIP_PATH) // 1024} KB", flush=True)
    # Bersihkan hasil versi lama supaya tidak tercampur stdlib 3.14/3.15.
    if os.path.isdir(DEST):
        shutil.rmtree(DEST)
    z = zipfile.ZipFile(ZIP_PATH)
    n = 0
    total = 0
    for name in z.namelist():
        if not (name.startswith("system/bin/") or name.startswith("system/lib64/")):
            continue
        if name.endswith("/"):
            continue
        if any(s in name for s in SKIP_SUBSTR):
            continue
        rel = name[len("system/"):]  # bin/... atau lib64/...
        out = os.path.join(DEST, *rel.split("/"))
        os.makedirs(os.path.dirname(out), exist_ok=True)
        with z.open(name) as s, open(out, "wb") as f:
            f.write(s.read())
        if name.startswith("system/bin/"):
            os.chmod(out, 0o755)
        n += 1
        total += os.path.getsize(out)
    print(f"SELESAI faapy: {n} file, total {total // 1024} KB di {DEST}", flush=True)


if __name__ == "__main__":
    main()
