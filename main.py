import sys
import os
from PyQt6.QtWidgets import QApplication
from PyQt6.QtGui import QIcon

# Ensure local workspace is in python path
current_dir = os.path.dirname(os.path.abspath(__file__))
if current_dir not in sys.path:
    sys.path.insert(0, current_dir)

from omniview.ui.main_window import ProfessionalMediaPlatform

def main():
    app = QApplication(sys.argv)
    app.setApplicationName("OmniView Premium Platform")
    app.setOrganizationName("Mohamed Shaheed")

    # Set Application Icon
    icon_path = os.path.join(current_dir, "icon.ico")
    if os.path.isfile(icon_path):
        app.setWindowIcon(QIcon(icon_path))
    else:
        png_icon = os.path.join(current_dir, "icons.png")
        if os.path.isfile(png_icon):
            app.setWindowIcon(QIcon(png_icon))

    initial_args = sys.argv[1:] if len(sys.argv) > 1 else None
    window = ProfessionalMediaPlatform(initial_args)
    window.show()

    sys.exit(app.exec())

if __name__ == "__main__":
    main()

