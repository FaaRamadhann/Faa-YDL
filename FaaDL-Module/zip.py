#!/usr/bin/env python3
"""
zip.py - pack Faa-DL-Module menjadi zip Magisk (anti-bug backslash).
Basis: ex-zip.py (Example-Build).

Dua varian modul (id sama: faadl):
    full      -> pakai system/          (Python 3.15 terbundel)
    terpisah  -> pakai system-terpisah/ (tanpa Python; butuh Python eksternal)

Cara pakai (dari root modul):
    python zip.py                              # full -> build/faadl-v<version>.zip
    python zip.py --variant terpisah           # -> build/faadl-terpisah-v<version>.zip
    python zip.py -o rilis.zip                 # -> build/rilis.zip
    python zip.py --variant terpisah --no-version

Alur rilis lengkap:
    cd manager && build.bat          # hasilkan build/manager.apk
    cd .. && python zip.py           # full
    python zip.py --variant terpisah # terpisah
"""

from __future__ import annotations

import argparse
import pathlib
import re
import shutil
import sys
import zipfile

# ---------------- KONFIG ----------------
APP_NAME = "faadl"
VARIANTS = {
    "full": "system",
    "terpisah": "system-terpisah",
}
COMMON_REQUIRED = [
    "module.prop",
    "customize.sh",
    "service.sh",
    "uninstall.sh",
    "manager.apk",
    "system/bin/faadl-ffmpeg",
    "system/bin/faadl-ffmpeg.bin",
    "system/bin/faadl-python",
    "system/bin/faadl-ytdlp",
    "system/bin/faadl-qjs",
    "system/bin/fdl",
    "system/lib64/faadl/libc++_shared.so",
    "META-INF/com/google/android/update-binary",
    "META-INF/com/google/android/updater-script",
]
VARIANT_REQUIRED = {
    "full": [
        "system/bin/faadl-python3.15",
        "system/lib64/faadl/libpython3.15.so",
    ],
    "terpisah": [],
}
VARIANT_PROP_OVERRIDE = {
    "full": {},
    "terpisah": {
        "name": "Faa YTDownloader (FYDL) - Terpisah",
        "description": (
            "Download audio/video YouTube langsung ke /sdcard/Download/FaaDL. "
            "Edisi Terpisah: tanpa Python bundel (butuh modul Faa-Python 3.15 / "
            "Magisk-Python 3.14 atau Termux), sudah termasuk ffmpeg, yt-dlp, "
            "QuickJS, CLI fdl, + aplikasi manager FYDL (otomatis terinstall)."
        ),
    },
}

EXECUTABLES = {
    "customize.sh",
    "service.sh",
    "uninstall.sh",
    "META-INF/com/google/android/update-binary",
}

EXCLUDE_DIRS = {
    "temp", "__pycache__", ".git", ".hg", ".svn",
    "archive", "build", "manager",
    "system", "system-terpisah", "payload",
}
EXCLUDE_FILES = {
    ".DS_Store", "Thumbs.db",
    "zip.py", "prepare_payload.py", "fdl.sh",
    "ex-zip.py", "ex-build.py", "ex-build.bat",
    ".gitignore", ".gitattributes",
}
EXCLUDE_SUFFIXES = {".pyc", ".pyo", ".zip"}
# -------------- akhir KONFIG ------------

ROOT = pathlib.Path(__file__).resolve().parent


def read_version(module_dir: pathlib.Path) -> str:
    prop = module_dir / "module.prop"
    try:
        text = prop.read_text(encoding="utf-8")
    except OSError:
        return "1.0.0"
    m = re.search(r"^version\s*=\s*(.+?)\s*$", text, re.M)
    if not m:
        return "1.0.0"
    return m.group(1).lstrip("v").strip() or "1.0.0"


def variant_module_prop(module_dir: pathlib.Path, variant: str) -> bytes:
    text = (module_dir / "module.prop").read_text(encoding="utf-8")
    override = VARIANT_PROP_OVERRIDE.get(variant, {})
    for key, value in override.items():
        text = re.sub(r"^%s=.*$" % re.escape(key),
                      lambda _m, k=key, v=value: "%s=%s" % (k, v),
                      text, count=1, flags=re.M)
    return text.encode("utf-8")


def should_skip(path: pathlib.Path, module_dir: pathlib.Path) -> bool:
    rel = path.relative_to(module_dir)
    if any(part in EXCLUDE_DIRS for part in rel.parts):
        return True
    if path.is_file():
        if path.name in EXCLUDE_FILES:
            return True
        if path.name.startswith("session-"):
            return True
        if path.suffix in EXCLUDE_SUFFIXES:
            return True
    return False


def zip_info_for(path: pathlib.Path | None, arcname_posix: str,
                 is_dir: bool = False) -> zipfile.ZipInfo:
    zi = zipfile.ZipInfo(filename=arcname_posix)
    zi.compress_type = zipfile.ZIP_DEFLATED
    if is_dir:
        zi.filename += "/"
        zi.external_attr = (0o755 << 16) | 0x10
    else:
        # semua di system/bin harus executable (penting bila customize
        # dilewati installer: bit dari zip yang dipakai Magic Mount)
        if arcname_posix in EXECUTABLES or arcname_posix.startswith("system/bin/"):
            mode = 0o755
        else:
            mode = 0o644
        zi.external_attr = mode << 16
    return zi


def sync_manager_apk(module_dir: pathlib.Path) -> None:
    """Salin hasil build manager ke root modul bila lebih baru.

    Dua jalur build yang didukung:
      build/manager.apk                        (build.py / tanpa Gradle)
      build/outputs/apk/release/manager.apk    (gradlew assembleRelease)
    """
    cands = [module_dir / "manager" / "build" / "manager.apk",
             module_dir / "manager" / "build" / "outputs" / "apk" / "release" / "manager.apk"]
    srcs = [p for p in cands if p.is_file()]
    dst = module_dir / "manager.apk"
    if not srcs:
        return
    src = max(srcs, key=lambda p: p.stat().st_mtime)
    if not dst.is_file() or src.stat().st_mtime > dst.stat().st_mtime:
        shutil.copyfile(src, dst)
        print("sync: manager.apk (%d KB)" % (dst.stat().st_size // 1024))


def build(module_dir: pathlib.Path, out_zip: pathlib.Path,
          variant: str = "full") -> pathlib.Path:
    if not module_dir.is_dir():
        sys.exit("Module dir tidak ketemu: %s" % module_dir)
    if variant not in VARIANTS:
        sys.exit("Varian tidak dikenal: %s" % variant)
    sync_manager_apk(module_dir)

    sys_src = module_dir / VARIANTS[variant]
    if not sys_src.is_dir():
        sys.exit("Folder payload varian %s tidak ada: %s (jalankan prepare_payload.py)"
                 % (variant, sys_src))

    required_common = COMMON_REQUIRED + VARIANT_REQUIRED[variant]
    missing = []
    for rel in required_common:
        if rel.startswith("system/"):
            src = sys_src / rel[len("system/"):]
        else:
            src = module_dir / rel
        if not src.exists():
            missing.append(rel if rel.startswith("system/") else rel)
    if missing:
        sys.exit("File wajib hilang (%s): %s" % (variant, ", ".join(missing)))

    if variant == "terpisah":
        forbidden = [
            sys_src / "bin" / "faadl-python3.15",
            sys_src / "lib64" / "faadl" / "libpython3.15.so",
            sys_src / "lib64" / "faadl" / "lib" / "python3.15",
        ]
        leaked = [str(p.relative_to(sys_src)) for p in forbidden if p.exists()]
        if leaked:
            sys.exit("Payload Terpisah masih berisi Python bundel: " + ", ".join(leaked))

    out_zip = out_zip.resolve()
    entries: list[tuple[str, pathlib.Path | None, bool]] = []
    for p in sorted(module_dir.rglob("*")):
        if p.resolve() == out_zip:
            continue
        if should_skip(p, module_dir):
            continue
        arc = p.relative_to(module_dir).as_posix()
        entries.append((arc, p, p.is_dir()))
    for p in sorted(sys_src.rglob("*")):
        arc = "system/" + p.relative_to(sys_src).as_posix()
        entries.append((arc, p, p.is_dir()))

    out_zip.parent.mkdir(parents=True, exist_ok=True)
    if out_zip.exists():
        out_zip.unlink()

    with zipfile.ZipFile(out_zip, "w", zipfile.ZIP_DEFLATED) as zf:
        for arc, path, is_dir in entries:
            zi = zip_info_for(path, arc, is_dir)
            if arc == "module.prop":
                zf.writestr(zi, variant_module_prop(module_dir, variant))
            elif is_dir:
                zf.writestr(zi, "")
            else:
                zf.writestr(zi, path.read_bytes())

    with zipfile.ZipFile(out_zip) as zf:
        bad = [n for n in zf.namelist() if "\\" in n]
        if bad:
            sys.exit("ZIP cacat, ada backslash di entry: %s" % bad[:5])
        names = set(zf.namelist())
        must = ["module.prop", "customize.sh", "manager.apk",
                "META-INF/com/google/android/update-binary"]
        must += [r for r in COMMON_REQUIRED + VARIANT_REQUIRED[variant]
                 if not r.startswith("system/")]
        must += [r for r in COMMON_REQUIRED + VARIANT_REQUIRED[variant]
                 if r.startswith("system/")]
        for m in must:
            if m not in names:
                sys.exit("ZIP cacat, hilang: %s" % m)
        if any(n.startswith("system-terpisah/") for n in names):
            sys.exit("ZIP cacat: folder system-terpisah ikut terbawa")
        if variant == "terpisah":
            leaked = [n for n in names
                      if n in ("system/bin/faadl-python3.15",
                               "system/lib64/faadl/libpython3.15.so")
                      or n.startswith("system/lib64/faadl/lib/python3.15/")]
            if leaked:
                sys.exit("ZIP Terpisah masih berisi Python bundel: %s" % leaked[:3])
        prop_text = zf.read("module.prop").decode("utf-8")
        want_name = VARIANT_PROP_OVERRIDE.get(variant, {}).get("name")
        if want_name and ("name=" + want_name) not in prop_text:
            sys.exit("ZIP cacat: module.prop tidak memuat nama varian")
        # system/bin/* wajib executable
        for info in zf.infolist():
            if info.filename.startswith("system/bin/") and not info.is_dir():
                if ((info.external_attr >> 16) & 0o111) == 0:
                    sys.exit("ZIP cacat: %s tidak executable" % info.filename)

    return out_zip


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Pack Faa-DL-Module menjadi zip Magisk.")
    ap.add_argument("path", nargs="?", default=".",
                    help="Path module (default: folder script ini)")
    ap.add_argument("-o", "--output", default=None,
                    help="Nama file output di build/")
    ap.add_argument("--variant", choices=sorted(VARIANTS), default="full",
                    help="Varian modul: full (default) atau terpisah")
    ap.add_argument("--no-version", action="store_true",
                    help="Output build/faadl.zip tanpa versi")
    args = ap.parse_args(argv)

    module_dir = pathlib.Path(args.path).resolve()
    if args.path == ".":
        module_dir = ROOT

    outdir = module_dir / "build"
    outdir.mkdir(parents=True, exist_ok=True)
    version = read_version(module_dir)
    prefix = APP_NAME if args.variant == "full" else "%s-terpisah" % APP_NAME
    if args.output:
        out = pathlib.Path(args.output)
        out = out if out.is_absolute() else (outdir / out.name)
    elif args.no_version:
        out = outdir / ("%s.zip" % prefix)
    else:
        out = outdir / ("%s-v%s.zip" % (prefix, version))

    result = build(module_dir, out, args.variant)
    print("OK [%s]: %s (%.1f MB)" % (args.variant, result.name,
                                     result.stat().st_size / 1048576))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
