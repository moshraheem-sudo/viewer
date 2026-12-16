import os
import unittest
os.environ['QT_QPA_PLATFORM'] = 'offscreen'
from PyQt6.QtWidgets import QApplication
from omniview.ui.main_window import ProfessionalMediaPlatform

class TestGUIIntegration(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def test_main_window_has_global_library(self):
        win = ProfessionalMediaPlatform()
        self.assertIsNotNone(win.global_library_view)
        win.show_global_photo_library()
        self.assertEqual(win.central_stack.currentWidget(), win.global_library_view)

        # Verify Action Registry
        self.assertIn("all_photos", win.action_mgr.actions)
        self.assertIn("scan_manager", win.action_mgr.actions)

        # Verify Toolbar has all_photos
        toolbar_actions = [a.text() for a in win.main_toolbar.actions()]
        self.assertTrue(any("All Photos" in a for a in toolbar_actions))

        win.close()

if __name__ == "__main__":
    unittest.main()

