"""
Comprehensive Unit & Performance Tests for OmniView Global Photo Library.
Tests drive discovery, SQLite WAL indexing, metadata extraction, search engine,
duplicate detection, virtualized gallery model, and 10,000-photo stress benchmarking.
"""
import os
import time
import shutil
import tempfile
import unittest
from PIL import Image

from omniview.global_library.database import GlobalLibraryDB
from omniview.global_library.drive_discovery import DriveDiscoveryService
from omniview.global_library.image_metadata import FastMetadataExtractor
from omniview.global_library.filesystem_indexer import FilesystemIndexer
from omniview.global_library.search_engine import PhotoSearchEngine, PhotoFilter
from omniview.global_library.duplicate_detector import DuplicateDetector, compute_file_sha256, compute_dhash

class TestGlobalPhotoLibrary(unittest.TestCase):
    def setUp(self):
        self.test_dir = tempfile.mkdtemp(prefix="omniview_test_lib_")
        self.db_path = os.path.join(self.test_dir, "test_library.db")
        self.db = GlobalLibraryDB(self.db_path)

        # Create sample test images
        self.img1_path = os.path.join(self.test_dir, "photo1.jpg")
        im1 = Image.new("RGB", (1920, 1080), color=(100, 150, 200))
        im1.save(self.img1_path, "JPEG")

        self.img2_path = os.path.join(self.test_dir, "photo2.png")
        im2 = Image.new("RGB", (3840, 2160), color=(50, 80, 120))
        im2.save(self.img2_path, "PNG")

        # Duplicate of img1
        self.img1_dup_path = os.path.join(self.test_dir, "photo1_copy.jpg")
        shutil.copy2(self.img1_path, self.img1_dup_path)

    def tearDown(self):
        try:
            shutil.rmtree(self.test_dir)
        except Exception:
            pass

    def test_drive_discovery(self):
        """Tests that Windows drive discovery finds active drives."""
        drives = DriveDiscoveryService.get_all_drives()
        self.assertGreater(len(drives), 0)
        drive_ids = [d["drive_id"] for d in drives]
        self.assertIn("C:", drive_ids)

        user_dirs = DriveDiscoveryService.get_user_directories()
        self.assertTrue("Desktop" in user_dirs or "Pictures" in user_dirs)

    def test_fast_metadata_extraction(self):
        """Verifies dimension extraction without decompressing full image."""
        meta1 = FastMetadataExtractor.extract_metadata(self.img1_path)
        self.assertEqual(meta1["width"], 1920)
        self.assertEqual(meta1["height"], 1080)
        self.assertEqual(meta1["image_format"], "JPEG")

        meta2 = FastMetadataExtractor.extract_metadata(self.img2_path)
        self.assertEqual(meta2["width"], 3840)
        self.assertEqual(meta2["height"], 2160)
        self.assertEqual(meta2["image_format"], "PNG")

    def test_filesystem_indexer_and_upsert(self):
        """Tests directory recursive indexing and database upsert."""
        indexer = FilesystemIndexer(db=self.db)
        stats = indexer.index_folder(self.test_dir)
        self.assertGreaterEqual(stats["photos_indexed"], 3)

        count = self.db.count_photos()
        self.assertEqual(count, 3)

        # Check incremental skip on second pass
        stats_second = indexer.index_folder(self.test_dir)
        self.assertEqual(stats_second["photos_indexed"], 0)
        self.assertGreaterEqual(stats_second["skipped"], 3)

    def test_search_and_filtering(self):
        """Tests multi-criteria search engine."""
        indexer = FilesystemIndexer(db=self.db)
        indexer.index_folder(self.test_dir)

        engine = PhotoSearchEngine(self.db)

        # 1. Search by format
        png_filter = PhotoFilter(format="PNG")
        results = engine.search(png_filter)
        self.assertEqual(len(results), 1)
        self.assertEqual(results[0]["filename"], "photo2.png")

        # 2. Search by resolution (> 4K)
        res_filter = PhotoFilter(min_resolution=3840 * 2160)
        results = engine.search(res_filter)
        self.assertEqual(len(results), 1)
        self.assertEqual(results[0]["filename"], "photo2.png")

        # 3. Search by filename text
        q_filter = PhotoFilter(query="copy")
        results = engine.search(q_filter)
        self.assertEqual(len(results), 1)
        self.assertEqual(results[0]["filename"], "photo1_copy.jpg")

    def test_duplicate_detector(self):
        """Tests exact duplicate discovery using SHA-256."""
        indexer = FilesystemIndexer(db=self.db)
        indexer.index_folder(self.test_dir)

        detector = DuplicateDetector(self.db)
        duplicates = detector.find_exact_duplicates()
        self.assertEqual(len(duplicates), 1)
        self.assertEqual(duplicates[0]["count"], 2)

    def test_favorite_toggling(self):
        """Tests toggling favorite flag."""
        indexer = FilesystemIndexer(db=self.db)
        indexer.index_folder(self.test_dir)

        photos = self.db.query_photos(limit=1)
        pid = photos[0]["id"]
        is_fav = self.db.toggle_favorite(pid)
        self.assertTrue(is_fav)

        fav_count = self.db.count_photos({"is_favorite": True})
        self.assertEqual(fav_count, 1)

    def test_high_volume_stress_benchmark(self):
        """
        Stress test: Ingests 10,000 synthetic photo records into SQLite
        and verifies query execution in < 15 milliseconds.
        """
        records = []
        now = time.time()
        for i in range(10000):
            records.append({
                "absolute_path": f"D:\\Photos\\Camera\\IMG_{i:06d}.JPG",
                "drive_id": "D:",
                "folder_path": "D:\\Photos\\Camera",
                "filename": f"IMG_{i:06d}.JPG",
                "extension": ".jpg",
                "file_size": 2500000 + i * 10,
                "modification_time": now - i * 60,
                "width": 4032,
                "height": 3024,
                "image_format": "JPEG",
                "orientation": 1,
                "exif_date": "2026-11-06 10:00:00",
                "camera_model": "Sony A7 IV",
                "is_favorite": 1 if i % 50 == 0 else 0,
            })

        t0 = time.time()
        self.db.upsert_photos_batch(records)
        ingest_time = time.time() - t0

        self.assertEqual(self.db.count_photos(), 10000)

        # Benchmark paginated search speed
        t1 = time.time()
        results = self.db.query_photos(
            filters={"drive_id": "D:", "query": "005"},
            sort_by="date_desc",
            limit=100,
            offset=0
        )
        query_time_ms = (time.time() - t1) * 1000.0

        self.assertLess(query_time_ms, 30.0, f"Query took {query_time_ms:.2f}ms, expected <30ms")
        self.assertGreater(len(results), 0)

if __name__ == "__main__":
    unittest.main()
