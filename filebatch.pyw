"""FileBatch Tools — Explorer-friendly bulk rename and photo conversion."""
from __future__ import annotations

import os
import re
import shutil
import sys
import tempfile
import tkinter as tk
from dataclasses import dataclass
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

from quick_settings import SUBFOLDER, KEEP, REPLACE, RENAME, load_quick_output, save_quick_output
from recycle import check_recycle_available, recycle_original

try:
    from PIL import Image, ImageOps, ImageSequence, features
    PIL_ERROR = None
except ImportError as exc:
    Image = ImageOps = ImageSequence = features = None
    PIL_ERROR = str(exc)

if Image is not None:
    try:
        import pillow_heif
        pillow_heif.register_heif_opener()
        HEIF_ENABLED = True
    except (ImportError, RuntimeError, OSError):
        HEIF_ENABLED = False
else:
    HEIF_ENABLED = False

APP_NAME = 'FileBatch Tools'
IMAGE_EXTENSIONS = {'.jpg', '.jpeg', '.jfif', '.png', '.webp', '.bmp', '.gif', '.tif', '.tiff', '.heic', '.heif', '.avif', '.ico'}
TARGET_FORMATS = {'Keep original': None, 'JPEG (.jpg)': ('JPEG', '.jpg'), 'PNG (.png)': ('PNG', '.png'), 'WebP (.webp)': ('WEBP', '.webp'), 'BMP (.bmp)': ('BMP', '.bmp'), 'TIFF (.tif)': ('TIFF', '.tif')}
INVALID = re.compile(r'[<>:"/\\|?*\x00-\x1f]')
RESERVED = {'CON', 'PRN', 'AUX', 'NUL'} | {f'COM{i}' for i in range(1, 10)} | {f'LPT{i}' for i in range(1, 10)}


def safe_stem(stem: str) -> str:
    stem = INVALID.sub('_', stem).strip().rstrip('. ')
    if stem.upper().split('.')[0] in RESERVED:
        stem = '_' + stem
    return stem[:180].rstrip('. ') or 'Untitled'


def is_image(path: Path) -> bool:
    return path.suffix.lower() in IMAGE_EXTENSIONS


def unique_path(dest: Path, reserved: set[str], source_paths: set[str], allow_source: bool = False) -> Path:
    candidate = dest
    index = 2
    while (str(candidate).lower() in reserved or
           (candidate.exists() and not (allow_source and str(candidate).lower() in source_paths))):
        candidate = dest.with_name(f'{dest.stem} ({index}){dest.suffix}')
        index += 1
    reserved.add(str(candidate).lower())
    return candidate


@dataclass
class Job:
    source: Path
    target: Path
    action: str
    format_name: str | None
    replace_original: bool = False


class App(tk.Tk):
    def __init__(self, startup_paths: list[str], mode: str = "default"):
        super().__init__()
        self.title(APP_NAME + '  ·  Rename + Convert')
        self.geometry('1060x720')
        self.minsize(820, 570)
        self.files: list[Path] = []
        self.jobs: list[Job] = []
        self.pattern = tk.StringVar(value='Photo {n:02}')
        self.start = tk.StringVar(value='1')
        self.rename = tk.BooleanVar(value=mode not in ('convert', 'jpeg'))
        self.convert = tk.StringVar(value='JPEG (.jpg)' if mode in ('convert', 'jpeg') else 'Keep original')
        self.mode = mode
        remembered = load_quick_output() if mode == 'jpeg' else None
        self.destination = tk.StringVar(value=RENAME if mode == 'rename' else (remembered or KEEP) if mode == 'jpeg' else SUBFOLDER)
        self.remember_quick = tk.BooleanVar(value=remembered is not None)
        self.include_subfolders = tk.BooleanVar(value=False)
        self.status = tk.StringVar(value='Add files, or select files in Explorer → Send to → FileBatch Tools.')
        self._setup_ui()
        self.add_paths(startup_paths)
        if mode == 'jpeg' and remembered and self.jobs:
            self.after(150, self.process)
        for variable in (self.pattern, self.start, self.rename, self.convert, self.destination):
            variable.trace_add('write', lambda *_: self.refresh_preview())

    def _setup_ui(self):
        style = ttk.Style(self)
        try:
            style.theme_use('vista')
        except tk.TclError:
            pass
        root = ttk.Frame(self, padding=16)
        root.pack(fill='both', expand=True)
        top = ttk.Frame(root)
        top.pack(fill='x')
        ttk.Label(top, text='FileBatch Tools', font=('Segoe UI Semibold', 18)).pack(side='left')
        ttk.Button(top, text='Add files', command=self.add_files).pack(side='right', padx=(8, 0))
        ttk.Button(top, text='Add folder', command=self.add_folder).pack(side='right', padx=(8, 0))
        ttk.Button(top, text='Clear list', command=self.clear).pack(side='right')

        settings = ttk.LabelFrame(root, text='1  Choose what to do', padding=12)
        settings.pack(fill='x', pady=(12, 10))
        r1 = ttk.Frame(settings)
        r1.pack(fill='x', pady=3)
        ttk.Checkbutton(r1, text='Batch rename', variable=self.rename).pack(side='left')
        ttk.Label(r1, text='Name pattern:').pack(side='left', padx=(18, 6))
        ttk.Entry(r1, textvariable=self.pattern, width=38).pack(side='left', fill='x', expand=True)
        ttk.Label(r1, text='Start:').pack(side='left', padx=(16, 6))
        ttk.Entry(r1, textvariable=self.start, width=6).pack(side='left')
        r2 = ttk.Frame(settings)
        r2.pack(fill='x', pady=9)
        ttk.Label(r2, text='Convert image to:').pack(side='left')
        ttk.Combobox(r2, textvariable=self.convert, values=list(TARGET_FORMATS), state='readonly', width=19).pack(side='left', padx=(8, 18))
        ttk.Label(r2, text='Output:').pack(side='left')
        ttk.Combobox(r2, textvariable=self.destination,
                     values=[SUBFOLDER, KEEP, REPLACE, RENAME],
                     state='readonly', width=31).pack(side='left', padx=(8, 0))
        if self.mode == 'jpeg':
            ttk.Checkbutton(settings, text='Remember Quick JPEG output (always confirm before processing)',
                            variable=self.remember_quick).pack(anchor='w')
        ttk.Label(settings, text='Patterns: {n} = number, {n:02} = 01, 02..., {original} = original name. Non-image files can be renamed but not converted.', foreground='#526171').pack(anchor='w')

        previews = ttk.LabelFrame(root, text='2  Preview — check output names and actions', padding=(8, 10, 8, 8))
        previews.pack(fill='both', expand=True)
        columns = ('original', 'new', 'action')
        self.tree = ttk.Treeview(previews, columns=columns, show='headings', selectmode='extended')
        self.tree.heading('original', text='Original file')
        self.tree.heading('new', text='New file')
        self.tree.heading('action', text='Action')
        self.tree.column('original', width=320)
        self.tree.column('new', width=400)
        self.tree.column('action', width=190)
        scrollbar = ttk.Scrollbar(previews, orient='vertical', command=self.tree.yview)
        self.tree.configure(yscrollcommand=scrollbar.set)
        self.tree.pack(side='left', fill='both', expand=True)
        scrollbar.pack(side='right', fill='y')

        bottom = ttk.Frame(root)
        bottom.pack(fill='x', pady=(12, 0))
        ttk.Label(bottom, textvariable=self.status, wraplength=770).pack(side='left', fill='x', expand=True)
        self.run_button = ttk.Button(bottom, text='Process files', command=self.process)
        self.run_button.pack(side='right', padx=(10, 0))
        ttk.Button(bottom, text='Remove selected', command=self.remove_selected).pack(side='right')

    def add_paths(self, items):
        discovered = []
        for item in items:
            path = Path(item)
            if path.is_dir():
                try:
                    iterator = path.rglob('*') if self.include_subfolders.get() else path.iterdir()
                    discovered.extend(p for p in iterator if p.is_file() and 'FileBatch Output' not in p.parts)
                except OSError:
                    continue
            elif path.is_file():
                discovered.append(path)
        old = {str(p).lower() for p in self.files}
        for path in discovered:
            if str(path).lower() not in old:
                self.files.append(path)
                old.add(str(path).lower())
        self.refresh_preview()

    def add_files(self):
        paths = filedialog.askopenfilenames(title='Choose files to rename or convert')
        self.add_paths(paths)

    def add_folder(self):
        path = filedialog.askdirectory(title='Choose a folder')
        if path:
            self.add_paths([path])

    def clear(self):
        self.files.clear()
        self.refresh_preview()

    def remove_selected(self):
        selected = {int(item) for item in self.tree.selection()}
        self.files = [p for i, p in enumerate(self.files) if i not in selected]
        self.refresh_preview()

    def build_jobs(self) -> list[Job]:
        if not self.files:
            return []
        do_rename = self.rename.get()
        fmt = TARGET_FORMATS[self.convert.get()]
        if not do_rename and fmt is None:
            raise ValueError('Enable Batch rename or choose a conversion format.')
        mode = self.destination.get()
        if mode.startswith('Rename originals') and fmt is not None:
            raise ValueError('Rename originals is available only without image conversion. Choose another output mode.')
        replacing = mode == REPLACE
        if replacing and (fmt is None or do_rename):
            raise ValueError('Replace originals is conversion only. Turn off Batch rename and choose an image format.')
        try:
            number = int(self.start.get())
        except ValueError:
            raise ValueError('Start number must be an integer.')
        reserved = set()
        sources = {str(p).lower() for p in self.files}
        jobs = []
        for src in self.files:
            image = is_image(src)
            # Already-target-format images need no replacement; avoid lossy re-encoding.
            # .jfif deliberately remains eligible for standardizing to .jpg.
            if replacing and (not image or src.suffix.lower() in {
                'JPEG': ('.jpg', '.jpeg'), 'TIFF': ('.tif', '.tiff')
            }.get(fmt[0], (fmt[1],))):
                continue
            stem = src.stem
            if do_rename:
                try:
                    stem = self.pattern.get().format(n=number, original=src.stem)
                except (ValueError, KeyError, IndexError) as exc:
                    raise ValueError(f'Invalid name pattern: {exc}') from exc
            number += 1
            suffix = fmt[1] if image and fmt else src.suffix
            if not image and not do_rename:
                continue
            stem = safe_stem(stem)
            if mode.startswith('Subfolder'):
                folder = src.parent / 'FileBatch Output'
            else:
                folder = src.parent
            candidate = folder / (stem + suffix)
            if mode.startswith('Rename originals') and candidate == src:
                continue
            target = unique_path(candidate, reserved, sources, allow_source=mode.startswith('Rename originals'))
            action = 'Convert' if image and fmt else 'Rename'
            if image and fmt and do_rename:
                action = 'Rename + convert'
            if replacing:
                action = 'Convert + recycle original'
            jobs.append(Job(src, target, action, fmt[0] if image and fmt else None, replacing))
        return jobs

    def refresh_preview(self):
        for item in self.tree.get_children():
            self.tree.delete(item)
        try:
            self.jobs = self.build_jobs()
        except ValueError as exc:
            self.jobs = []
            self.status.set(str(exc))
            self.run_button.configure(state='disabled')
            return
        for i, job in enumerate(self.jobs):
            self.tree.insert('', 'end', iid=str(self.files.index(job.source)), values=(job.source.name, job.target.name, job.action))
        note = ' · Non-images and already-target-format files skipped.' if self.destination.get() == REPLACE else ''
        self.status.set(f'{len(self.files)} file(s) selected · {len(self.jobs)} action(s) ready' + note)
        self.run_button.configure(state='normal' if self.jobs else 'disabled')

    def process(self):
        if not self.jobs:
            return
        if PIL_ERROR and any(job.format_name for job in self.jobs):
            messagebox.showerror('Pillow missing', 'Image conversion requires Pillow. Run install.bat.\n\n' + PIL_ERROR)
            return
        if any(job.source.suffix.lower() in ('.heic', '.heif') and job.format_name for job in self.jobs) and not HEIF_ENABLED:
            messagebox.showerror('HEIC support missing', 'Install optional HEIC support by running: py -m pip install pillow-heif')
            return
        inplace = self.destination.get().startswith('Rename originals')
        replacing = self.destination.get() == REPLACE
        description = 'rename the original files' if inplace else 'create new files and keep the originals'
        if replacing:
            try:
                check_recycle_available()
            except OSError as exc:
                messagebox.showerror('Replace originals unavailable', str(exc))
                return
            description = ('create and verify converted images, then request Windows to move each original to the Recycle Bin. '
                           'If recycling fails, both files are kept when possible')
        warning = ('\nConversion can lose metadata, transparency, animation or quality. '
                   'Routine Recycle Bin prompts are suppressed; cancel any Windows warning about permanent deletion. Recycle Bin retention depends on Windows settings.' if replacing else '')
        if not messagebox.askyesno('Confirm batch operation', f'Process {len(self.jobs)} file(s)?\n\nThis will {description}.\nExisting files will not be overwritten.' + warning, default='no' if replacing else 'yes'):
            return
        if self.mode == 'jpeg':
            try:
                remember = (self.remember_quick.get() and not self.rename.get() and
                            self.convert.get() == 'JPEG (.jpg)' and not inplace)
                save_quick_output(self.destination.get() if remember else None)
            except OSError as exc:
                messagebox.showwarning('Preference not saved', str(exc))
        self.run_button.configure(state='disabled')
        self.update_idletasks()
        success = 0
        errors = []
        replaced_sources = []
        if inplace:
            success, errors = self._rename_originals()
        else:
            for job in self.jobs:
                try:
                    job.target.parent.mkdir(parents=True, exist_ok=True)
                    # Re-check collision: another program may have created the output since preview.
                    if job.target.exists():
                        raise FileExistsError(f'Output already exists: {job.target.name} (refresh preview)')
                    if job.replace_original:
                        self._replace_image(job)
                        replaced_sources.append(job.source)
                    elif job.format_name:
                        self._convert(job)
                    else:
                        shutil.copy2(job.source, job.target)
                    success += 1
                except Exception as exc:
                    errors.append(f'{job.source.name}: {exc}')
                self.status.set(f'Processing {success + len(errors)}/{len(self.jobs)} · Success: {success} · Errors: {len(errors)}')
                self.update_idletasks()
        if replacing:
            self.files = [p for p in self.files if p not in replaced_sources]
        self.refresh_preview()
        message = f'Completed: {success} file(s).'
        if errors:
            message += f'\nFailed: {len(errors)}\n\n' + '\n'.join(errors[:8])
        (messagebox.showwarning if errors else messagebox.showinfo)('Batch finished', message)

    def _replace_image(self, job: Job):
        if job.source.is_symlink() or job.source.resolve() == job.target.resolve():
            raise ValueError('Replace originals requires distinct regular source and output files.')
        def fingerprint(path):
            stat = path.stat()
            return stat.st_dev, stat.st_ino, stat.st_size, stat.st_mtime_ns, stat.st_ctime_ns
        original = fingerprint(job.source)
        self._convert(job)
        try:
            if fingerprint(job.source) != original:
                raise OSError('Original changed during conversion.')
            with Image.open(job.target) as output:
                output.load()
                if output.format != job.format_name:
                    raise OSError('Output format verification failed.')
            if fingerprint(job.source) != original:
                raise OSError('Original changed during verification.')
            recycle_original(job.source)
        except Exception as exc:
            raise OSError(f'Converted copy saved as {job.target.name}; recycling not confirmed: {exc}') from exc

    def _convert(self, job: Job):
        with Image.open(job.source) as im:
            fmt = job.format_name
            # JFIF uses JPEG encoding. Preserve the exact bytes and embedded
            # metadata when normalizing a real JFIF/JPEG to a .jpg file.
            # For other encodings masquerading as .jfif, use regular conversion.
            passthrough = (job.source.suffix.lower() == '.jfif' and
                           fmt == 'JPEG' and im.format == 'JPEG')
            if passthrough:
                expected_size = im.size
            else:
                # For animated inputs, export the first frame. Maintain correct phone rotation.
                im.seek(0)
                frame = ImageOps.exif_transpose(im.copy())
                if fmt in ('JPEG', 'BMP'):
                    if frame.mode in ('RGBA', 'LA') or ('transparency' in frame.info):
                        rgba = frame.convert('RGBA')
                        background = Image.new('RGB', rgba.size, 'white')
                        background.paste(rgba, mask=rgba.getchannel('A'))
                        frame = background
                    else:
                        frame = frame.convert('RGB')
                elif fmt == 'PNG' and frame.mode not in ('RGB', 'RGBA', 'L', 'LA', 'P'):
                    frame = frame.convert('RGBA')
                elif fmt == 'WEBP' and frame.mode not in ('RGB', 'RGBA'):
                    frame = frame.convert('RGBA' if 'A' in frame.getbands() else 'RGB')
                options = {}
                if fmt == 'JPEG':
                    options = {'quality': 92, 'optimize': True}
                elif fmt == 'WEBP':
                    options = {'quality': 92, 'method': 4}
                expected_size = frame.size
            # Atomic output: save to temporary file then rename after successful encoding.
            fd, tempname = tempfile.mkstemp(prefix='.filebatch-', suffix=job.target.suffix, dir=job.target.parent)
            os.close(fd)
            try:
                if passthrough:
                    shutil.copyfile(job.source, tempname)
                else:
                    frame.save(tempname, format=fmt, **options)
                with Image.open(tempname) as output:
                    output.load()
                    if output.format != fmt or output.size != expected_size:
                        raise OSError('Encoded image verification failed.')
                # Windows rename fails on existing targets; POSIX rename would overwrite.
                if os.name == 'nt':
                    os.rename(tempname, job.target)
                else:
                    os.link(tempname, job.target)
            finally:
                if os.path.exists(tempname):
                    os.unlink(tempname)

    def _rename_originals(self):
        # Stage all source filenames first so rename cycles (A -> B, B -> A) are safe.
        staged: list[tuple[Path, Path, Path]] = []
        errors = []
        try:
            for job in self.jobs:
                fd, tempname = tempfile.mkstemp(prefix='.filebatch-rename-', dir=job.source.parent)
                os.close(fd)
                os.unlink(tempname)
                tmp = Path(tempname)
                job.source.rename(tmp)
                staged.append((job.source, tmp, job.target))
            for original, tmp, target in staged:
                if target.exists():
                    raise FileExistsError(f'Destination appeared during rename: {target.name}')
                tmp.rename(target)
            return len(staged), []
        except Exception as exc:
            errors.append(str(exc))
            # Best-effort rollback after a partially completed operation.
            for original, tmp, target in reversed(staged):
                current = tmp if tmp.exists() else target
                try:
                    if current.exists() and not original.exists():
                        current.rename(original)
                except Exception as rollback_exc:
                    errors.append(f'Rollback failed for {original.name}: {rollback_exc}')
            return 0, errors


if __name__ == '__main__':
    from toolbar_bridge import parse_launch
    try:
        mode, paths = parse_launch(sys.argv[1:])
    except (ValueError, OSError) as exc:
        root = tk.Tk()
        root.withdraw()
        messagebox.showerror(APP_NAME, str(exc))
        root.destroy()
        sys.exit(1)
    if mode != 'default' and not paths:
        root = tk.Tk()
        root.withdraw()
        messagebox.showinfo(APP_NAME, 'Select one or more files in Explorer first.')
        root.destroy()
        sys.exit(0)
    app = App(paths, mode)
    app.mainloop()
