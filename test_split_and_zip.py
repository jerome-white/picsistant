import importlib.util
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SCRIPT = ROOT / 'split-and-zip.py'


def load_module():
    spec = importlib.util.spec_from_file_location('split_and_zip', SCRIPT)
    module = importlib.util.module_from_spec(spec)
    sys.path.insert(0, str(ROOT))
    try:
        spec.loader.exec_module(module)
    finally:
        sys.path.remove(str(ROOT))
    return module


class MemberNameTest(unittest.TestCase):
    def setUp(self):
        self.module = load_module()
        self.root = Path('/photos/card1')

    def test_file_in_a_subfolder_keeps_its_relative_path(self):
        name = self.module.member_name(self.root, self.root / 'day1' / 'DSC_0001.JPG')
        self.assertEqual(Path('day1/DSC_0001.JPG'), name)

    def test_file_at_the_root_keeps_its_bare_name(self):
        name = self.module.member_name(self.root, self.root / 'DSC_0001.JPG')
        self.assertEqual(Path('DSC_0001.JPG'), name)

    def test_size_counts_the_relative_path(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            shallow = root / 'DSC_0001.JPG'
            deep = root / 'a' / 'b' / 'DSC_0001.JPG'
            deep.parent.mkdir(parents=True)
            shallow.write_bytes(b'x')
            deep.write_bytes(b'x')

            namer = self.module.ArchiveNamer(root)
            archiver = self.module.ArchiveManager(namer, 1e9, root)
            # the stored name appears in both the local header and the central directory entry
            self.assertEqual(2 * len('a/b/'.encode()), archiver.size(deep) - archiver.size(shallow))


class ArchiveTest(unittest.TestCase):
    def test_same_named_files_in_different_folders_are_both_kept(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / 'card1'
            output = Path(tmp) / 'out'
            output.mkdir()
            (root / 'day1').mkdir(parents=True)
            (root / 'day2').mkdir()
            (root / 'day1' / 'DSC_0001.JPG').write_bytes(b'AAA')
            (root / 'day2' / 'DSC_0001.JPG').write_bytes(b'BBB')
            (root / 'DSC_0001.JPG').write_bytes(b'CCC')

            result = subprocess.run(
                [sys.executable, '-W', 'error::UserWarning', str(SCRIPT),
                 '--images', str(root), '--output', str(output),
                 '--gb-limit', '1', '--workers', '1'],
                capture_output=True, text=True
            )
            self.assertEqual(0, result.returncode, result.stderr)

            archives = list(output.glob('*.zip'))
            self.assertEqual(1, len(archives))
            with zipfile.ZipFile(archives[0]) as fp:
                members = {name.split('/', 1)[1]: fp.read(name) for name in fp.namelist()}
            self.assertEqual(
                {
                    'day1/DSC_0001.JPG': b'AAA',
                    'day2/DSC_0001.JPG': b'BBB',
                    'DSC_0001.JPG': b'CCC',
                },
                members
            )


if __name__ == '__main__':
    unittest.main()
