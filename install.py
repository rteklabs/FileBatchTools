"""Run with: py -3 install.py. Installs Explorer Send To and folder context menus per-user."""
from pathlib import Path
import os
import subprocess
import sys
import winreg

ROOT = Path(__file__).resolve().parent
APP = ROOT / 'filebatch.pyw'
PYTHONW = Path(sys.executable).with_name('pythonw.exe')
if not PYTHONW.exists():
    raise SystemExit('pythonw.exe was not found next to your Python installation.')

print('Installing Python image dependencies...')
try:
    subprocess.check_call([sys.executable, '-m', 'pip', 'install', 'pywin32'])
except subprocess.CalledProcessError:
    print('Optional Recycle Bin support did not install. Replace originals will be unavailable.')
subprocess.check_call([sys.executable, '-m', 'pip', 'install', 'Pillow>=11.0'])
try:
    subprocess.check_call([sys.executable, '-m', 'pip', 'install', 'pillow-heif>=1.0'])
except subprocess.CalledProcessError:
    print('Optional HEIC extension did not install. JPEG, PNG, WebP and other common formats will still work.')

sendto = Path(os.environ['APPDATA']) / 'Microsoft' / 'Windows' / 'SendTo'
sendto.mkdir(parents=True, exist_ok=True)
shortcut = sendto / 'FileBatch Tools.lnk'
ps_script = """$s = (New-Object -ComObject WScript.Shell).CreateShortcut($env:FB_SHORTCUT)
$s.TargetPath = $env:FB_PYTHONW
$s.Arguments = '"' + $env:FB_APP + '"'
$s.WorkingDirectory = $env:FB_ROOT
$s.Description = 'Batch rename and image convert selected files'
$s.Save()
"""
env = dict(os.environ, FB_SHORTCUT=str(shortcut), FB_PYTHONW=str(PYTHONW), FB_APP=str(APP), FB_ROOT=str(ROOT))
subprocess.check_call(['powershell.exe', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-Command', ps_script], env=env)

for keyname, arg in [(r'Software\Classes\Directory\shell\FileBatchTools', '%1'), (r'Software\Classes\Directory\Background\shell\FileBatchTools', '%V')]:
    with winreg.CreateKey(winreg.HKEY_CURRENT_USER, keyname) as key:
        winreg.SetValueEx(key, '', 0, winreg.REG_SZ, 'FileBatch Tools — Rename / Convert')
        winreg.SetValueEx(key, 'Icon', 0, winreg.REG_SZ, str(PYTHONW))
    with winreg.CreateKey(winreg.HKEY_CURRENT_USER, keyname + r'\command') as key:
        winreg.SetValueEx(key, '', 0, winreg.REG_SZ, f'"{PYTHONW}" "{APP}" "{arg}"')
print('\nInstalled!')
print('1. Select files in File Explorer > Right-click > Send to > FileBatch Tools.')
print('2. Right-click a folder > FileBatch Tools — Rename / Convert.')
print('Run install.bat again after moving this project directory.')
input('\nPress Enter to close...')
