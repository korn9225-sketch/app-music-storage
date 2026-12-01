"""Release downloads and safe, bounded extraction of boot images."""

import os
import re
import shutil
import tarfile
import tempfile
import zipfile
from pathlib import Path

import requests

from backup_manager import safe_name

ROOT = Path(__file__).resolve().parent
RELEASES = {
    "SukiSU-Ultra": ("SukiSU-Ultra/SukiSU-Ultra", r".*\.apk$"),
    "KernelSU": ("tiann/KernelSU", r".*\.apk$"),
    "KernelSU-Next": ("KernelSU-Next/KernelSU-Next", r"(?!.*spoofed).*\.apk$"),
    "Magisk": ("topjohnwu/Magisk", r"Magisk-v.*\.apk$"),
    "APatch": ("bmax121/APatch", r".*\.apk$"),
    "Play Integrity Fix": ("chiteroman/PlayIntegrityFix", r".*\.zip$"),
    "Tricky Store": ("5ec1cff/TrickyStore", r".*\.zip$"),
    "Zygisk Next": ("Dr-TSNG/ZygiskNext", r".*\.zip$"),
}
IMAGES = {"boot.img", "init_boot.img", "vendor_boot.img", "vbmeta.img"}
MAX_MEMBER = 8 * 1024**3
MAX_TOTAL = 24 * 1024**3


def download(tool, log, progress, abi=""):
    repo, pattern = RELEASES[tool]
    headers = {"Accept": "application/vnd.github+json", "User-Agent": "AndroidToolkit"}
    response = requests.get(f"https://api.github.com/repos/{repo}/releases/latest",
                            headers=headers, timeout=(10, 30))
    response.raise_for_status()
    release = response.json()
    matches = [a for a in release["assets"] if re.fullmatch(pattern, a["name"], re.I)]
    if tool == "SukiSU-Ultra" and len(matches) > 1 and abi:
        matches = [a for a in matches if f"-{abi}-" in a["name"]]
    if len(matches) != 1:
        raise RuntimeError(f"{tool}: expected one matching asset, found {len(matches)}; download manually.")
    asset = matches[0]
    name = asset["name"]
    if Path(name).name != name or name in (".", ".."):
        raise RuntimeError("Invalid asset filename")
    destination = ROOT / "root_files" / safe_name(tool)
    destination.mkdir(parents=True, exist_ok=True)
    target = destination / name
    with requests.get(asset["browser_download_url"], stream=True, timeout=(10, 60)) as data:
        data.raise_for_status()
        total = int(data.headers.get("content-length", 0))
        written = 0
        with tempfile.NamedTemporaryFile(dir=destination, delete=False) as tmp:
            temp_name = tmp.name
            try:
                for chunk in data.iter_content(1024 * 128):
                    tmp.write(chunk)
                    written += len(chunk)
                    if total:
                        progress(int(written * 100 / total))
                if total and written != total:
                    raise RuntimeError("Incomplete download")
                tmp.flush()
                os.replace(temp_name, target)
            finally:
                if os.path.exists(temp_name):
                    os.unlink(temp_name)
    log(f"Downloaded {target}. Verify the upstream release and signature before use.")


def extract(archive, codename, build, log):
    if not codename or not build:
        raise ValueError("Codename and build are required.")
    output = ROOT / "extracted_images" / f"{safe_name(codename)}_{safe_name(build)}"
    output.mkdir(parents=True, exist_ok=True)
    found = set()
    budget = [0]
    with tempfile.TemporaryDirectory() as temp_dir:
        staging = Path(temp_dir)

        def copy_member(stream, size, target):
            budget[0] += size
            if size > MAX_MEMBER or budget[0] > MAX_TOTAL:
                raise RuntimeError("Archive exceeds extraction safety limits")
            with target.open("wb") as dest:
                shutil.copyfileobj(stream, dest, length=1024 * 1024)

        def walk(path, depth):
            if depth > 3:
                raise RuntimeError("Archive nesting exceeds safety limit")
            if zipfile.is_zipfile(path):
                with zipfile.ZipFile(path) as z:
                    for entry in z.infolist():
                        if entry.is_dir():
                            continue
                        name = Path(entry.filename).name
                        nested = name.lower().endswith(".zip")
                        if name not in IMAGES and not nested:
                            continue
                        with z.open(entry) as src:
                            handle(src, entry.file_size, name, nested, depth)
            elif tarfile.is_tarfile(path):
                with tarfile.open(path, "r:*") as tar:
                    for entry in tar:
                        if not entry.isfile():
                            continue
                        name = Path(entry.name).name
                        nested = name.lower().endswith(".zip")
                        if name not in IMAGES and not nested:
                            continue
                        stream = tar.extractfile(entry)
                        if stream is not None:
                            with stream:
                                handle(stream, entry.size, name, nested, depth)
            else:
                raise RuntimeError("Unsupported or invalid archive")

        def handle(stream, size, name, nested, depth):
            if name in IMAGES:
                if name in found or (output / name).exists():
                    raise RuntimeError(f"Duplicate or existing image: {name}; choose a clean output directory")
                copy_member(stream, size, staging / name)
                found.add(name)
            elif nested:
                with tempfile.NamedTemporaryFile(dir=staging) as tmp:
                    copy_member(stream, size, Path(tmp.name))
                    walk(tmp.name, depth + 1)

        walk(archive, 0)
        if not found:
            raise RuntimeError("No supported images found (payload.bin and Samsung LZ4 are not decoded).")
        for name in sorted(found):
            shutil.copyfile(staging / name, output / name)
            log(f"Extracted {output / name}")
    return output
