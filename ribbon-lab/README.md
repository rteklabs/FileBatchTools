# Ribbon Lab — phase 1
User confirmed v0.2.0 Batch Rename, Convert Image and Quick JPEG work on Windows 10 with Classic Explorer 4.3.1. Preserve that implementation on main.
This folder on main is opt-in research only; no native tab is implemented. Probe.ps1 reads OS build, module versions and hashes, loaded modules and SDK tools. It writes no files or settings.
## Gates
1. Identify exact Explorer build and ribbon resource location.
2. Identify the compiled markup and command-handler lifecycle; validate resource parsing on a copy or in a VM.
3. Demonstrate a harmless new tab and no-op command in a disposable VM before touching production Explorer.
4. Route commands to existing FileBatch engine with explicit selection and preview. Preserve existing toolbar.
5. Verify unload, Explorer restart, build compatibility, and rollback.
No system file patching, elevation, automatic injection, registry changes or new external storage in phase 1. Any future runtime hook must be opt-in, build-gated and separately documented.
References: https://learn.microsoft.com/en-us/windows/win32/shell/extending-the-ribbon ; https://learn.microsoft.com/en-us/windows/win32/api/uiribbon/nf-uiribbon-iuiframework-loadui ; https://learn.microsoft.com/en-us/windows/win32/windowsribbon/windowsribbon-intentcl
Run from a local clone: powershell.exe -NoProfile -File .\ribbon-lab\Probe.ps1

## Current validation
All six differential samples and the original Explorer resource passed partial byte-exact reconstruction. Run `python ribbon-lab/roundtrip.py` after generating differential samples and exporting the local research resource. No output files are written by this test. Pointer relocation and runtime integration remain unproven.
