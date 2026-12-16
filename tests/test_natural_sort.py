import unittest
from omniview.utils.natural_sort import natural_sort, natural_sort_key

class TestNaturalSort(unittest.TestCase):
    def test_natural_order(self):
        input_list = ["img10.png", "img1.png", "img2.png", "img20.png", "img3.png"]
        expected = ["img1.png", "img2.png", "img3.png", "img10.png", "img20.png"]
        self.assertEqual(natural_sort(input_list), expected)

    def test_case_insensitivity(self):
        input_list = ["Image2.jpg", "image1.jpg", "IMAGE10.jpg"]
        expected = ["image1.jpg", "Image2.jpg", "IMAGE10.jpg"]
        self.assertEqual(natural_sort(input_list), expected)

    def test_unicode_and_arabic(self):
        input_list = ["صورة 10.png", "صورة 1.png", "صورة 2.png"]
        expected = ["صورة 1.png", "صورة 2.png", "صورة 10.png"]
        self.assertEqual(natural_sort(input_list), expected)

if __name__ == "__main__":
    unittest.main()

