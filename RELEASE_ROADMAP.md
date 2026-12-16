# FileBatchTools — Public release roadmap
Updated 2026-12-16 (Malaysia). Development on main.

## Current checkpoint
Development app VERSION 0.2.1 (Windows validation pending; prior stable source 0.2.0); experimental Windhawk mod 0.0.5. Native Explorer tab and all three icons visually verified on the researched Windows 10 x64 build. v0.0.3 logs confirm rename, convert and JPEG launches with ten selected files each. v0.0.5 keeps the same selection bridge, but repeat end-to-end operations on disposable files before release. No public EXE or native installer/uninstaller exists yet. Current install.py/uninstall.py only manage the Python-based Send To and folder integrations. No proof of general Windows compatibility, production safety or VM status.

## Product decision (proposed)
Ship a free offline FileBatchToolsSetup.exe with bundled Python runtime and image dependencies; standalone GUI and supported Send To/folder integration are the default. Native ribbon is an optional separately consented experimental Windows 10 component, only on validated builds and only after release gates. Windows 11 modern ribbon is not supported by this prototype. Do not require users to install Python, Visual Studio or edit source for the core application. Keep Classic Explorer optional and preserve existing settings. Do not build a custom injection engine. Prefer Windhawk's supported distribution/install mechanisms after verifying licensing, APIs and user consent; if no reliable supported automation exists, ship native add-on separately rather than blocking core release or manipulating Windhawk internals.

## Phase 1 — Feature development, stabilize and verify (current phase)
- [ ] Complete and finalize app functionality/UI before any EXE packaging, per owner decision. Validate new Replace originals mode and Quick JPEG preference on disposable Windows test files, including Recycle Bin restore, unavailable recycling, collision and cancel.
- [ ] Preserve known-good mod 0.0.5 and current binary input hashes; record exact test build, candidate hash and resource DLL hash locally.
- [ ] Run existing Python unit tests; extend tests for Unicode paths, duplicate/large selections, missing/malformed manifests, folders and virtual items, collisions, rename rollback, image orientation/transparency and cancel/no-op.
- [ ] Audit in-place rename rollback and race-safe no-overwrite behavior, including cycles and partial failures. Never claim atomic batch rollback without tests.
- [ ] Native regression in disposable VM: all three operations with test copies; no selection, mixed file types, multiple windows, tabbed host ambiguity, long paths, repeated clicks, closing/reopening, ordinary/contextual tabs and Home/Share/View commands/icons. Test startup, restart, disable and recovery; watch Explorer crashes, memory/GDI handles and responsiveness. Verify latest PNG icons at 100/125/150/200% DPI and supported themes.
- [ ] Audit COM ownership/identity, resource lifecycle, disable behavior and candidate integrity; test unsupported hash and missing assets. Fail closed before substitution; don't retry partially initialized framework.
Exit gate: verified test matrix with actual results, not merely source implementation.

## Phase 2 — Portable application EXE (proposed app 0.3.0)
- [ ] Remove fixed D: and C:\Python314 paths from release runtime. Define configurable install root and executable discovery; preserve existing --toolbar mode contract and positional paths. Use an app-owned selection manifest location, validate ownership/path and safe cleanup.
- [ ] Pin dependencies and establish reproducible Windows x64 build using PyInstaller (evaluate onedir first for startup and reliability; installer remains a single EXE). Bundle Tkinter, Pillow and verified optional HEIF codec if licensing/packaging permits. Add app icon and Windows version metadata.
- [ ] Test clean VM with no Python or developer tools; offline launch, all features, Unicode paths and standard user privileges. Review antivirus false positives; no evasion or instructing users to disable protections.
Exit gate: portable executable works without Python installed.

## Phase 3 — Core installer/uninstaller (proposed app 0.4.0)
- [ ] Evaluate Inno Setup or equivalent for single setup EXE, per-user default under %LOCALAPPDATA%\Programs\RTEK Labs\FileBatchTools, Start menu shortcut and optional desktop shortcut.
- [ ] Replace legacy pip-based installer for packaged builds; register Send To and folder menus pointing at EXE; support upgrade/migration with ownership checks, repair, cancel and rollback. Never overwrite unrelated registry/shortcut entries.
- [ ] Add Programs & Features uninstall registration and uninstaller EXE. Remove only owned files, shortcuts, registry entries and manifests; preserve source photos, converted output, user data by default and unrelated software.
- [ ] Document exact storage paths, logs and cleanup; add no background service, telemetry or automatic updates without consent.
- [ ] Test clean install, upgrade from source install, reinstall, custom location, interrupted install/uninstall and uninstall with files open; verify no stale context entries.
Exit gate: install/uninstall cleanly on supported Windows 10/11 core configurations.

## Phase 4 — Optional native ribbon add-on
- [ ] Separate experimental opt-in from core installer. Detect OS architecture, ribbon resource hash, Windhawk availability, conflicts and active Explorer instances. Unsupported builds get core integration only.
- [ ] Remove hardcoded paths and use validated installation configuration; replace development marker with explicit component enable state. Preserve original module and command behavior; verify all original controls.
- [ ] Generate candidate resources locally from target user's Windows installation. Never redistribute extracted Microsoft ribbon resources, copied Windows strings or generated resource DLL. Replace end-user MSVC/UICC requirement with a reviewed local generation/resource writer pipeline or documented supported prerequisite; do not ship unlicensed compiler components.
- [ ] Verify current Windhawk distribution/licensing and supported installation/removal workflow. Do not silently install system-wide hooks or disable existing mods. If automation unsupported, offer separate explicit installation instructions.
- [ ] Add compatibility manifest, candidate integrity verification, clear error logs and opt-out. Native removal order: disable own mod, restart all Explorer instances with consent, verify normal Explorer, then remove own generated resources. Do not remove shared Windhawk or Classic Shell installation automatically. Provide recovery instructions for failed Explorer startup and test them in VM snapshots.
Exit gate: clean-machine native add-on activation, rollback, uninstall and regression demonstrated on each advertised build.

## Phase 5 — Public release (proposed 1.0.0 core)
- [ ] License own code (MIT proposed, owner approval required); review third-party notices, Windhawk, Pillow/HEIF codecs, packaging dependencies and Microsoft resource redistribution restrictions. No copied OS binaries or private sample data in release/history; audit historical commits for accidental research uploads and determine remediation with owner approval.
- [ ] Build from clean tagged main; reproducible build instructions, checksums, release notes, screenshots, supported OS matrix, security/contact and troubleshooting docs. Review code signing options and costs; unsigned binaries may trigger SmartScreen, do not promise otherwise. No paid service without approval.
- [ ] Publish core setup EXE and optional portable ZIP on GitHub Releases after owner approval. Native add-on remains experimental unless its separate gates pass. Publish SHA256 for downloads and third-party notices. Test downloaded release artifacts on fresh VM.
- [ ] Post-release: issue template, known issues, compatibility updates; no automatic updater initially. Use semantic app versions distinct from mod versions.

## Next session entry point
Continue Phase 1 source-based functionality and regression; do not revisit solved ribbon rendering or icon experiments unless a regression occurs. Defer EXE and installer packaging until the owner finalizes the feature-complete app. Keep AGENTS.md, DEVLOG.md, README.md, VERSION aligned; only bump stable VERSION when corresponding gates pass. Commit to main.
