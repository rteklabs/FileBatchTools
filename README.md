# FileBatch Tools — v0.2.3 (development)

A compact Windows 10/11 batch file renamer and image converter. Built for working with listing photos directly in File Explorer.

## Install

1. Extract the ZIP to a **permanent** location, for example `D:\Scripts\FileBatchTools`.
2. Install Python 3 if necessary (check `py -3 --version` in Command Prompt).
3. Double-click `install.bat`. It installs Pillow (and optionally pillow-heif and pywin32 (Recycle Bin support)) and registers Explorer integration **for your Windows user only**, without requiring administrator privileges.
4. In File Explorer, **select multiple files → right-click → Send to → FileBatch Tools**. Or right-click a folder or folder background → **FileBatch Tools — Rename / Convert**.

You can also run `py -3 filebatch.pyw` to open it without a selection.

## Features

- Rename *any* file type with numbering and patterns such as `Zest High Floor {n:02}` or `{original} - {n}`.
- Convert images to JPEG, PNG, WebP, BMP, TIFF; read common formats including JFIF, GIF and HEIC (with optional support).
- Conversion retains the first frame of animated images; transparency is composited onto **white** for JPEG/BMP.
- Images from phones are auto-rotated based on EXIF orientation.
- Preview every output name before clicking **Process files**.
- Default output directory is `FileBatch Output` under each source folder; originals stay untouched.
- Alternative: save copies next to originals, **replace originals** when converting, or **rename original files in place** (rename-only mode).
- Existing output files are never deliberately overwritten. Duplicates receive ` (2)`, ` (3)` etc.
- No cloud upload; operates entirely on your PC.

## Replace originals (v0.2.1)
Choose Convert Image or Quick JPEG, turn off Batch rename, choose the format and select **Same folder (replace originals)** in Output. Check the preview and confirm once per batch. Routine Windows recycle confirmations are suppressed; permanent-deletion warnings remain enabled. The tool encodes and verifies each new image before requesting Windows recycling of its original. Existing destinations get numbered filenames; already-target-format files and non-images are skipped. If conversion fails, no recycling is attempted; if recycling fails, the converted copy is retained and reported. Recycle Bin behavior depends on Windows, and replacement is limited to local fixed drives; cancel any prompt to permanently delete. Conversion itself can lose metadata, animation, transparency or quality. Test with disposable copies first.
 
Quick JPEG can remember your output choice; subsequent launches still prompt before processing. Uncheck Remember and process to clear the saved choice, or delete `.filebatch-settings.json`. Replace originals requires pywin32 in the app's Python interpreter (install.bat or `py -3 -m pip install pywin32`). Actual Windows recycle behavior is pending validation; automated tests use a mocked recycle operation.

## Notes

- JFIF (.jfif, case-insensitive) is supported by Convert Image and Quick JPEG. Actual JPEG-encoded JFIF inputs normalized to .jpg retain exact file bytes and embedded metadata (including EXIF orientation); other targets use normal conversion. Replace originals verifies the new file before recycling, with numbered collision alternatives. Existing .jpg/.jpeg skip behavior is unchanged.

- Renaming originals requires selecting **Rename originals (rename only)**. This option is intentionally unavailable when converting images.
- Windows `Send to` is the most reliable built-in way to pass *multiple selected files* to a Python program. It is native Explorer integration (no shell extensions).
- HEIC/HEIF may require `pillow-heif` to be installed successfully. JPEG, PNG and WebP work with Pillow.
- For animated images, the first frame is used when converting. Metadata and embedded profiles are not guaranteed to be copied to newly converted images.
- Very large selections launched via `Send to` can run into Windows command-line length limits; use **Add folder** for large batches.
- Output paths are displayed by filename in the preview; each source's parent folder controls where it is saved.
- Originals are retained unless you explicitly choose in-place rename or Replace originals.

## Remove integration

Run `uninstall.bat`. This removes the Explorer entries; it does not delete any images, application source, or Python packages.

## Storage and architecture

- Installed Explorer shortcut: `%APPDATA%\Microsoft\Windows\SendTo\FileBatch Tools.lnk`
- Context menu registry (current user): `HKCU\Software\Classes\Directory\shell\FileBatchTools` and `...\Directory\Background\shell\FileBatchTools`
- Application code: wherever the extracted directory is placed (recommended `D:\Scripts\FileBatchTools`)
- Output copies: `<source folder>\FileBatch Output` by default
- Dependencies: Pillow, optional pillow-heif and pywin32, installed into the Python environment that runs `install.py`
- Quick JPEG preference: Git-ignored project-root `.filebatch-settings.json`; remove it to reset. No caches, model weights, databases, logs, telemetry, APIs, or background services.

## Explorer toolbar (v0.2.0)

Optional host: Open-Shell Classic Explorer, from https://github.com/Open-Shell/Open-Shell-Menu/releases . Install the Classic Explorer component only; the Start Menu component is not required. This is a real additional Explorer toolbar, not a modification to the native ribbon. Compatibility depends on the Windows build and installed shell extensions. The FileBatch installer does not install or configure Open-Shell automatically.

1. Run `install.bat` and then `toolbar_commands.bat` to print the three commands using your actual Python installation and project path.
2. Open a fresh Explorer window. In Windows 10, try View > Options dropdown > Classic Explorer Bar (or right-click the menu bar and enable Classic Explorer Bar, if available). If missing, consult the host documentation; do not patch Explorer.
3. Open Classic Explorer Settings, enable Show all settings and select Toolbar Buttons. Add three Custom entries. Double-click each to set its label and Command from the printed output. Choose icons using the host's icon picker. Optionally remove unwanted default buttons. Back up existing host settings before editing them.
4. Select several files, click Batch Rename, Convert Image or Quick JPEG. Rename defaults to in-place rename with preview and confirmation. Convert defaults to JPEG and output subfolder; Quick JPEG defaults to keeping originals and shows output settings before confirmation; optionally remember the output mode for subsequent launches. No selection means no operation. Non-file selections are ignored. Existing JPEGs are skipped in Replace originals mode; copy modes may create numbered copies.
5. To remove integration, delete the three custom entries in Classic Explorer Settings. You can also hide the toolbar or uninstall the optional host separately. `uninstall.bat` only removes FileBatch's original Send To and folder menus.

The `%4` placeholder passes all selected paths in a Unicode temporary list, which FileBatch removes after reading. No additional resident FileBatch service, no custom DLL in Explorer, and no new FileBatch registry entries are required. Toolbar setup is manual to avoid replacing existing Explorer toolbar settings. Undo after successful rename is not implemented yet; test with disposable copies first.

Reference: https://wa2l-wintools.sourceforge.net/chm/openshell/ClassicExplorer.html (Toolbar Buttons, custom commands). Host compatibility and GUI behavior must be checked on Windows; adapter unit tests can run on any platform: `python -m unittest discover -s tests`.

## Experimental native ribbon research and release plans

The separate `ribbon-lab/` prototype has displayed the FileBatch Tools native tab and icons on one Windows 10 x64 configuration, and native command launches have been observed. It is not part of the stable installer. Windows 11 modern ribbon and broader build compatibility are unverified. See [AGENTS.md](AGENTS.md) for engineering notes and [RELEASE_ROADMAP.md](RELEASE_ROADMAP.md) for the planned standalone EXE, installer, uninstaller and optional native add-on. No public packaged build is available yet.
