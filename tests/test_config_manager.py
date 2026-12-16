import unittest
from omniview.settings.config_manager import ConfigManager

class TestConfigManager(unittest.TestCase):
    def test_ui_mode_and_recent(self):
        cfg = ConfigManager()

        # UI Mode
        cfg.set_ui_mode("compact")
        self.assertEqual(cfg.get_ui_mode(), "compact")

        cfg.set_ui_mode("professional")
        self.assertEqual(cfg.get_ui_mode(), "professional")

        # Recent files
        cfg.clear_recent_files()
        self.assertEqual(cfg.get_recent_files(), [])

if __name__ == "__main__":
    unittest.main()

