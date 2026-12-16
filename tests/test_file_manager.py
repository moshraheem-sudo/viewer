import unittest
import tempfile
import os
from PyQt6.QtWidgets import QApplication
from omniview.file_manager.operations import FileManager, FavoritesManager

app = QApplication.instance() or QApplication([])

class TestFileManager(unittest.TestCase):
    def setUp(self):
        self.tmpdir = tempfile.TemporaryDirectory()

    def tearDown(self):
        self.tmpdir.cleanup()

    def test_rename_and_copy(self):
        orig_file = os.path.join(self.tmpdir.name, "orig.txt")
        with open(orig_file, "w") as f:
            f.write("hello")

        # Test Rename
        ok, new_path, msg = FileManager.rename_file(orig_file, "renamed.txt")
        self.assertTrue(ok)
        self.assertTrue(os.path.isfile(new_path))
        self.assertFalse(os.path.isfile(orig_file))

        # Test Copy
        sub_dir = os.path.join(self.tmpdir.name, "sub")
        os.makedirs(sub_dir)
        ok_cp, dest_path, msg_cp = FileManager.copy_file(new_path, sub_dir)
        self.assertTrue(ok_cp)
        self.assertTrue(os.path.isfile(dest_path))

    def test_favorites(self):
        fav_mgr = FavoritesManager()
        test_file = os.path.join(self.tmpdir.name, "fav.jpg")
        with open(test_file, "w") as f:
            f.write("test")

        # Toggle favorite on
        added = fav_mgr.toggle_favorite(test_file)
        self.assertTrue(added)
        self.assertTrue(fav_mgr.is_favorite(test_file))

        # Toggle favorite off
        removed = fav_mgr.toggle_favorite(test_file)
        self.assertFalse(removed)
        self.assertFalse(fav_mgr.is_favorite(test_file))

if __name__ == "__main__":
    unittest.main()

