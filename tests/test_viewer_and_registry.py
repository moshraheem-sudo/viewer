import unittest
import os
import tempfile
import sys
from PIL import Image

from PyQt6.QtWidgets import QApplication
from PyQt6.QtCore import Qt, QPoint, QSize
from PyQt6.QtGui import QImage

from omniview import IMAGE_EXTENSIONS, MEDIA_EXTENSIONS, RAW_EXTENSIONS
from omniview.viewer.image_viewer import ImageViewerWidget
from omniview.image_processing.image_loader import ImageLoader
from omniview.windows_integration.registry import register_as_default_photo_viewer, get_target_exe_path

_APP = None
def get_qapp():
    global _APP
    if _APP is None:
        _APP = QApplication.instance() or QApplication(sys.argv[:1])
    return _APP

class TestViewerAndRegistry(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        get_qapp()
        cls.temp_dir = tempfile.TemporaryDirectory()

    @classmethod
    def tearDownClass(cls):
        cls.temp_dir.cleanup()

    def test_raw_extensions_present(self):
        for ext in ('.cr2', '.nef', '.arw', '.dng'):
            self.assertIn(ext, RAW_EXTENSIONS)
            self.assertIn(ext, IMAGE_EXTENSIONS)
            self.assertIn(ext, MEDIA_EXTENSIONS)

    def test_image_viewer_pinch_and_zoom(self):
        viewer = ImageViewerWidget()
        
        # Create a test image
        img_path = os.path.join(self.temp_dir.name, "test_zoom.png")
        im = Image.new("RGB", (400, 300), color=(255, 100, 50))
        im.save(img_path)

        ok = viewer.load_image(img_path)
        self.assertTrue(ok)
        self.assertFalse(viewer.master_image.isNull())

        # Test initial zoom
        old_zoom = viewer.zoom_factor
        self.assertGreater(old_zoom, 0)

        # Test wheel zoom at position
        viewer._zoom_at_position(0.2, QPoint(100, 100))
        self.assertGreater(viewer.zoom_factor, old_zoom)

        # Test zoom out
        current_zoom = viewer.zoom_factor
        viewer._zoom_at_position(-0.3, QPoint(100, 100))
        self.assertLess(viewer.zoom_factor, current_zoom)

    def test_target_exe_path(self):
        target = get_target_exe_path()
        self.assertTrue(len(target) > 0)
        self.assertTrue(target.startswith('"'))
        self.assertTrue(target.endswith('"'))

    def test_windows_registry_integration(self):
        if sys.platform != "win32":
            return
        ok, msg = register_as_default_photo_viewer()
        self.assertTrue(ok, f"Registry failed: {msg}")
        self.assertIn("OmniView", msg)

if __name__ == "__main__":
    unittest.main()

