"""Open-Shell %4 selection-list adapter. No shell commands or background process."""
from pathlib import Path

MODES = {'rename', 'convert', 'jpeg'}


def parse_launch(args):
    if not args or args[0] != '--toolbar':
        return 'default', args
    if len(args) != 3 or args[1] not in MODES:
        raise ValueError('Expected --toolbar rename|convert|jpeg <selection-list>.')
    mode, manifest = args[1], Path(args[2])
    if not manifest.is_file():
        raise ValueError('Explorer selection list is missing. Select files first.')
    # Open-Shell creates a UTF-16 LE file without a BOM; tolerate a BOM too.
    raw = manifest.read_bytes()
    decoded = raw.decode('utf-16' if raw.startswith((b'\xff\xfe', b'\xfe\xff')) else 'utf-16-le')
    # Only explicitly selected existing files; never expand a selected directory.
    paths = list(dict.fromkeys(line for line in decoded.splitlines() if line and Path(line).is_file()))
    # The host's documented contract delegates temporary-list cleanup to us.
    manifest.unlink()
    return mode, paths
