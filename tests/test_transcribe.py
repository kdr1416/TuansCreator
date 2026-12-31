import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from tools import transcribe


@unittest.skipUnless(sys.platform == "win32", "Windows only")
class CudaFilesTest(unittest.TestCase):
    def folders(self, *names):
        with tempfile.TemporaryDirectory() as tmp:
            for name in names:
                (Path(tmp) / "Lib/site-packages" / name).mkdir(parents=True)
            with mock.patch.object(sys, "prefix", tmp), mock.patch.object(os, "add_dll_directory"), \
                    mock.patch.dict(os.environ, {"PATH": "before"}):
                transcribe.add_cuda_dlls()
                return os.environ["PATH"].replace(tmp, "").replace("\\", "/")

    def test_uses_the_files_that_come_with_torch(self):
        self.assertEqual(self.folders("torch/lib"), "/Lib/site-packages/torch/lib;before")

    def test_the_separate_nvidia_packages_win(self):
        self.assertEqual(self.folders("torch/lib", "nvidia/cublas/bin"),
                         "/Lib/site-packages/nvidia/cublas/bin;before")


if __name__ == "__main__":
    unittest.main()
