"""Windows recycle-only operation. No permanent-delete or legacy fallback."""
from pathlib import Path
import os


def check_recycle_available() -> None:
    if os.name != 'nt':
        raise OSError('Replace originals requires Windows Recycle Bin.')
    try:
        import pythoncom
        import win32file
        from win32com.shell import shell, shellcon
    except ImportError as exc:
        raise OSError('Recycle Bin support requires pywin32. Run install.bat.') from exc



def recycle_original(path: Path) -> None:
    check_recycle_available()
    import pythoncom
    import win32file
    from win32com.shell import shell, shellcon
    # Avoid network/removable drives and links, where recycling may be unavailable.
    if path.is_symlink():
        raise OSError('Cannot recycle a symbolic link in Replace originals mode.')
    path = path.resolve(strict=True)
    if win32file.GetDriveType(path.anchor) != 3:  # DRIVE_FIXED
        raise OSError('Replace originals is supported only on local fixed drives.')
    pythoncom.CoInitialize()
    operation = item = None
    try:
        operation = pythoncom.CoCreateInstance(
            shell.CLSID_FileOperation, None, pythoncom.CLSCTX_INPROC_SERVER,
            shell.IID_IFileOperation)
        # FOFX_RECYCLEONDELETE (Windows 8+), no permanent-delete fallback.
        # The app already confirms the batch. Suppress routine recycle prompts,
        # but explicitly preserve Windows' warning if it would destroy the file.
        operation.SetOperationFlags(0x00080000 | 0x20000000 |
                                    shellcon.FOF_NOERRORUI | shellcon.FOFX_EARLYFAILURE |
                                    shellcon.FOF_NOCONFIRMATION | shellcon.FOF_WANTNUKEWARNING)
        item = shell.SHCreateItemFromParsingName(str(path), None, shell.IID_IShellItem)
        operation.DeleteItem(item, None)
        result = operation.PerformOperations()
        if result or operation.GetAnyOperationsAborted() or path.exists():
            raise OSError('Windows did not recycle the original.')
    finally:
        item = operation = None
        pythoncom.CoUninitialize()
