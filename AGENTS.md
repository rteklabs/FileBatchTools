# AGENTS.md — FileBatch Tools

Version: 0.2.3 (development; Windows validation pending). Windows 10/11, Python 3, Tkinter + Pillow. GUI: `filebatch.pyw`; installation: `install.py`, `install.bat`; removal: `uninstall.py`, `uninstall.bat`.

## Purpose
Fast Explorer workflow for real-estate listing files: multi-file renaming and offline image conversion. Do not introduce cloud services, accounts, or background processes without an explicit request.

## Contract
- Default mode is NON-DESTRUCTIVE: create outputs in `FileBatch Output`, keep original files unchanged.
- Always preview destination filenames. Never overwrite an existing destination. Offer same-folder copies, explicit in-place rename (rename only), and explicit conversion + recycle (conversion only).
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
- Quick JPEG preference: project-root .filebatch-settings.json (Git-ignored); written only when processing with Remember checked, removed when processing without it. No automatic cleanup of user images. Windows manages the Recycle Bin.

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
- Active development on main only. The stable toolbar contract remains in force. Standalone native host, binary research and explicitly opted-in disposable-VM runtime prototypes under `ribbon-lab/` are permitted; no production Explorer modification. VM regression proof and explicit approval required before production deployment.
- Generated samples, reports, extracted Microsoft resources and native host build outputs stay under Git-ignored `ribbon-lab/build/`; never publish extracted Windows resources. Local research ZIP is ignored. Windhawk-managed external storage is documented below.
- Run `python ribbon-lab/roundtrip.py` for partial byte-exact reconstruction; unknown sections remain opaque. Do not treat this as a full compiler or relocation proof.


## Native Explorer ribbon breakthrough — 2026-12-15
**Verified research milestone:** user screenshots show a real FileBatch Tools tab next to Home/Share/View inside File Explorer, with Batch Tools group and three visible buttons. All three buttons produced their corresponding "FileBatch native callback (test only)" message boxes. This is native Windows Ribbon COM rendering, not an overlay or Classic Explorer toolbar. The test environment's VM status was not independently confirmed. Do not infer production readiness, long-term stability, or Windows 11 compatibility.

### Reusable architecture for future RTEK Labs utilities
- Windows 10 classic ribbon only for this proven build; no supported general-purpose Explorer ribbon extension API. Keep stable Classic Explorer/Send To integrations as fallback.
- Generate a locally modified compiled SCBin ribbon resource; do not patch ExplorerFrame.dll, Explorer.exe or .mun system files. Use Windhawk to intercept the ribbon framework's COM creation and substitute a local resource-only DLL through LoadUI.
- Proven original: Windows 10 x64 build 19045.7943, ExplorerFrame.dll 10.0.19041.4842, ExplorerFrame.dll.mun 10.0.19041.7844. Named resource UIFILE/EXPLORER_RIBBON, 39,972 bytes, SHA256 00074509b646a96372b0d58a51b98d237e2702d4b83f3db22b1ea9e27e81fca0. Revalidate per Windows build; fail closed on mismatch.
- Preserve original command tables, symbols, layout lists, references and relocation pointers. Allocate unique numeric IDs AND symbol names; original cmdRename conflicts with naïve donor naming. Audit label IDs against physical resource modules. The generator is exact-input-specific, not a generic ribbon compiler.
- Use revision 3 (mode0_trial=True in insert_explorer.py): mode-neutral ordinary tab, unique cmdFBTools* symbols. Revision 2 needed all application modes and showed unwanted Network/Computer/HomeGroup tabs. Do not globally enable all modes in Explorer.
- Command IDs 30000 tab, 30001 group, 30002 rename, 30003 convert, 30004 JPEG. Label IDs 58000–58004. For future tabs/actions allocate noncolliding IDs/names across all installed extensions; prefer one coordinated integration rather than independent competing ribbon mods.
- Proven COM bridge: ribbon-lab/windhawk/filebatch-native-ribbon.wh.cpp v0.0.2, commit 3c87685. Intercept CoCreateInstance for the ribbon CLSID when requested IID is IUIFramework; wrap IUIFramework and its IUIApplication; delegate original commands and view callbacks; supply custom IUICommandHandler for our IDs. LoadUI redirects only matching original ribbon to the local resource DLL. Execute currently logs and shows test-only message boxes, not file operations.
- Windhawk compiler lacks uiribbon.h / uiribbonpropertyhelpers.h. v0.0.2 uses self-contained minimal COM ABI declarations in published SDK method order, explicit IIDs and PROPVARIANT helpers. Verify all GUIDs, property keys and ABI against SDK before expanding; do not assume arbitrary undocumented interfaces.
- The resource-only DLL contains copied original strings plus custom labels, and the modified ribbon, built locally with rc.exe and link.exe /DLL /NOENTRY /MACHINE:X64. Missing icons and original native resource/property behavior still require regression testing; resource redirection may affect original controls.
- Preserve COM reference counting and lifetime. Current prototype pins its module and resource mapping for process lifetime; disabling requires restarting Explorer. Wrapper QueryInterface/identity and alternate activation paths are unresolved compatibility risks. No in-place retry after a partially failed LoadUI.

### Reproduction (disposable Windows VM, explicit approval)
1. Clone main to D:\Scripts\FileBatchTools; install Python, pefile, MSVC Build Tools/Windows SDK and Windhawk. Use local research inputs build/research/ExplorerRibbon.bml and build/diff/ids.bml extracted/generated on the matching build; see Probe.ps1, InspectResources.ps1, export_research.py, Differential.ps1 and roundtrip.py. Donor SHA256 59e7881ee9f2f748d06a7b3c518a6da9ca333821ec2aabd0996d42e3067668da.
2. Run TestIntegrationBundle.ps1 to generate/test the mode-zero candidate and audit labels. Standalone candidate was visibly confirmed; actual Explorer callbacks were later confirmed separately.
3. Run powershell.exe -NoProfile -ExecutionPolicy Bypass -File ".\ribbon-lab\PrepareNativeRibbonVM.ps1" -DisposableVm inside the VM. It generates Mode0Candidate.bml (40,424 bytes on the observed build), mode0_candidate.json, local FileBatchRibbonResources.dll (60,416 bytes observed), RC/RES files and vm-opt-in.txt, and copies the mod source to clipboard. The flag/marker is an explicit opt-in, NOT a technical VM detector.
4. Disable the older filebatch-ribbon-probe mod. In Windhawk create/edit filebatch-native-ribbon, paste v0.0.2 source, enable logging, compile, open a new Explorer window; restart Explorer if necessary. Check tab and all three callback messages, original Home/Share/View, context tabs, selection, navigation, multiple windows and close/reopen.
5. Rollback: disable native mod, remove build/research/vm-opt-in.txt, restart all Explorer processes through Task Manager. Keep recovery access and VM snapshot; if needed revert snapshot. No permanent Windows DLL replacement. Do not deploy to primary machines until explicit approval and VM regression proof.

### Storage and future work
- All locally generated Windows-derived artifacts stay under ignored ribbon-lab/build/, especially build/research/FileBatchRibbonResources.dll, Mode0Candidate.bml and vm-opt-in.txt; never commit or redistribute extracted Microsoft resources. Current mod hardcodes D:\Scripts\FileBatchTools\ribbon-lab\build\research\; make path configurable before packaging.
- Windhawk itself stores installed/compiled mods, settings and logs outside the project; location depends on its installation/portable configuration. Record exact paths on the target machine before building an installer; do not delete unrelated mods. The clipboard is used only for source handoff. Existing Open-Shell and FileBatch paths remain unchanged.
- Next functional milestone: icons, selected regular files from the invoking Explorer window (not arbitrary foreground window), Unicode selection handoff to existing toolbar CLI, preview/confirmation and non-destructive conversion. No actual file operations in the current native mod.
- Before any release: verify original Explorer controls/resources, contextual modes, COM lifetime, multiple windows, restart/uninstall, hash mismatch fallback and recovery; add automated tests and a manual VM matrix. Keep native integration opt-in and experimental. Stable app VERSION remains 0.2.0.
- For future RTEK Labs projects, reuse this documented architecture and reference the proven source instead of repeating binary research. Keep development on main, no undocumented external storage, no silent production deployment.

### Functional ribbon prototype v0.0.3 (pending Windows validation)
- Native Execute now resolves ShellWindows entries by the invoking framework HWND/root HWND, queries selected filesystem items through IShellFolderViewDual, rejects ambiguous windows, skips directories and virtual items, and starts the existing Python toolbar mode with a UTF-16 BOM selection manifest. No foreground-window guessing or direct file mutation in Explorer. Preview/confirmation remain in filebatch.pyw. Current hardcoded Python path C:\Python314\pythonw.exe and project path D:\Scripts\FileBatchTools are checked by PrepareFunctionalRibbon.ps1.
- Temporary manifest: Windows GetTempPathW location (usually %TEMP%), FBT*.tmp from GetTempFileNameW. Native bridge deletes on write/launch failure, Python toolbar_bridge.py deletes after parsing; an early Python crash can leave an orphan. Do not blanket-delete unrelated temp files.
- BuildRibbonIcons.ps1 renders original WPF vector paths as 16/32px BMP files under ignored ribbon-lab/build/research/icons; no WPF dependency inside Explorer. IUIImageFromBitmap factory copies each bitmap for native LargeImage/SmallImage properties. Current artwork uses white backgrounds; theme/DPI rendering not yet verified.
- Run PrepareFunctionalRibbon.ps1 -DisposableVm with the already generated resource DLL and opt-in marker. Disable old mod, restart all Explorer processes to retire pinned wrappers, then paste and compile v0.0.3. Test on disposable copies, multiple windows, no selection and folder-only selection, all three preview modes, and original Explorer controls. No production release or stable VERSION bump until regression proof.

### Native icons v0.0.5
- User verified v0.0.3 launches all three Python toolbar modes with ten selected files each. v0.0.4 logs show early SetUICommandProperty E_FAIL before lazy command creation; subsequent image requests and image factory creation succeeded but icons remained invisible. Do not repeat early assignment.
- BuildRibbonIcons.ps1 now renders transparent BGRA PNG assets at 16/32px in ignored ribbon-lab/build/research/icons. WIC decodes PNG to premultiplied BGRA DIB, validates dimensions and nonzero/transparent alpha pixels, then uses existing IUIImageFromBitmap factory. Old BMP outputs may remain locally, but are no longer consumed. No new external storage. Functional bridge unchanged. v0.0.5 compilation and visual verification pending.

- 2026-12-16: User screenshot confirms all three native ribbon icons visibly render with v0.0.5 transparent PNG/WIC premultiplied BGRA pipeline. Preserve this as the known-good icon approach for future Explorer tabs; 24-bit BMP pipeline did not render despite successful image factory calls. The precise isolated cause was not established because alpha handling and early assignment were changed together. Native command launches were previously verified in v0.0.3; retest operations with v0.0.5 before release. Production stability and broader compatibility remain unverified.

## Next session — public release preparation (2026-12-16)
- See RELEASE_ROADMAP.md for the authoritative phase gates and packaging/uninstall plan. Stable VERSION 0.2.0; known-good experimental native mod 0.0.5. User confirmed icons and prior functional launches. Start feature development and regression next; defer EXE packaging until the feature-complete app is finalized; no repeated ribbon discovery. Proposed free core setup EXE, optional separately consented native add-on, no production deployment before validation and owner approval. Do not ship Windows-derived resource DLLs. Record all installer-owned external paths, preserve user files and unrelated hosts, and verify complete removal.

## v0.2.1 — Replace originals and Quick JPEG
- Conversion-only output mode `Same folder (replace originals)`; batch rename must be off. Do not silently re-encode images already in the selected format (JPEG and TIFF aliases included); skip non-images. Existing destination names get numbered alternatives. Preview and explicit confirmation for each batch, including remembered Quick JPEG replacement; never default to replacement on a fresh install.
- Encode to a same-directory temporary file, fully decode and validate format/dimensions, publish without overwriting, check original fingerprint and re-read the new file, then request Windows IFileOperation recycling via pywin32 and FOFX_RECYCLEONDELETE. No legacy or permanent-delete fallback. Cancel any Windows permanent-delete prompt. Reject links and non-fixed drives for recycling. If conversion fails do not recycle; if recycle fails/unconfirmed, report the converted copy and retain it. OS recycle retention/settings, COM execution and unusual volume behavior need Windows validation. No batch-wide atomicity or permanent-delete guarantee beyond the explicit recycle-only request.
- Quick JPEG without saved preference shows the output picker first; with saved preference uses prior output and opens confirmation, which can be declined to change settings. Settings path above; optional pywin32 dependency installed by install.py, or by the same interpreter using pip. Other modes still work without pywin32.
- Headless unit tests use mock recycle calls and disposable image fixtures. Real Recycle Bin operation, cancel/unavailable/full bin, fixed vs removable/network paths and GUI preview require Windows testing before release. Do not test with irreplaceable photos.
- Native ribbon mod remains untouched at 0.0.5. App development remains source-based on main. No EXE or installer packaging until finalization and regression gates.

## v0.2.2 — Suppress per-file recycle confirmation
- Owner observed Windows asking for confirmation on every successful conversion. Keep one app batch confirmation; set IFileOperation FOF_NOCONFIRMATION with FOF_WANTNUKEWARNING and FOFX_RECYCLEONDELETE to skip ordinary recycle prompts while preserving the permanent-deletion warning. Do not change global Explorer settings or add a permanent-delete fallback. Cancel if Windows warns of permanent deletion. Mock flag tests pass; actual Windows dialog behavior still requires validation.

## v0.2.3 — JFIF support
- Add .jfif to the case-insensitive image extension allowlist. JFIF remains eligible for JPEG replacement even though .jpg/.jpeg are skipped. Confirm actual JPEG encoding with Pillow, then copy exact bytes to the same-directory temporary output, verify the decoded output and publish safely. Preserve embedded metadata and orientation tag; no recompression. If the detected format is not JPEG or target is not JPEG, use the normal conversion path. Existing collision and recycle safeguards unchanged. 17 headless tests passed; Windows runtime retest pending. No new dependencies or storage.
