"""Device discovery and read-only profiling."""

import re
import shutil
import subprocess
import threading
from dataclasses import dataclass, field

from PyQt6.QtCore import QThread, pyqtSignal

DEVICE_LOCK = threading.Lock()


@dataclass
class Device:
    transport: str
    serial: str
    state: str
    properties: dict[str, str] = field(default_factory=dict)

    @property
    def label(self):
        model = self.properties.get("ro.product.model", "")
        return f"{self.transport}: {self.serial} {model} ({self.state})"


PROPERTIES = (
    "ro.product.manufacturer", "ro.product.brand", "ro.product.model",
    "ro.product.device", "ro.product.vendor.device", "ro.build.version.release",
    "ro.build.version.sdk", "ro.build.version.security_patch", "ro.build.display.id",
    "ro.build.id", "ro.boot.slot_suffix", "ro.boot.flash.locked",
    "ro.product.cpu.abi", "ro.build.ab_update",
)


def probe(args, timeout=8):
    return subprocess.run(args, capture_output=True, text=True, timeout=timeout, check=False)


def discover():
    devices = []
    errors = []
    if shutil.which("adb"):
        result = probe(["adb", "devices"])
        if result.returncode:
            errors.append(f"adb: {result.stderr.strip()}")
        for line in result.stdout.splitlines()[1:]:
            parts = line.split()
            if len(parts) < 2:
                continue
            device = Device("adb", parts[0], parts[1])
            if device.state == "device":
                result = probe(["adb", "-s", device.serial, "shell", "getprop"])
                if result.returncode:
                    errors.append(f"{device.serial}: getprop failed: {result.stderr.strip()}")
                else:
                    device.properties = dict(re.findall(r"^\[([^]]+)\]: \[([^]]*)\]$", result.stdout, re.M))
                kernel = probe(["adb", "-s", device.serial, "shell", "uname", "-r"])
                if kernel.returncode == 0:
                    device.properties["kernel"] = kernel.stdout.strip()
            devices.append(device)
    if shutil.which("fastboot"):
        result = probe(["fastboot", "devices"])
        if result.returncode:
            errors.append(f"fastboot: {result.stderr.strip()}")
        for line in result.stdout.splitlines():
            parts = line.split()
            if len(parts) >= 2:
                device = Device("fastboot", parts[0], parts[1])
                for key in ("product", "current-slot", "unlocked"):
                    value = probe(["fastboot", "-s", device.serial, "getvar", key])
                    match = re.search(rf"^{re.escape(key)}:\s*(.+)$", value.stdout + value.stderr, re.M)
                    if value.returncode == 0 and match:
                        device.properties[key] = match.group(1).strip()
                devices.append(device)
    if shutil.which("heimdall"):
        result = probe(["heimdall", "detect"])
        if result.returncode == 0 and "detected" in result.stdout.lower():
            devices.append(Device("heimdall", "unaddressable", "detected"))
    return devices, errors


class DevicePoller(QThread):
    updated = pyqtSignal(object, object)

    def run(self):
        while not self.isInterruptionRequested():
            try:
                with DEVICE_LOCK:
                    self.updated.emit(*discover())
            except (OSError, subprocess.SubprocessError) as exc:
                self.updated.emit([], [str(exc)])
            for _ in range(30):
                if self.isInterruptionRequested():
                    return
                self.msleep(100)
