"""Remove Explorer integration; leave project files and Python packages intact."""
from pathlib import Path
import os
import winreg

lnk = Path(os.environ['APPDATA']) / 'Microsoft' / 'Windows' / 'SendTo' / 'FileBatch Tools.lnk'
lnk.unlink(missing_ok=True)
for key in (r'Software\Classes\Directory\shell\FileBatchTools', r'Software\Classes\Directory\Background\shell\FileBatchTools'):
    try:
        winreg.DeleteKey(winreg.HKEY_CURRENT_USER, key + r'\command')
        winreg.DeleteKey(winreg.HKEY_CURRENT_USER, key)
    except FileNotFoundError:
        pass
print('Explorer integration removed. Files are untouched.')
input('Press Enter to close...')
