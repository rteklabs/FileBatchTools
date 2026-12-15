import tempfile
import unittest
from pathlib import Path
from toolbar_bridge import parse_launch

class ToolbarBridgeTests(unittest.TestCase):
    def test_unicode_and_multiple_files(self):
        with tempfile.TemporaryDirectory() as d:
            folder = Path(d)
            paths = [folder / '房屋 01.webp', folder / 'Photo & 02.png']
            for p in paths:
                p.touch()
            manifest = folder / 'selection.txt'
            manifest.write_bytes(('\r\n'.join(map(str, paths + [folder, paths[0]]))+'\r\n').encode('utf-16-le'))
            self.assertEqual(parse_launch(['--toolbar', 'jpeg', str(manifest)]), ('jpeg', list(map(str, paths))))
            self.assertFalse(manifest.exists())
    def test_empty_and_bom(self):
        with tempfile.TemporaryDirectory() as d:
            manifest = Path(d) / 'selection.txt'
            manifest.write_bytes(''.encode('utf-16'))
            self.assertEqual(parse_launch(['--toolbar', 'convert', str(manifest)]), ('convert', []))
            self.assertFalse(manifest.exists())
    def test_regular_launch(self):
        self.assertEqual(parse_launch(['example.jpg']), ('default', ['example.jpg']))
    def test_invalid_mode(self):
        with self.assertRaises(ValueError):
            parse_launch(['--toolbar', 'delete', 'example'])

if __name__ == '__main__':
    unittest.main()
