"""Local Quick JPEG preference; missing or invalid values always keep originals."""
import json
import os
import tempfile
from pathlib import Path

SUBFOLDER = 'Subfolder (FileBatch Output)'
KEEP = 'Same folder (keep originals)'
REPLACE = 'Same folder (replace originals)'
RENAME = 'Rename originals (rename only)'
JPEG_OUTPUTS = (SUBFOLDER, KEEP, REPLACE)
SETTINGS = Path(__file__).resolve().with_name('.filebatch-settings.json')


def load_quick_output(path=SETTINGS):
    try:
        value = json.loads(path.read_text(encoding='utf-8'))['quick_jpeg_output']
        return value if value in JPEG_OUTPUTS else None
    except (OSError, ValueError, KeyError, TypeError):
        return None


def save_quick_output(value, path=SETTINGS):
    if value is not None and value not in JPEG_OUTPUTS:
        raise ValueError('Invalid Quick JPEG destination')
    if value is None:
        path.unlink(missing_ok=True)
        return
    fd, name = tempfile.mkstemp(prefix='.filebatch-settings-', dir=path.parent)
    try:
        with os.fdopen(fd, 'w', encoding='utf-8') as stream:
            json.dump({'quick_jpeg_output': value}, stream)
        os.replace(name, path)
    finally:
        Path(name).unlink(missing_ok=True)
