import unittest
import tempfile
import os
from PIL import Image
from omniview.image_tools.duplicate_finder import compute_dhash

class TestDuplicateFinder(unittest.TestCase):
    def test_dhash_identity(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            p1 = os.path.join(tmpdir, "img1.png")
            p2 = os.path.join(tmpdir, "img2.png")
            p3 = os.path.join(tmpdir, "diff.png")

            im1 = Image.new("RGB", (64, 64), color=(200, 50, 50))
            im1.save(p1)
            im1.save(p2) # identical

            im2 = Image.new("RGB", (64, 64), color=(50, 200, 50))
            # draw a gradient
            for x in range(64):
                for y in range(64):
                    im2.putpixel((x, y), (x * 4, y * 4, 100))
            im2.save(p3)

            h1 = compute_dhash(p1)
            h2 = compute_dhash(p2)
            h3 = compute_dhash(p3)

            self.assertEqual(h1, h2)
            self.assertNotEqual(h1, h3)

if __name__ == "__main__":
    unittest.main()

