# Android Backup Toolkit (experimental)

This is **not a production-grade or universal backup or flashing solution**.
It has not been tested with physical devices. Unlocking usually wipes the phone;
an incorrect image, partition, slot or vendor procedure can permanently damage it.
Do not rely on this tool as your only backup. Verify backup files and use
device-specific manufacturer instructions before unlocking or flashing.

From the repository root on Garuda Linux:

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r android-toolkit/requirements.txt
.venv/bin/python android-toolkit/main.py
```

Install Android platform tools (`adb`, `fastboot`) through the system package
manager. Heimdall detection is optional. Authorize the computer on the device.
All ADB and fastboot commands target the selected serial. Heimdall cannot
reliably select among multiple devices here, so Samsung flashing is not supported.

The backup exports accessible shared storage, third-party APKs (including splits),
content-provider query results, and selected system diagnostics. Android versions,
permissions, device policies and individual apps may prevent access. Application
data, MMS attachments, full contacts and all settings are not guaranteed. Provider
exports are raw text, not restorable database backups. Review the log and
`backup_status.json`; failures mean the backup is incomplete. Backups and
diagnostic files may contain sensitive personal data; protect them accordingly.
The free-space check compares host free space with reported `/data` usage, which
is only an estimate. Legacy ADB backup is deprecated and often unsupported.

Firmware matching and vendor unlock instructions must be checked manually.
Archive extraction supports zip and tar formats including nested zip files; it
does not decode `payload.bin` or Samsung LZ4 images. Input codename/build labels
do not verify archive contents. Existing images are not overwritten. Downloads
use GitHub's latest-release API and require a unique matching asset; some
projects publish multiple APKs or ZIPs and must be downloaded manually.
Downloaded files are not signature-verified. Heimdall flashing, exact firmware
links, automatic image/slot selection, and full progress reporting are not
implemented. Flash operations require explicit confirmation but do not validate
hardware compatibility or image authenticity.
