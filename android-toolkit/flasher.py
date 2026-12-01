"""Explicitly targeted ADB and fastboot operations."""

from pathlib import Path


def reboot(device, mode, run):
    if device.transport != "adb" or device.state != "device":
        raise RuntimeError("An authorized ADB device is required.")
    commands = {"system": [], "recovery": ["recovery"], "bootloader": ["bootloader"],
                "fastbootd": ["fastboot"], "download": ["download"]}
    run(["adb", "-s", device.serial, "reboot"] + commands[mode])


def unlock(device, run):
    if device.transport != "fastboot":
        raise RuntimeError("Unlock requires a selected fastboot device. Samsung and token-based devices need manufacturer-specific procedures.")
    run(["fastboot", "-s", device.serial, "flashing", "unlock"])


def flash(device, partition, image, disable_verity, run):
    if device.transport != "fastboot":
        raise RuntimeError("Flashing is only supported for explicitly selected fastboot devices.")
    if partition not in {"boot", "init_boot", "vendor_boot", "recovery", "vbmeta"}:
        raise ValueError("Unsupported partition")
    if not Path(image).is_file() or Path(image).suffix.lower() != ".img":
        raise ValueError("Select an existing .img file")
    if disable_verity and partition != "vbmeta":
        raise ValueError("Verification flags are only applicable to vbmeta")
    args = ["fastboot", "-s", device.serial]
    if disable_verity:
        args += ["--disable-verity", "--disable-verification"]
    run(args + ["flash", partition, image])
