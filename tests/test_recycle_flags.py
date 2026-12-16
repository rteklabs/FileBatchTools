import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

import recycle


class RecycleFlagTests(unittest.TestCase):
    def test_skip_normal_prompt_but_keep_permanent_delete_warning(self):
        with tempfile.TemporaryDirectory() as folder:
            original = Path(folder) / 'photo.png'
            original.write_bytes(b'test')
            op = Mock()
            op.PerformOperations.side_effect = lambda: (original.unlink(), 0)[1]
            op.GetAnyOperationsAborted.return_value = False
            pythoncom = SimpleNamespace(CoInitialize=Mock(), CoUninitialize=Mock(),
                CoCreateInstance=Mock(return_value=op), CLSCTX_INPROC_SERVER=1)
            shell = SimpleNamespace(CLSID_FileOperation=object(), IID_IFileOperation=object(),
                IID_IShellItem=object(), SHCreateItemFromParsingName=Mock())
            shellcon = SimpleNamespace(FOF_NOERRORUI=0x0400, FOFX_EARLYFAILURE=0x00100000,
                FOF_NOCONFIRMATION=0x0010, FOF_WANTNUKEWARNING=0x4000)
            win32com_shell = SimpleNamespace(shell=shell, shellcon=shellcon)
            modules = {'pythoncom': pythoncom, 'win32file': SimpleNamespace(GetDriveType=lambda _: 3),
                       'win32com': SimpleNamespace(shell=win32com_shell), 'win32com.shell': win32com_shell}
            with patch.object(recycle, 'check_recycle_available'), patch.dict('sys.modules', modules):
                recycle.recycle_original(original)
            flags = op.SetOperationFlags.call_args.args[0]
            for expected_flag in (0x0010, 0x4000, 0x00080000, 0x20000000, 0x0400, 0x00100000):
                self.assertTrue(flags & expected_flag)
            op.DeleteItem.assert_called_once()
            pythoncom.CoUninitialize.assert_called_once()


if __name__ == '__main__':
    unittest.main()
