# Development log

## 0.1.0 — 2026-12-15
- First working Windows app using Tkinter and Pillow.
- Multi-selection via Explorer Send To, folder context menus (user scope).
- Batch renaming templates, image conversion, dry preview, non-destructive default.
- HEIC support optional; EXIF orientation; collision-safe paths; in-place rename rollback.

## 0.2.0 — 2026-12-15
- Added Open-Shell toolbar selection-list adapter and three mode-specific launch commands.
- Rename defaults to in-place with confirmation; conversion retains originals; Quick JPEG opens confirmation for same-folder output.
- Fixed preview removal indexing when non-image files are skipped.
- Added Unicode/multi-selection adapter tests and manual toolbar configuration instructions.
- Windows host integration is not yet runtime-tested; no standalone shell extension or persistent undo shipped.
