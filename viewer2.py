"""
OmniView Premium Platform - Modern Architecture Entry Point
"""
import sys
import os

current_dir = os.path.dirname(os.path.abspath(__file__))
if current_dir not in sys.path:
    sys.path.insert(0, current_dir)

from main import main
from omniview.ui.main_window import ProfessionalMediaPlatform
from omniview.windows_integration.registry import register_with_windows, unregister_from_windows
from omniview.dialogs.print_dialog import PrintDialog
from omniview.viewer.compare_widget import AdvancedCompareWidget as SplitCompareWidget
from omniview.browser.smart_gallery import SmartGalleryView, ThumbnailCard, FolderSection

if __name__ == "__main__":
    main()
