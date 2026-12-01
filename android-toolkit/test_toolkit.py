import io
import json
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch

import backup_manager
import fetcher
import flasher
from device_manager import Device


class ToolkitTests(unittest.TestCase):
    def test_extract_nested_zip_without_using_archive_paths(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            inner = io.BytesIO()
            with zipfile.ZipFile(inner, "w") as archive:
                archive.writestr("../../boot.img", b"boot")
            outer = root / "factory.zip"
            with zipfile.ZipFile(outer, "w") as archive:
                archive.writestr("image.zip", inner.getvalue())
            with patch.object(fetcher, "ROOT", root):
                result = fetcher.extract(outer, "device", "build", lambda _: None)
            self.assertEqual((result / "boot.img").read_bytes(), b"boot")
            self.assertFalse((root / "boot.img").exists())

    def test_extract_rejects_duplicate_images_without_publishing(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            archive_path = root / "images.zip"
            with zipfile.ZipFile(archive_path, "w") as archive:
                archive.writestr("one/boot.img", b"one")
                archive.writestr("two/boot.img", b"two")
            with patch.object(fetcher, "ROOT", root):
                with self.assertRaisesRegex(RuntimeError, "Duplicate"):
                    fetcher.extract(archive_path, "device", "build", lambda _: None)
            self.assertFalse((root / "extracted_images/device_build/boot.img").exists())

    def test_flash_targets_serial_and_rejects_flags_on_boot(self):
        device = Device("fastboot", "serial1", "fastboot")
        with tempfile.TemporaryDirectory() as directory:
            image = Path(directory) / "vbmeta.img"
            image.write_bytes(b"image")
            calls = []
            flasher.flash(device, "vbmeta", str(image), True, calls.append)
            self.assertEqual(calls[0][:6], ["fastboot", "-s", "serial1", "--disable-verity",
                                            "--disable-verification", "flash"])
            with self.assertRaises(ValueError):
                flasher.flash(device, "boot", str(image), True, calls.append)

    def test_safe_backup_directory_name(self):
        self.assertEqual(backup_manager.safe_name("../foo/bar"), "foo_bar")

    def test_backup_reports_storage_failures_and_preserves_android_location(self):
        device = Device("adb", "serial1", "device",
                        {"ro.product.manufacturer": "vendor", "ro.product.device": "model"})
        commands = []

        def capture(args):
            if "df" in args:
                return "Filesystem 1K-blocks Used Available Use% Mounted on\n/data 100 1 99 1% /data\n"
            if "/sdcard/Android" in args:
                return "/sdcard/Android/data\n/sdcard/Android/media\n"
            return "/sdcard/DCIM\n/sdcard/Android\n"

        def run(args):
            commands.append(args)
            if "/sdcard/Android/data" in args:
                raise RuntimeError("Permission denied")

        with tempfile.TemporaryDirectory() as directory:
            with patch.object(Path, "home", return_value=Path(directory)), \
                 patch.object(backup_manager, "capture", side_effect=capture):
                with self.assertRaisesRegex(RuntimeError, "Backup incomplete"):
                    backup_manager.backup(device, {"storage"}, run, lambda _: None)
            root = next((Path(directory) / "Android_Backups").iterdir())
            status = json.loads((root / "backup_status.json").read_text())
            self.assertIn("Permission denied", status["failures"][0])
            media = next(command for command in commands if "/sdcard/Android/media" in command)
            self.assertEqual(media[-1], str(root / "Storage/Android"))


if __name__ == "__main__":
    unittest.main()
