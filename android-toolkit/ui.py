"""Qt interface for the Android toolkit."""

import shlex
import shutil
import subprocess
from pathlib import Path

from PyQt6.QtCore import QThread, pyqtSignal
from PyQt6.QtWidgets import (
    QCheckBox, QComboBox, QFileDialog, QFormLayout, QHBoxLayout, QInputDialog,
    QLabel, QLineEdit, QMainWindow, QMessageBox, QPlainTextEdit, QProgressBar,
    QPushButton, QTabWidget, QVBoxLayout, QWidget,
)

import backup_manager
import fetcher
import flasher
from device_manager import DEVICE_LOCK, DevicePoller, PROPERTIES


class Job(QThread):
    log = pyqtSignal(str)
    progress = pyqtSignal(int)
    result = pyqtSignal(str)

    def __init__(self, action):
        super().__init__()
        self.action = action

    def command(self, args):
        self.log.emit("$ " + shlex.join(args))
        process = subprocess.Popen(args, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                   text=True, errors="replace", bufsize=1)
        assert process.stdout is not None
        for line in process.stdout:
            self.log.emit(line.rstrip())
        process.stdout.close()
        if process.wait():
            raise RuntimeError(f"Command failed with exit code {process.returncode}")

    def run(self):
        try:
            with DEVICE_LOCK:
                self.action(self)
        except Exception as exc:
            self.result.emit(f"FAILED: {exc}")
        else:
            self.result.emit("Operation finished.")


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Android Backup Toolkit")
        self.resize(1000, 800)
        self.devices = []
        self.job = None
        root = QWidget()
        layout = QVBoxLayout(root)
        self.setCentralWidget(root)
        status = " | ".join(f"{name}: {'available' if shutil.which(name) else 'missing'}"
                            for name in ("adb", "fastboot", "heimdall"))
        layout.addWidget(QLabel(status))
        self.selector = QComboBox()
        self.selector.currentIndexChanged.connect(self.show_device)
        layout.addWidget(self.selector)
        self.tabs = QTabWidget()
        layout.addWidget(self.tabs)
        self.profile = QPlainTextEdit()
        self.profile.setReadOnly(True)
        self.build_backup_tab()
        self.build_fetch_tab()
        self.build_flash_tab()
        self.build_restore_tab()
        layout.addWidget(QLabel("Command and operation log"))
        self.console = QPlainTextEdit()
        self.console.setReadOnly(True)
        self.console.setStyleSheet("background: #151515; color: #dddddd; font-family: monospace;")
        self.console.document().setMaximumBlockCount(10000)
        layout.addWidget(self.console, 1)
        self.poller = DevicePoller()
        self.poller.updated.connect(self.update_devices)
        self.poller.start()

    def tab(self, title):
        widget = QWidget()
        layout = QVBoxLayout(widget)
        self.tabs.addTab(widget, title)
        return layout

    def button(self, layout, label, callback):
        button = QPushButton(label)
        button.clicked.connect(callback)
        layout.addWidget(button)
        return button

    def build_backup_tab(self):
        layout = self.tab("1. Device & Backup")
        layout.addWidget(self.profile)
        self.backup_checks = {}
        for key, label in (("storage", "Shared storage"), ("apps", "Third-party APKs"),
                           ("userdata", "Contacts / calls / SMS"), ("settings", "System configuration")):
            check = QCheckBox(label)
            check.setChecked(True)
            self.backup_checks[key] = check
            layout.addWidget(check)
        self.button(layout, "Start selected backup", self.start_backup)
        self.button(layout, "Legacy ADB backup", self.legacy_backup)

    def build_fetch_tab(self):
        layout = self.tab("2. Fetch & Extract Files")
        self.tool_checks = {}
        for name in fetcher.RELEASES:
            check = QCheckBox(name)
            self.tool_checks[name] = check
            layout.addWidget(check)
        self.progress = QProgressBar()
        layout.addWidget(self.progress)
        self.button(layout, "Download selected latest releases", self.download)
        form = QFormLayout()
        self.codename = QLineEdit()
        self.build = QLineEdit()
        form.addRow("Archive codename", self.codename)
        form.addRow("Archive build", self.build)
        layout.addLayout(form)
        self.button(layout, "Extract archive images", self.extract)
        layout.addWidget(QLabel("Verify firmware model, region and build independently before flashing."))

    def build_flash_tab(self):
        layout = self.tab("3. Unlock & Flash")
        layout.addWidget(QLabel("Unlocking usually erases data. Flashing an incompatible image can brick a device."))
        for mode in ("system", "recovery", "bootloader", "fastbootd", "download"):
            self.button(layout, f"Reboot to {mode}", lambda _, m=mode: self.reboot(m))
        self.button(layout, "Unlock bootloader", self.unlock)
        self.partition = QComboBox()
        self.partition.addItems(["boot", "init_boot", "vendor_boot", "recovery", "vbmeta"])
        layout.addWidget(self.partition)
        self.verity = QCheckBox("Disable verity and verification (vbmeta only)")
        layout.addWidget(self.verity)
        self.button(layout, "Select and flash image", self.flash)
        layout.addStretch()

    def build_restore_tab(self):
        layout = self.tab("4. Restore & Push Modules")
        self.button(layout, "Push selected APKs / ZIPs to Download", self.push_files)
        self.button(layout, "Reinstall backed-up APKs", self.restore_apps)
        self.button(layout, "Restore shared storage directory", self.restore_storage)
        layout.addWidget(QLabel("Exports of contacts, SMS and settings cannot be automatically restored."))
        layout.addStretch()

    def update_devices(self, devices, errors):
        current = self.selected()
        key = (current.transport, current.serial) if current else None
        self.devices = devices
        self.selector.blockSignals(True)
        self.selector.clear()
        for device in devices:
            self.selector.addItem(device.label)
        selected = next((i for i, d in enumerate(devices) if (d.transport, d.serial) == key), 0)
        self.selector.setCurrentIndex(selected if devices else -1)
        self.selector.blockSignals(False)
        self.show_device()
        for error in errors:
            self.console.appendPlainText(error)

    def selected(self):
        index = self.selector.currentIndex()
        return self.devices[index] if 0 <= index < len(self.devices) else None

    def show_device(self):
        device = self.selected()
        if not device:
            self.profile.setPlainText("No device detected.")
            return
        props = device.properties
        keys = PROPERTIES + ("kernel", "product", "current-slot", "unlocked")
        self.profile.setPlainText("\n".join(f"{key}: {props.get(key) or 'unknown'}" for key in keys))

    def adb_device(self):
        device = self.selected()
        if not device or device.transport != "adb" or device.state != "device":
            QMessageBox.warning(self, "Device", "Select an authorized ADB device.")
            return None
        return device

    def start(self, action):
        if self.job and self.job.isRunning():
            QMessageBox.warning(self, "Busy", "Wait for the current operation to finish.")
            return
        self.job = Job(action)
        self.job.log.connect(self.console.appendPlainText)
        self.job.progress.connect(self.progress.setValue)
        self.job.result.connect(self.console.appendPlainText)
        self.job.result.connect(self.operation_result)
        self.job.start()

    def operation_result(self, message):
        if message.startswith("FAILED:"):
            QMessageBox.warning(self, "Operation failed", message)

    def start_backup(self):
        device = self.adb_device()
        modules = {key for key, check in self.backup_checks.items() if check.isChecked()}
        if device and modules:
            self.start(lambda job: backup_manager.backup(device, modules, job.command, job.log.emit))

    def legacy_backup(self):
        device = self.adb_device()
        if not device:
            return
        path, _ = QFileDialog.getSaveFileName(self, "Save legacy backup", str(Path.home() / "full_adb_backup.ab"), "ADB backup (*.ab)")
        if path:
            self.start(lambda job: job.command(["adb", "-s", device.serial, "backup", "-apk", "-shared", "-all", "-f", path]))

    def download(self):
        tools = [name for name, check in self.tool_checks.items() if check.isChecked()]
        if tools:
            device = self.selected()
            abi = device.properties.get("ro.product.cpu.abi", "") if device else ""
            def execute(job):
                for name in tools:
                    job.progress.emit(0)
                    fetcher.download(name, job.log.emit, job.progress.emit, abi)
            self.start(execute)

    def extract(self):
        path, _ = QFileDialog.getOpenFileName(self, "Select factory archive")
        if path:
            codename, build = self.codename.text(), self.build.text()
            self.start(lambda job: fetcher.extract(path, codename, build, job.log.emit))

    def confirm(self, title, text, word):
        value, ok = QInputDialog.getText(self, title, text + f"\nType {word} to continue:")
        return ok and value == word

    def reboot(self, mode):
        device = self.adb_device()
        if device:
            self.start(lambda job: flasher.reboot(device, mode, job.command))

    def unlock(self):
        device = self.selected()
        if not device:
            return
        if self.confirm("Unlock bootloader", "This can erase all device data. Samsung, Xiaomi and Motorola may require manufacturer-specific steps.", "UNLOCK"):
            self.start(lambda job: flasher.unlock(device, job.command))

    def flash(self):
        device = self.selected()
        if not device:
            return
        path, _ = QFileDialog.getOpenFileName(self, "Select exact matching image", filter="Images (*.img)")
        partition = self.partition.currentText()
        verity = self.verity.isChecked()
        if path and self.confirm("Flash image", f"Flash {path} to {partition} on {device.serial}? Incorrect firmware can brick the device.", "FLASH"):
            self.start(lambda job: flasher.flash(device, partition, path, verity, job.command))

    def push_files(self):
        device = self.adb_device()
        if not device:
            return
        paths, _ = QFileDialog.getOpenFileNames(self, "Select modules and managers", filter="Android files (*.zip *.apk)")
        if paths:
            def execute(job):
                for path in paths:
                    job.command(["adb", "-s", device.serial, "push", path, "/sdcard/Download/"])
            self.start(execute)

    def restore_apps(self):
        device = self.adb_device()
        if not device:
            return
        directory = QFileDialog.getExistingDirectory(self, "Select backup APKs directory")
        if directory:
            def execute(job):
                packages = sorted(path for path in Path(directory).iterdir() if path.is_dir())
                if not packages:
                    raise RuntimeError("No backed-up package directories found.")
                for package in packages:
                    apks = sorted(str(path) for path in package.glob("*.apk"))
                    if not apks:
                        raise RuntimeError(f"No APKs found for {package.name}")
                    job.command(["adb", "-s", device.serial, "install-multiple" if len(apks) > 1 else "install"] + apks)
            self.start(execute)

    def restore_storage(self):
        device = self.adb_device()
        if not device:
            return
        directory = QFileDialog.getExistingDirectory(self, "Select backed-up Storage directory")
        if directory and self.confirm("Restore storage", "Existing files on the device may be overwritten.", "RESTORE"):
            def execute(job):
                for path in sorted(Path(directory).iterdir()):
                    job.command(["adb", "-s", device.serial, "push", str(path), "/sdcard/"])
            self.start(execute)

    def closeEvent(self, event):
        if self.job and self.job.isRunning():
            QMessageBox.warning(self, "Busy", "Wait for the running operation to finish before closing.")
            event.ignore()
            return
        self.poller.requestInterruption()
        self.poller.wait()
        event.accept()
