import unittest
from PIL import Image
from omniview.image_tools.image_editor import (
    apply_image_adjustments, resize_pil_image, crop_pil_image
)

class TestImageEditor(unittest.TestCase):
    def setUp(self):
        self.img = Image.new("RGB", (100, 100), color=(128, 64, 192))

    def test_adjustments(self):
        # Brightness
        b_img = apply_image_adjustments(self.img, brightness=1.5)
        self.assertEqual(b_img.size, (100, 100))

        # Contrast
        c_img = apply_image_adjustments(self.img, contrast=1.2)
        self.assertEqual(c_img.size, (100, 100))

        # Grayscale
        g_img = apply_image_adjustments(self.img, grayscale=True)
        self.assertEqual(g_img.size, (100, 100))

        # Invert
        i_img = apply_image_adjustments(self.img, invert=True)
        self.assertEqual(i_img.size, (100, 100))

        # Custom Rotation
        r_img = apply_image_adjustments(self.img, rotation_angle=45.0)
        self.assertGreater(r_img.width, 100)

    def test_resize(self):
        resized = resize_pil_image(self.img, 50, 80)
        self.assertEqual(resized.size, (50, 80))

    def test_crop(self):
        cropped = crop_pil_image(self.img, 10, 10, 60, 70)
        self.assertEqual(cropped.size, (50, 60))

if __name__ == "__main__":
    unittest.main()

