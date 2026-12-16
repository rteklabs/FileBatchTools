import importlib.machinery
import importlib.util
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from PIL import Image

from quick_settings import KEEP, REPLACE, RENAME, load_quick_output, save_quick_output

loader = importlib.machinery.SourceFileLoader('filebatch_test_app', str(Path(__file__).resolve().parents[1] / 'filebatch.pyw'))
spec = importlib.util.spec_from_loader(loader.name, loader)
app = importlib.util.module_from_spec(spec)
sys.modules[loader.name] = app
loader.exec_module(app)


class ReplaceTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.folder = Path(self.temp.name)
        self.original = self.folder / '照片.png'
        Image.new('RGBA', (12, 10), (0, 0, 0, 0)).save(self.original)
        self.target = self.original.with_suffix('.jpg')
        self.job = app.Job(self.original, self.target, 'Convert + recycle original', 'JPEG', True)
        self.worker = SimpleNamespace()
        self.worker._convert = lambda job: app.App._convert(self.worker, job)

    def test_verified_output_before_recycling(self):
        def fake_recycle(source):
            self.assertEqual(source, self.original)
            with Image.open(self.target) as converted:
                self.assertEqual(converted.format, 'JPEG')
                self.assertEqual(converted.getpixel((0, 0)), (255, 255, 255))
            self.assertTrue(source.exists())
            source.rename(self.folder / 'recycled.png')
        with patch.object(app, 'recycle_original', side_effect=fake_recycle) as recycle:
            app.App._replace_image(self.worker, self.job)
        recycle.assert_called_once()
        self.assertFalse(self.original.exists())
        self.assertTrue((self.folder / 'recycled.png').exists())

    def test_failed_decode_never_recycles(self):
        self.original.write_bytes(b'not an image')
        with patch.object(app, 'recycle_original') as recycle:
            with self.assertRaises(OSError):
                app.App._replace_image(self.worker, self.job)
        recycle.assert_not_called()
        self.assertEqual(self.original.read_bytes(), b'not an image')
        self.assertFalse(self.target.exists())

    def test_collision_never_overwrites(self):
        self.target.write_bytes(b'unrelated')
        with patch.object(app, 'recycle_original') as recycle:
            with self.assertRaises(FileExistsError):
                app.App._replace_image(self.worker, self.job)
        recycle.assert_not_called()
        self.assertEqual(self.target.read_bytes(), b'unrelated')
        self.assertTrue(self.original.exists())

    def test_recycle_failure_keeps_both(self):
        with patch.object(app, 'recycle_original', side_effect=OSError('unavailable')):
            with self.assertRaisesRegex(OSError, 'Converted copy saved'):
                app.App._replace_image(self.worker, self.job)
        self.assertTrue(self.original.exists())
        self.assertTrue(self.target.exists())

    def test_modified_source_never_recycled(self):
        def convert_and_modify(job):
            app.App._convert(self.worker, job)
            self.original.write_bytes(b'new original content')
        self.worker._convert = convert_and_modify
        with patch.object(app, 'recycle_original') as recycle:
            with self.assertRaisesRegex(OSError, 'Original changed'):
                app.App._replace_image(self.worker, self.job)
        recycle.assert_not_called()
        self.assertEqual(self.original.read_bytes(), b'new original content')

    def test_preview_skips_jpeg_and_nonimages_and_respects_collision(self):
        existing = self.target
        existing.touch()
        jpeg = self.folder / 'already.JPEG'
        jpeg.touch()
        other = self.folder / 'notes.txt'
        other.touch()
        def var(v): return SimpleNamespace(get=lambda: v)
        state = SimpleNamespace(files=[self.original, existing, jpeg, other],
            rename=var(False), convert=var('JPEG (.jpg)'), destination=var(REPLACE),
            start=var('1'))
        jobs = app.App.build_jobs(state)
        self.assertEqual(len(jobs), 1)
        self.assertTrue(jobs[0].replace_original)
        self.assertEqual(jobs[0].target.name, '照片 (2).jpg')
        state.rename = var(True)
        with self.assertRaises(ValueError):
            app.App.build_jobs(state)

    def test_preference_roundtrip_and_invalid_default(self):
        path = self.folder / 'settings.json'
        self.assertIsNone(load_quick_output(path))
        for mode in (KEEP, REPLACE):
            save_quick_output(mode, path)
            self.assertEqual(load_quick_output(path), mode)
        with self.assertRaises(ValueError):
            save_quick_output(RENAME, path)
        path.write_text('{"quick_jpeg_output": "invalid"}')
        self.assertIsNone(load_quick_output(path))
        save_quick_output(None, path)
        self.assertFalse(path.exists())


if __name__ == '__main__':
    unittest.main()
