# OmniView Premium Platform – Image & Media Viewer

**OmniView Premium Platform** is a professional, high-performance desktop image and media viewer built with **Python 3.12**, **PyQt6**, **Qt Multimedia**, and **Pillow**. Designed specifically for Windows 10 & 11, it combines a modern dark aesthetic with an ultra-clean, decluttered user interface, modular architecture, non-blocking asynchronous thumbnail loading, comprehensive format support, and advanced photographic and file management tools.

Developed by **Eng. Mohamed Shaheed Al-Aajibi**.

---

## 🌟 Key Architecture & Highlights

1. **Clean, Decluttered UI/UX**:
   - **Hierarchical Menu Bar**: Complete menus (`File`, `Edit`, `View`, `Navigate`, `Image`, `Tools`, `Window`, `Help`) organizing all commands logically.
   - **Compact Main Toolbar (36px)**: Only the 13 essential actions are displayed (`Open`, `Open Folder`, `Prev`, `Next`, `Zoom In`, `Zoom Out`, `Fit Screen`, `Rotate`, `Full Screen`, `Compare`, `Slideshow`, `Print`, `More Tools`).
   - **Vector-Drawn Scalable Icons**: Razor-sharp procedural vector icons that scale smoothly across 100%, 125%, 150%, and 200% Windows display scaling without emoji artifacts.
   - **Single Action Registry (`ActionManager`)**: A single `QAction` instance per command shared across Menu Bar, Toolbar, Context Menus, and Shortcuts.

2. **Adaptable Workspace Modes**:
   - **Compact Mode**: Minimal 34px toolbar, hidden sidebars, streamlined thumbnail bar for maximum image viewing area.
   - **Standard Mode**: Balanced default interface for everyday use.
   - **Professional Mode**: Expanded workspace with live RGB Histogram, EXIF metadata inspector, and larger thumbnail bar.
   - **Persistent Layout**: Divider positions (`QSplitter`) and window states are automatically saved to `QSettings` and restored on startup.

3. **Multi-Mode Thumbnail Browser**:
   - **Filmstrip**: Single horizontal scrolling strip with thumbnail size slider.
   - **Grid View**: Multi-row wrapped grid of thumbnails.
   - **List View**: Detailed vertical file list.
   - Thread-safe background loading (`QImage` in thread pool, `QPixmap` in UI thread) with persistent disk caching.

4. **Collapsible 5-Tab Sidebar**:
   - **Properties**: File name, format, resolution, megapixels, file size, and modification date.
   - **EXIF**: Camera make/model, lens, aperture, shutter speed, ISO, focal length, capture date, and GPS.
   - **Histogram**: Real-time RGB visualizer with channel isolation (RGB, Red, Green, Blue, Luminance).
   - **Favorites**: Starred photos list with instant opening.
   - **History**: Recent files list.

5. **Professional Image Tools & Adjustments**:
   - **Non-Destructive Adjustments**: Live before/after preview with sliders for Brightness, Contrast, Saturation, Sharpness, Custom Rotation, Grayscale, and Color Inversion.
   - **Undo / Redo Stack**: Step back and forth through modifications (`Ctrl+Z` / `Ctrl+Y`).
   - **Crop & Resize**: Interactive dialogs with preset aspect ratios (1:1, 4:3, 16:9, Freeform) and proportional resizing.
   - **Batch Processing Studio**: Multithreaded batch format conversion (JPG, PNG, WEBP), batch resizing, quality compression, batch renaming, and text watermarking with progress bar, cancellation, and logging.
   - **Duplicate Image Finder**: Perceptual dHash duplicate scanner that groups identical/similar photos without automatic deletion.
   - **Contact Sheet Generator**: Generates formatted printable grid contact sheets with thumbnails and labels.
   - **Color Inspector (Eyedropper)**: Click any pixel on the master image to sample and copy HEX/RGB/HSV values.
   - **Metadata Cleaner / Stripper**: Strips camera, personal, and GPS tags to produce clean copies for privacy.
   - **Transparency Checkerboard**: Tiled checkerboard pattern background for transparent PNG, WebP, and ICO assets.

6. **Interactive Split Compare Mode**:
   - Compare any two images from the folder with a movable split divider line, synchronized zoom and pan, and one-click image swap (⇄).

7. **Video & Audio Player**:
   - Supports MP4, MKV, AVI, MOV, WMV, WEBM, FLV, 3GP with play, pause, timeline seek, volume, loop, and playback speeds (0.25x to 4.0x).
   - Graceful fallback when Qt Multimedia is absent.

8. **Windows Explorer Integration**:
   - Adds **"Open with OmniView"** to the Windows Explorer context menu for all supported formats without overriding default apps.

---

## ⌨️ Standard Keyboard Shortcuts

| Shortcut | Command |
| :--- | :--- |
| **`Ctrl + O`** | Open Image File |
| **`Ctrl + Shift + O`** | Open Entire Folder |
| **`Ctrl + S`** | Save Current Image |
| **`Ctrl + Shift + S`** | Save As (New Name/Format) |
| **`Ctrl + Z` / `Ctrl + Y`** | Undo / Redo Image Adjustments |
| **`Left` / `A` / `PageUp`** | Previous Media File |
| **`Right` / `D` / `PageDown`** | Next Media File |
| **`Home` / `End`** | Jump to First / Last Media File |
| **`Mouse Wheel`** | Zoom in/out towards cursor position |
| **`Left Click Drag`** | Pan / Move image smoothly |
| **`+` / `-`** | Zoom In / Zoom Out |
| **`0`** | Fit image to screen |
| **`1`** | Actual Size (100% 1:1 scale) |
| **`F11` / `Double Click`** | Toggle Fullscreen Mode |
| **`Space`** | Slideshow / Video Play & Pause |
| **`R`** | Rotate Right 90° |
| **`Ctrl + L`** | Rotate Left 90° |
| **`H` / `V`** | Flip Horizontal / Vertical |
| **`C`** | Toggle Split Compare Mode |
| **`G`** | Toggle Smart Gallery View |
| **`Delete`** | Safely Move File to Recycle Bin |
| **`Ctrl + P`** | Open Live Print & Paper Preview Dialog |
| **`Ctrl + C`** | Copy Image to Clipboard |
| **`Ctrl + Shift + C`** | Copy Full File Path |
| **`Esc`** | Exit Fullscreen / Slideshow / Dismiss Modals |

---

## 📦 Installation & Running

```cmd
# 1. Install dependencies
pip install -r requirements.txt

# 2. Run application
python main.py
```
*Or double-click `run_omniview.bat`.*

---

## 🧪 Testing

Execute the comprehensive test suite verifying natural sorting, image loaders, non-destructive editing, dHash duplicate detection, caching, and layout stability:

```cmd
python -m unittest discover -s tests -v
```

---

## 🔨 Building Release Executable

Compile the standalone executable:
```cmd
build_release.bat
```
The optimized executable will be generated at `dist\OmniView.exe`.
