from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from PIL import Image

from quick_settings import KEEP, REPLACE, SUBFOLDER
from test_replace import app


class JfifTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.folder = Path(temp.name)
        self.source = self.folder / '房屋.JFIF'
        exif = Image.Exif()
        exif[274] = 6  # embedded orientation retained by lossless normalization
        Image.new('RGB', (12, 10), (50, 100, 150)).save(self.source, format='JPEG', exif=exif)
        self.original_bytes = self.source.read_bytes()
        self.worker = SimpleNamespace()
        self.worker._convert = lambda job: app.App._convert(self.worker, job)

    def job(self, mode, target_format='JPEG (.jpg)'):
        def var(value): return SimpleNamespace(get=lambda: value)
        state = SimpleNamespace(files=[self.source], rename=var(False),
            convert=var(target_format), destination=var(mode), start=var('1'))
        jobs = app.App.build_jobs(state)
        self.assertEqual(len(jobs), 1)
        jobs[0].target.parent.mkdir(parents=True, exist_ok=True)
        return jobs[0]

    def test_copy_modes_recognize_jfif_and_preserve_bytes(self):
        self.assertTrue(app.is_image(self.source))
        for mode in (KEEP, SUBFOLDER):
            with self.subTest(mode=mode):
                job = self.job(mode)
                self.assertEqual(job.target.name, '房屋.jpg')
                self.worker._convert(job)
                self.assertEqual(job.target.read_bytes(), self.original_bytes)
                self.assertEqual(self.source.read_bytes(), self.original_bytes)
                self.assertFalse(job.replace_original)

    def test_replace_jfif_only_after_lossless_output_and_collision_safe(self):
        unrelated = self.source.with_suffix('.jpg')
        unrelated.write_bytes(b'unrelated')
        job = self.job(REPLACE)
        self.assertEqual(job.target.name, '房屋 (2).jpg')
        self.assertTrue(job.replace_original)
        def fake_recycle(path):
            self.assertEqual(path, self.source)
            self.assertEqual(job.target.read_bytes(), self.original_bytes)
            path.rename(self.folder / 'recycled.jfif')
        with patch.object(app, 'recycle_original', side_effect=fake_recycle) as recycle:
            app.App._replace_image(self.worker, job)
        recycle.assert_called_once()
        self.assertEqual(unrelated.read_bytes(), b'unrelated')
        self.assertFalse(self.source.exists())

    def test_jfif_converts_to_png(self):
        job = self.job(KEEP, 'PNG (.png)')
        self.worker._convert(job)
        with Image.open(job.target) as image:
            self.assertEqual(image.format, 'PNG')
            self.assertEqual(image.size, (10, 12))  # normal conversion auto-rotates

    def test_bad_jfif_never_recycled(self):
        self.source.write_bytes(b'invalid image')
        job = self.job(REPLACE)
        with patch.object(app, 'recycle_original') as recycle:
            with self.assertRaises(OSError):
                app.App._replace_image(self.worker, job)
        recycle.assert_not_called()
        self.assertTrue(self.source.exists())
        self.assertFalse(job.target.exists())

    def test_non_jpeg_with_jfif_extension_uses_real_conversion(self):
        Image.new('RGB', (8, 8)).save(self.source, format='PNG')
        job = self.job(KEEP)
        self.worker._convert(job)
        with Image.open(job.target) as image:
            self.assertEqual(image.format, 'JPEG')


if __name__ == '__main__':
    unittest.main()
