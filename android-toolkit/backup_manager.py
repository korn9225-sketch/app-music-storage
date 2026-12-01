"""Best-effort exports; Android may deny access even when ADB is authorized."""

import json
import re
import shutil
import subprocess
from datetime import datetime
from pathlib import Path


def safe_name(value):
    return re.sub(r"[^A-Za-z0-9._-]+", "_", value or "unknown").strip("._") or "unknown"


def capture(args):
    result = subprocess.run(args, capture_output=True, text=True, timeout=60, check=False)
    if result.returncode:
        raise RuntimeError(f"{args[0]} failed: {result.stderr.strip() or result.stdout.strip()}")
    return result.stdout


def backup(device, modules, run, log):
    adb = ["adb", "-s", device.serial]
    props = device.properties
    base = Path.home() / "Android_Backups"
    base.mkdir(parents=True, exist_ok=True)
    df = capture(adb + ["shell", "df", "-k", "/data"]).splitlines()
    try:
        used = int(df[-1].split()[2]) * 1024
    except (IndexError, ValueError):
        raise RuntimeError("Cannot determine phone storage usage; backup not started.")
    if shutil.disk_usage(base).free < used:
        raise RuntimeError(f"Insufficient disk space: phone reports {used} bytes used.")
    name = "_".join((safe_name(props.get("ro.product.manufacturer")),
                     safe_name(props.get("ro.product.device")),
                     datetime.now().strftime("%Y%m%d_%H%M%S_%f")))
    root = base / name
    root.mkdir(mode=0o700)
    failures = []

    def attempt(label, action):
        try:
            action()
        except (OSError, RuntimeError, subprocess.SubprocessError) as exc:
            failures.append(f"{label}: {exc}")
            log(f"FAILED {label}: {exc}")

    log(f"Backup directory: {root}")
    if "storage" in modules:
        storage = root / "Storage"
        storage.mkdir()
        # ADB's remote shell parses arguments; quote the fixed find expression.
        listing = capture(adb + ["shell", "find", "/sdcard/", "-mindepth", "1",
                                 "-maxdepth", "1", "-print"])
        entries = listing.splitlines()
        if "/sdcard/Android" in entries:
            entries.remove("/sdcard/Android")
            try:
                entries.extend(capture(adb + ["shell", "find", "/sdcard/Android",
                                              "-mindepth", "1", "-maxdepth", "1", "-print"]).splitlines())
            except (OSError, RuntimeError, subprocess.SubprocessError) as exc:
                failures.append(f"Android directory enumeration: {exc}")
        for remote in entries:
            if not remote.startswith("/sdcard/"):
                failures.append(f"Unexpected storage entry: {remote!r}")
                continue
            destination = storage
            if remote.startswith("/sdcard/Android/"):
                destination = storage / "Android"
                destination.mkdir(exist_ok=True)
            attempt(remote, lambda p=remote, d=destination: run(adb + ["pull", p, str(d)]))
    if "apps" in modules:
        apk_dir = root / "APKs"
        apk_dir.mkdir()
        packages = capture(adb + ["shell", "pm", "list", "packages", "-f", "-3"])
        (root / "installed_apps.txt").write_text(packages, encoding="utf-8")
        for line in packages.splitlines():
            package = line.rsplit("=", 1)[-1]
            if not re.fullmatch(r"[A-Za-z0-9_.]+", package):
                failures.append(f"Invalid package entry: {line}")
                continue
            def export_package(pkg=package):
                paths = capture(adb + ["shell", "pm", "path", pkg])
                remote_paths = [line[8:] for line in paths.splitlines() if line.startswith("package:")]
                if not remote_paths:
                    raise RuntimeError("No APK paths returned")
                directory = apk_dir / pkg
                directory.mkdir()
                for path in remote_paths:
                    run(adb + ["pull", path, str(directory)])
            attempt(package, export_package)
    if "userdata" in modules:
        directory = root / "UserData"
        directory.mkdir()
        for name, uri in (("contacts", "content://contacts/phones/"),
                          ("calls", "content://call_log/calls"),
                          ("sms", "content://sms/")):
            def export_provider(n=name, u=uri):
                text = capture(adb + ["shell", "content", "query", "--uri", u])
                if "exception" in text.lower() or "permission denial" in text.lower():
                    raise RuntimeError(text.strip())
                (directory / f"{n}.txt").write_text(text, encoding="utf-8")
            attempt(name, export_provider)
    if "settings" in modules:
        directory = root / "SystemConfig"
        directory.mkdir()
        for name, command in (("system", ["settings", "list", "system"]),
                              ("secure", ["settings", "list", "secure"]),
                              ("global", ["settings", "list", "global"]),
                              ("connectivity", ["dumpsys", "connectivity"]),
                              ("wifi", ["dumpsys", "wifi"]),
                              ("bluetooth", ["dumpsys", "bluetooth_manager"])):
            attempt(name, lambda n=name, c=command: (directory / f"{n}.txt").write_text(
                capture(adb + ["shell"] + c), encoding="utf-8"))
    (root / "backup_status.json").write_text(json.dumps({"failures": failures}, indent=2), encoding="utf-8")
    if failures:
        raise RuntimeError(f"Backup incomplete ({len(failures)} failures). Review {root / 'backup_status.json'}")
    log("Backup exports completed. Check their contents before unlocking.")
    return root
