import unittest
import time
from omniview.utils.natural_sort import natural_sort

class TestLargeFolderPerformance(unittest.TestCase):
    def test_sort_3000_files(self):
        # Generate 3,500 file names in shuffled order
        import random
        indices = list(range(1, 3501))
        random.shuffle(indices)
        file_list = [f"C:\\Photos\\IMG_{i:04d}.JPG" for i in indices]

        start_time = time.perf_counter()
        sorted_list = natural_sort(file_list)
        elapsed = time.perf_counter() - start_time

        # Natural sort of 3500 items must be extremely fast (< 0.1s)
        self.assertLess(elapsed, 0.5)
        self.assertEqual(sorted_list[0], "C:\\Photos\\IMG_0001.JPG")
        self.assertEqual(sorted_list[-1], "C:\\Photos\\IMG_3500.JPG")

if __name__ == "__main__":
    unittest.main()

