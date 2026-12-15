# AGENTS.md — FileBatch Tools

Version: 0.2.0. Windows 10/11, Python 3, Tkinter + Pillow. GUI: `filebatch.pyw`; installation: `install.py`, `install.bat`; removal: `uninstall.py`, `uninstall.bat`.

## Purpose
Fast Explorer workflow for real-estate listing files: multi-file renaming and offline image conversion. Do not introduce cloud services, accounts, or background processes without an explicit request.

## Contract
- Default mode is NON-DESTRUCTIVE: create outputs in `FileBatch Output`, keep original files unchanged.
- Always preview destination filenames. Never overwrite an existing destination. Offer same-folder copies and explicit in-place rename (rename only).
- Preserve filename extensions for non-images. Maintain original image orientation via `ImageOps.exif_transpose`.
- For transparency -> JPEG/BMP, composite over white. When converting animated files, use the first frame and disclose it.
- All user-facing controls must actually work. Support multiple files and folders from Explorer.
- Keep installation per-user with no elevation. The multi-selection entry is File Explorer's `Send to` menu. Folder/context menu entries use HKCU registry.
- For later revisions, maintain README.md, DEVLOG.md and VERSION; note breaking behavior.

## External locations and data management
- App root is wherever ZIP is extracted; recommended: `D:\Scripts\FileBatchTools`. Moving it requires rerunning installer to update shortcut and registry paths.
- `%APPDATA%\Microsoft\Windows\SendTo\FileBatch Tools.lnk` (installer creates/remover deletes).
- `HKCU\Software\Classes\Directory\shell\FileBatchTools` and `HKCU\Software\Classes\Directory\Background\shell\FileBatchTools` (installer creates/remover deletes).
- Default outputs: `<each source parent>\FileBatch Output`.
- Python packages installed via `pip` into the selected Python interpreter environment; exact site-packages location depends on Python installation.
- No other external files or automatic cleanup.

## Next possibilities
- Drag-and-drop support and thumbnail previews.
- Reorder files before numbering.
- Additional name presets for real estate listing photos.
- Optional EXIF metadata preservation and adjustable JPEG quality.
- Agent interface only if useful: explicit CLI with `--dry-run`, `--json`, confirmation gate. Never let autonomous agents rename/delete files without permission.

## v0.2.0 toolbar contract
- Optional Open-Shell Classic Explorer host; do not write a custom in-process Explorer DLL or modify the native ribbon. Manual host button configuration avoids clobbering existing settings.
- CLI: `pythonw filebatch.pyw --toolbar rename|convert|jpeg <UTF-16 selection list>`; list is an ephemeral host-owned handoff whose cleanup is delegated to FileBatch. Only selected existing regular files are passed; no folder expansion. Standard positional paths remain supported.
- Toolbar rename explicitly defaults to in-place with preview/confirmation. JPEG uses same-folder copies, original names and confirmation. No destructive conversions. Undo after completed rename remains future work.
- Open-Shell stores user settings under `HKCU\Software\OpenShell\ClassicExplorer\Settings`; its installer manages its own binaries and registry. FileBatch never changes these automatically. Temporary selection lists are created by Open-Shell (host-chosen location, typically temp directory) and deleted after parsing. Document host changes separately from FileBatch integration.
- No automatic startup, agent mutation endpoint, cloud or paid services. Keep VERSION/DEVLOG/README/AGENTS updated and commit to main once repo is provided. Tests: `python -m unittest discover -s tests`.

## Opt-in Ribbon Lab research
- Active development on main only. The stable toolbar contract remains in force. Read-only standalone native host and binary research under `ribbon-lab/` are permitted; no production Explorer modification. VM proof and explicit approval required before runtime integration.
- Generated samples, reports, extracted Microsoft resources and native host build outputs stay under Git-ignored `ribbon-lab/build/`; never publish extracted Windows resources. No new external storage. Local research ZIP is ignored.
- Run `python ribbon-lab/roundtrip.py` for partial byte-exact reconstruction; unknown sections remain opaque. Do not treat this as a full compiler or relocation proof.
