import unittest
import tempfile
import os
from PIL import Image
from PyQt6.QtWidgets import QApplication
from PyQt6.QtCore import QSize
from omniview.image_processing.image_loader import ImageLoader
from omniview.image_processing.tiff_handler import TiffHandler
from omniview.image_processing.gif_handler import GifController

app = QApplication.instance() or QApplication([])

class TestImageLoader(unittest.TestCase):
    def setUp(self):
        self.tmpdir = tempfile.TemporaryDirectory()

    def tearDown(self):
        self.tmpdir.cleanup()

    def test_load_png_jpg_webp(self):
        for fmt, ext in [("PNG", ".png"), ("JPEG", ".jpg"), ("WEBP", ".webp")]:
            path = os.path.join(self.tmpdir.name, f"test{ext}")
            im = Image.new("RGB", (200, 150), color=(100, 150, 200))
            im.save(path, fmt)

            w, h, detected_fmt = ImageLoader.get_image_info(path)
            self.assertEqual((w, h), (200, 150))

            qimg = ImageLoader.load_image(path)
            self.assertFalse(qimg.isNull())
            self.assertEqual(qimg.width(), 200)
            self.assertEqual(qimg.height(), 150)

    def test_multipage_tiff(self):
        path = os.path.join(self.tmpdir.name, "multi.tiff")
        page1 = Image.new("RGB", (100, 100), color=(255, 0, 0))
        page2 = Image.new("RGB", (120, 80), color=(0, 255, 0))
        page1.save(path, save_all=True, append_images=[page2])

        count = TiffHandler.get_page_count(path)
        self.assertEqual(count, 2)

        p1_img = TiffHandler.load_page(path, 0)
        self.assertFalse(p1_img.isNull())
        self.assertEqual((p1_img.width(), p1_img.height()), (100, 100))

        p2_img = TiffHandler.load_page(path, 1)
        self.assertFalse(p2_img.isNull())
        self.assertEqual((p2_img.width(), p2_img.height()), (120, 80))

    def test_animated_gif(self):
        path = os.path.join(self.tmpdir.name, "anim.gif")
        frame1 = Image.new("RGB", (50, 50), color=(255, 0, 0))
        frame2 = Image.new("RGB", (50, 50), color=(0, 0, 255))
        frame1.save(path, save_all=True, append_images=[frame2], duration=100, loop=0)

        ctrl = GifController()
        is_anim = ctrl.load_gif(path)
        self.assertTrue(is_anim)
        self.assertTrue(ctrl.is_animated())
        self.assertGreaterEqual(ctrl.frame_count(), 2)
        ctrl.stop()

if __name__ == "__main__":
    unittest.main()

