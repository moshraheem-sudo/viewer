import unittest
import tempfile
import os
from PyQt6.QtGui import QImage, QColor
from PyQt6.QtCore import QSize
from omniview.cache.image_cache import MemoryImageCache, DiskThumbnailCache

class TestImageCache(unittest.TestCase):
    def test_memory_cache_lru(self):
        cache = MemoryImageCache(max_items=3, max_bytes=100 * 1024 * 1024)

        with tempfile.TemporaryDirectory() as tmpdir:
            f1 = os.path.join(tmpdir, "img1.png")
            f2 = os.path.join(tmpdir, "img2.png")
            f3 = os.path.join(tmpdir, "img3.png")
            f4 = os.path.join(tmpdir, "img4.png")

            for f in (f1, f2, f3, f4):
                img = QImage(50, 50, QImage.Format.Format_RGB32)
                img.fill(QColor("blue"))
                img.save(f, "PNG")

            img1 = QImage(f1)
            img2 = QImage(f2)
            img3 = QImage(f3)
            img4 = QImage(f4)

            cache.put(f1, img1)
            cache.put(f2, img2)
            cache.put(f3, img3)

            self.assertIsNotNone(cache.get(f1))
            self.assertIsNotNone(cache.get(f2))
            self.assertIsNotNone(cache.get(f3))

            # Adding 4th item should evict oldest (f1)
            cache.put(f4, img4)
            self.assertIsNone(cache.get(f1))
            self.assertIsNotNone(cache.get(f4))

    def test_disk_thumbnail_cache(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            f1 = os.path.join(tmpdir, "photo.png")
            img = QImage(100, 100, QImage.Format.Format_RGB32)
            img.fill(QColor("red"))
            img.save(f1, "PNG")

            disk_cache = DiskThumbnailCache(max_disk_mb=10)
            size = QSize(60, 60)

            thumb = img.scaled(size)
            disk_cache.save_thumbnail(f1, size, thumb)

            cached = disk_cache.get_thumbnail(f1, size)
            self.assertIsNotNone(cached)
            self.assertFalse(cached.isNull())

if __name__ == "__main__":
    from PyQt6.QtWidgets import QApplication
    app = QApplication([])
    unittest.main()

