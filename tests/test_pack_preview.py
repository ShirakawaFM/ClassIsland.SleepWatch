import runpy
import tempfile
import unittest
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
pack_preview = runpy.run_path(str(ROOT / "pack-preview.py"))["pack_preview"]


class PreviewPackageTests(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.src = Path(work.name) / "src.cipx"
        self.dst = Path(work.name) / "preview.cipx"
        self.manifest = ROOT / "manifest.preview.yml"

    def test_replace_only_manifest(self):
        model = bytes(range(256)) * 8193
        with zipfile.ZipFile(self.src, "w") as z:
            z.writestr("models/", b"")
            z.writestr("models/test.bin", model)
            z.writestr("Manifest.yml", b"stable")
        pack_preview(self.src, self.dst, self.manifest)
        with zipfile.ZipFile(self.dst) as z:
            self.assertEqual(z.read("Manifest.yml"), self.manifest.read_bytes())
            self.assertEqual(z.read("models/test.bin"), model)
            self.assertTrue(z.getinfo("models/").is_dir())

    def test_invalid_input_keeps_previous_output(self):
        self.dst.write_bytes(b"previous")
        for names in (["nested/manifest.yml"], ["manifest.yml", "MANIFEST.yml"]):
            with zipfile.ZipFile(self.src, "w") as z:
                for name in names:
                    z.writestr(name, b"stable")
            with self.assertRaises(ValueError):
                pack_preview(self.src, self.dst, self.manifest)
            self.assertEqual(self.dst.read_bytes(), b"previous")
