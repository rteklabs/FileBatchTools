"""Print commands for the Classic Explorer custom toolbar editor."""
import sys
from pathlib import Path

root = Path(__file__).resolve().parent
pythonw = Path(sys.executable).with_name('pythonw.exe')
for label, mode in [('Batch Rename', 'rename'), ('Convert Image', 'convert'), ('Quick JPEG', 'jpeg')]:
    print(f'{label}\n"{pythonw}" "{root / "filebatch.pyw"}" --toolbar {mode} "%4"\n')
