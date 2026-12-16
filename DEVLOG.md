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

## Ribbon Lab — 2026-12-15 (experimental, application remains 0.2.0)
- User verified all three Classic Explorer toolbar commands and standalone native ribbon callbacks on Windows.
- Research consolidated into main. Six compiled samples and Explorer resource passed reference and tab/group hierarchy checks (272 commands, 340 references, 40 group lists, 65 group references).
- Partial roundtrip.py passed exact byte comparison on all seven uploaded binaries in the analysis environment. Opaque sections and group payloads retained; relocation and native Explorer integration remain unimplemented.

- User confirmed round-trip and fixed-length mutation on Windows; uploaded relocated.bml verified against the expected SHA256. Standalone second-tab insertion tested against uploaded base/group/tab samples: 1,858 bytes, exact compiler match. Sample-specific offsets and donor template; no general Explorer insertion or runtime proof yet. Output stays under ignored ribbon-lab/build/diff/.

- User confirmed standalone inserted ribbon renders; callbacks remain test-only. Offline Explorer candidate built from supplied 39,972-byte original and ids.bml donor: 40,382 bytes, 277 commands, 345 references, 43 relocated list pointers; all existing reference node headers preserved. Candidate and JSON report remain under ignored build/research. Exact input hash gates, placeholder labels, no system modification. Runtime validation and full resource collision checks pending.

- User confirmed revision 2 registers the custom tab and group; with all application modes enabled and contextual groups hidden, the standalone host visibly renders FileBatch Tools and its three buttons. Callback execution on the Explorer candidate, mode normalization, and icons remain unverified.
- Added optional Windhawk observation-only probe under ribbon-lab/windhawk/; hooks named ribbon resource lookups, forwards original results, and logs metadata. No resource substitution or command routing. Not yet compiled or tested in Windhawk. User installs Windhawk separately; its own mod storage and logs are managed by Windhawk outside this repository. Disable the probe and restart Explorer to stop observation.

- User verified original SHA256 and identical-copy substitution in actual Explorer; mode-zero standalone candidate visually confirmed. Added separate experimental COM framework/application wrapper with custom label and test-click handlers, plus local resource-only DLL preparation script. VM-only, not compiled or runtime validated. The wrapper may miss Explorer activation paths or break COM identity assumptions; no file operations or production deployment. Generated DLL and opt-in marker remain under ignored build/research; Windhawk stores compiled mods/logs separately. Disable and restart Explorer to release process-lifetime mappings.

- BREAKTHROUGH: user screenshots confirm native FileBatch Tools tab in actual File Explorer with all three buttons, and separate successful test-only message boxes for Batch Rename, Convert Image and Quick JPEG. Windhawk v0.0.2 self-contained COM ABI fix (3c87685) resolves missing Ribbon SDK headers. Mode-zero candidate 40,424 bytes; local resource DLL 60,416 bytes observed. AGENTS.md now records reusable architecture, reproduction, storage and rollback. VM status not independently confirmed; actual file operations, icons, regression stability and production release remain pending. Stable application remains 0.2.0.

- Native mod v0.0.3 implementation: invoking-window ShellWindows selection bridge, UTF-16 manifest handoff to existing Python confirmation workflow, WPF vector-derived BMP icon generator and native image property factory, combined preflight/clipboard script PrepareFunctionalRibbon.ps1. Source committed; Windhawk compilation, selection correctness, icon display, operation execution and original Explorer regression tests pending. Stable app remains 0.2.0.

- User verified all three native operation launches with ten selected files each. v0.0.4 image factory succeeded, early property assignment failed with E_FAIL, later image requests succeeded but remained invisible. v0.0.5 switches WPF output to transparent PNG, WIC PBGRA decoding and alpha validation, removes premature image assignment; no changes to selection bridge. Windows compilation and icon rendering not yet verified.

- 2026-12-16: User screenshot confirms all three native ribbon icons visibly render with v0.0.5 transparent PNG/WIC premultiplied BGRA pipeline. Preserve this as the known-good icon approach for future Explorer tabs; 24-bit BMP pipeline did not render despite successful image factory calls. The precise isolated cause was not established because alpha handling and early assignment were changed together. Native command launches were previously verified in v0.0.3; retest operations with v0.0.5 before release. Production stability and broader compatibility remain unverified.

## Public release planning — 2026-12-16
- Session checkpoint: actual Explorer tab, three native command launches and PNG icons observed; app 0.2.0 / experimental mod 0.0.5. Added RELEASE_ROADMAP.md with regression, portable EXE, setup/uninstall, optional native component, licensing and release gates. No packaging build or public release performed. Next session starts with further feature development and regression; EXE packaging deferred until feature-complete.


## 0.2.1 — 2026-12-16 (development)
- Added conversion-only Same folder (replace originals) for Convert Image and Quick JPEG, with explicit confirmation, numbered collision alternatives, and skipping already-target-format/non-image inputs.
- Verify decoded output before publishing; request Windows recycle-only IFileOperation through optional pywin32. No permanent-delete fallback; report unconfirmed recycling and retain converted copies. Actual Windows GUI, Recycle Bin and unusual volume behavior pending validation.
- Quick JPEG output preference stored only in Git-ignored project-root .filebatch-settings.json; every batch still confirms. Fresh launches default to keeping originals.
- 11 headless unit tests passed, including mocked recycling, corrupt source, collision, source change and settings. No changes to Windhawk/native ribbon, no EXE packaging. Owner requested source development until feature-complete, then package.

## 0.2.2 — 2026-12-16 (development)
- User observed per-image Windows Recycle Bin confirmation. Suppressed normal recycle confirmations using FOF_NOCONFIRMATION while preserving permanent-delete warnings with FOF_WANTNUKEWARNING and recycle-only intent. App batch confirmation remains. No system-wide changes. Mock flag regression test added. Windows retest pending.

## 0.2.3 — 2026-12-16 (development)
- Fixed JFIF images being excluded by the extension allowlist. Convert Image and Quick JPEG now accept .jfif/.JFIF, including replacement. JPEG-encoded JFIF to .jpg preserves exact bytes and embedded metadata, while other formats use regular conversion. Verify output before publishing/recycling. Five new JFIF tests (17 total passing), including collisions, invalid or mislabeled inputs and PNG conversion. Windows UI/recycling not re-tested; no dependency or native ribbon changes.
