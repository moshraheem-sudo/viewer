# Third-Party Notices and Acknowledgements

This document lists open-source libraries, reference architectures, and components utilized or studied during the development of **OmniView Premium Platform**.

---

## 1. Reference Open-Source Repositories

### PyView Editor
- **Repository**: [jan-tdy/image-editor](https://github.com/jan-tdy/image-editor)
- **License**: MIT License
- **Copyright**: (c) jan-tdy
- **Contributions & Concepts**:
  - Asynchronous thumbnail caching and generation concepts.
  - Natural sorting algorithms for media files.
  - Handling absent video codecs gracefully.
  - Smooth pan/zoom transformations.

### PyQtImageViewer
- **Repository**: [marcel-goldschen-ohm/PyQtImageViewer](https://github.com/marcel-goldschen-ohm/PyQtImageViewer)
- **License**: MIT License
- **Copyright**: (c) Marcel Goldschen-Ohm
- **Contributions & Concepts**:
  - Mouse-centered cursor zooming calculations.
  - Viewport event filtering and drag-to-pan implementation.
  - Reusable Qt graphics abstractions.

### myImages
- **Repository**: [wachawo/myImages](https://github.com/wachawo/myImages)
- **License**: MIT License
- **Copyright**: (c) wachawo
- **Contributions & Concepts**:
  - Grid gallery organization and collapsible folder section architectures.
  - Multi-file selection and batch renaming utilities.
  - Persistent favorite images state management.
  - Real-time directory monitoring patterns.

### LXImage-Qt (Design & Architectural Study Only)
- **Repository**: [lxqt/lximage-qt](https://github.com/lxqt/lximage-qt)
- **License**: GNU General Public License v2.0 (GPL-2.0)
- **Notice & Legal Compliance**:
  - Studied strictly as an architectural and UX reference for EXIF inspector layout, horizontal thumbnail bar organization, and multi-page TIFF navigation.
  - **No GPL source code was copied or incorporated** into the OmniView codebase, ensuring OmniView retains its proprietary distribution flexibility and license compatibility.

---

## 2. Python Packages & Dependencies

### PyQt6 & Qt Framework
- **License**: Riverbank Commercial License / GPL v3
- **Usage**: GUI widgets, multimedia, printing, and event architecture.

### Pillow (PIL Fork) & pillow-heif
- **License**: HPND / MIT-like
- **Copyright**: (c) Historical Pillow Contributors, (c) Alexander Piskun
- **Usage**: EXIF metadata extraction, color mode conversions, TIFF multi-page paging, HEIC/HEIF/AVIF format decoding.

### Send2Trash
- **License**: BSD 3-Clause License
- **Copyright**: (c) Arsen Mamikonyan, Virgil Dupras
- **Usage**: Native Windows Recycle Bin integration for safe file deletion.

