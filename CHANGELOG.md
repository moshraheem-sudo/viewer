# Changelog - OmniView Premium Platform

## [Version 4.1.0] - 2026-11-06 - Complete UI/UX Redesign & Professional Toolset

### 🎨 Clean UI/UX & Layout Overhaul
- **Hierarchical Menu Bar**: Introduced complete multi-level menus (`File`, `Edit`, `View`, `Navigate`, `Image`, `Tools`, `Window`, `Help`), moving cluttered buttons into organized logical groups.
- **Ultra-Clean Compact Toolbar (36px)**: Restricted visible buttons to the 13 essential actions (`Open`, `Open Folder`, `Prev`, `Next`, `Zoom In`, `Zoom Out`, `Fit Screen`, `Rotate`, `Full Screen`, `Compare`, `Slideshow`, `Print`, `More Tools`).
- **Vector-Rendered Icons**: High-DPI scalable procedural icons that stay sharp at 100%, 125%, 150%, and 200% scaling, eliminating emoji clutter.
- **Single Action Registry (`ActionManager`)**: All actions, shortcuts, icons, and tooltips are instantiated once and shared across Menu Bar, Toolbar, Context Menus, and Shortcuts.
- **Three Adaptable Workspace Modes**:
  - `Compact Mode`: Maximum screen real-estate for photos, minimal 34px toolbar, hidden sidebars.
  - `Standard Mode`: Balanced default interface for everyday viewing.
  - `Professional Mode`: Full workspace displaying RGB Histogram, EXIF metadata, and expanded thumbnail bar.
- **Persistent QSplitter Layout**: Window geometry, horizontal/vertical divider positions, and UI modes are automatically saved to `QSettings` and restored on startup.

### 🖼️ Multi-Mode Thumbnail Strip
- Added 3 distinct thumbnail view modes:
  - **Filmstrip**: Single horizontal scrolling strip with size slider.
  - **Grid View**: Multi-row wrapped thumbnail grid.
  - **List View**: Detailed vertical file list.

### 📋 Collapsible 5-Tab Sidebar
- **Properties Tab**: Real-time filename, format, resolution, megapixels, file size, and modification date.
- **EXIF Tab**: Live camera make/model, lens, aperture, shutter speed, ISO, focal length, and capture date.
- **Histogram Tab**: Real-time RGB visualizer with channel isolation (RGB, Red, Green, Blue, Luminance).
- **Favorites Tab**: Quick access to starred images.
- **History Tab**: Recent files opened for rapid navigation.

### 🛠️ New Professional Image Tools & Batch Processing
- **Interactive Non-Destructive Adjustments**: Live before/after preview dialog with sliders for Brightness, Contrast, Saturation, Sharpness, Custom Angle Rotation, Grayscale, and Color Inversion.
- **Undo / Redo History Stack**: Non-destructive editing support with `Ctrl+Z` and `Ctrl+Y`.
- **Cropping & Resizing**: Interactive dialogs with preset aspect ratios (1:1, 4:3, 16:9, Freeform) and proportional resizing.
- **Batch Processing Studio**: Multithreaded dialog for batch format conversion (JPG, PNG, WEBP), batch resizing, quality compression, batch renaming, and text watermarking with progress bar, cancellation, and logging.
- **Duplicate Image Finder**: Perceptual dHash + average intensity duplicate scanner that groups identical/similar photos without automatic deletion.
- **Contact Sheet Generator**: Generates formatted printable grid contact sheets with thumbnails and labels.
- **Color Inspector (Eyedropper)**: Click any pixel on the master image to sample and copy HEX/RGB/HSV values.
- **Metadata Cleaner / Stripper**: Strips camera, personal, and GPS tags to produce clean copies for privacy.
- **Transparency Checkerboard**: Tiled checkerboard pattern background for transparent PNG, WebP, and ICO assets.

### 📦 Size & Packaging Optimization
- Excluded unneeded scientific and deep learning packages (`torch`, `transformers`, `pandas`, `matplotlib`) from PyInstaller packaging.
- Applied lazy loading for advanced dialogs to ensure instant application launch times.
