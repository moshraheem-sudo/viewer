import sys
import os
import winreg
import send2trash
from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QLabel, QFileDialog,
    QToolBar, QStatusBar, QMessageBox, QScrollArea,
    QPushButton, QSlider, QHBoxLayout, QVBoxLayout,
    QWidget, QStackedWidget, QDialog, QComboBox,
    QSpinBox, QGroupBox, QFormLayout, QDialogButtonBox,
    QSizePolicy, QFrame, QGridLayout, QListWidget,
    QListWidgetItem, QInputDialog, QSplitter,
    QToolButton, QLineEdit, QProgressBar
)
from PyQt6.QtGui import (
    QPixmap, QTransform, QKeySequence, QAction,
    QDragEnterEvent, QDropEvent, QPainter, QPen,
    QColor, QFont, QPageSize, QPageLayout, QIcon,
    QPainterPath
)
from PyQt6.QtCore import (
    Qt, QSize, QPoint, QEvent, QUrl, QRect,
    QTimer, QMarginsF, QSizeF, QThread, pyqtSignal,
    QRunnable, QThreadPool, QObject, QFileSystemWatcher,
    QMutex, QMutexLocker
)
from PyQt6.QtPrintSupport import QPrinter, QPrintDialog

MULTIMEDIA_AVAILABLE = False
try:
    from PyQt6.QtMultimedia import QMediaPlayer, QAudioOutput
    from PyQt6.QtMultimediaWidgets import QVideoWidget
    MULTIMEDIA_AVAILABLE = True
except ImportError:
    pass

IMAGE_EXTENSIONS = ('.png', '.jpg', '.jpeg', '.bmp', '.gif',
                    '.webp', '.tiff', '.ico')
VIDEO_EXTENSIONS = ('.mp4', '.mkv', '.avi', '.mov', '.wmv',
                    '.webm', '.flv', '.3gp')
MEDIA_EXTENSIONS = IMAGE_EXTENSIONS + VIDEO_EXTENSIONS
PLAYBACK_SPEEDS  = [0.25, 0.5, 0.75, 1.0, 1.25, 1.5, 2.0, 3.0, 4.0]

ZOOM_STEP_WHEEL  = 0.12
ZOOM_MIN         = 0.05
ZOOM_MAX         = 10.0

THUMB_W          = 160
THUMB_H          = 120
THUMB_COLS       = 5   # عدد الأعمدة الافتراضي


# ─────────────────────────────────────────────
#  الحصول على المجلدات القياسية
# ─────────────────────────────────────────────
def get_default_watch_folders() -> list[str]:
    """يُعيد قائمة المجلدات القياسية الموجودة فعلًا"""
    candidates = [
        os.path.expanduser("~/Pictures"),
        os.path.expanduser("~/Downloads"),
        os.path.expanduser("~/Desktop"),
        os.path.expanduser("~/Documents"),
        os.path.expanduser("~/OneDrive/Pictures"),
    ]
    return [p for p in candidates if os.path.isdir(p)]


# ─────────────────────────────────────────────
#  Registry helpers  (لم يتغير)
# ─────────────────────────────────────────────
def register_with_windows(exe_path: str = None) -> tuple[bool, str]:
    if sys.platform != "win32":
        return False, "Registry registration is Windows-only."
    if exe_path is None:
        if getattr(sys, 'frozen', False):
            exe_path = sys.executable
        else:
            script   = os.path.abspath(sys.argv[0])
            python   = sys.executable
            exe_path = f'"{python}" "{script}"'
    try:
        app_key_name = r"OmniViewPlatform\shell\open\command"
        cmd          = f'{exe_path} "%1"'
        with winreg.CreateKey(winreg.HKEY_CLASSES_ROOT, "OmniViewPlatform") as k:
            winreg.SetValue(k, "", winreg.REG_SZ, "OmniView Media Platform")
        with winreg.CreateKey(winreg.HKEY_CLASSES_ROOT, app_key_name) as k:
            winreg.SetValue(k, "", winreg.REG_SZ, cmd)
        all_ext = IMAGE_EXTENSIONS + VIDEO_EXTENSIONS
        for ext in all_ext:
            key_path = (rf"SOFTWARE\Classes\SystemFileAssociations"
                        rf"\{ext}\OpenWithProgids")
            try:
                with winreg.CreateKey(winreg.HKEY_CURRENT_USER, key_path) as k:
                    winreg.SetValueEx(k, "OmniViewPlatform", 0, winreg.REG_SZ, "")
            except Exception:
                pass
        return True, "✅ OmniView registered successfully!\nRight-click any image/video → 'Open with' → OmniView."
    except PermissionError:
        return False, ("❌ Permission denied.\n\nPlease run as Administrator.")
    except Exception as e:
        return False, f"❌ Registration failed:\n{str(e)}"


def unregister_from_windows() -> tuple[bool, str]:
    if sys.platform != "win32":
        return False, "Windows only."
    try:
        for sub in [r"shell\open\command", r"shell\open", r"shell", ""]:
            try:
                key = rf"OmniViewPlatform\{sub}".rstrip("\\")
                winreg.DeleteKey(winreg.HKEY_CLASSES_ROOT, key)
            except Exception:
                pass
        for ext in MEDIA_EXTENSIONS:
            key_path = (rf"SOFTWARE\Classes\SystemFileAssociations"
                        rf"\{ext}\OpenWithProgids")
            try:
                with winreg.OpenKey(winreg.HKEY_CURRENT_USER, key_path,
                                    0, winreg.KEY_SET_VALUE) as k:
                    winreg.DeleteValue(k, "OmniViewPlatform")
            except Exception:
                pass
        return True, "✅ OmniView unregistered from Windows."
    except Exception as e:
        return False, f"❌ Unregister failed:\n{str(e)}"


# ─────────────────────────────────────────────
#  نافذة الطباعة  (لم تتغير)
# ─────────────────────────────────────────────
class PrintDialog(QDialog):
    PAGE_SIZES = {
        "A4  (210 × 297 mm)":     QPageSize.PageSizeId.A4,
        "A3  (297 × 420 mm)":     QPageSize.PageSizeId.A3,
        "A5  (148 × 210 mm)":     QPageSize.PageSizeId.A5,
        "Letter (216 × 279 mm)":  QPageSize.PageSizeId.Letter,
        "Legal  (216 × 356 mm)":  QPageSize.PageSizeId.Legal,
        "Tabloid (279 × 432 mm)": QPageSize.PageSizeId.Tabloid,
        "B4  (250 × 353 mm)":     QPageSize.PageSizeId.B4,
        "B5  (176 × 250 mm)":     QPageSize.PageSizeId.B5,
    }

    def __init__(self, pixmap: QPixmap, filename: str, parent=None):
        super().__init__(parent)
        self.source_pixmap = pixmap
        self.filename      = filename
        self.setWindowTitle(f"🖨️  Print – {filename}")
        self.setMinimumSize(950, 680)
        self.resize(1050, 720)
        self.setModal(True)
        self.setStyleSheet("""
            QDialog{background-color:#0f0f12;color:#f1f5f9;
                    font-family:'Segoe UI',Arial,sans-serif;}
            QGroupBox{color:#60a5fa;border:1px solid #2d2d34;
                      border-radius:8px;margin-top:12px;padding:8px;
                      font-size:12px;font-weight:bold;}
            QGroupBox::title{subcontrol-origin:margin;left:10px;padding:0 6px;}
            QLabel{color:#cbd5e1;font-size:12px;}
            QComboBox,QSpinBox{background-color:#1e1e24;color:#f1f5f9;
                border:1px solid #2d2d34;border-radius:6px;
                padding:5px 8px;font-size:12px;min-width:200px;}
            QComboBox:hover,QSpinBox:hover{border-color:#3b82f6;}
            QComboBox QAbstractItemView{background-color:#1a1a20;
                color:#f1f5f9;selection-background-color:#3b82f6;
                border:1px solid #3b82f6;}
            QPushButton{background-color:#1e1e24;color:#f1f5f9;
                border:1px solid #2d2d34;border-radius:8px;
                padding:8px 20px;font-size:13px;font-weight:500;}
            QPushButton:hover{background-color:#2d2d34;
                border-color:#3b82f6;color:#60a5fa;}
            QPushButton#printBtn{background-color:#1d4ed8;border-color:#3b82f6;
                color:#fff;font-size:14px;font-weight:bold;padding:10px 30px;}
            QPushButton#printBtn:hover{background-color:#2563eb;border-color:#60a5fa;}
            QFrame#previewFrame{background-color:#6b7280;border-radius:4px;}
        """)
        self._build_ui()
        self._populate_printers()
        self._update_preview()

    def _build_ui(self):
        ml = QHBoxLayout(self)
        ml.setContentsMargins(16, 16, 16, 16)
        ml.setSpacing(16)
        lp = QWidget(); lp.setFixedWidth(280)
        ll = QVBoxLayout(lp)
        ll.setContentsMargins(0, 0, 0, 0)
        ll.setSpacing(12)

        g1 = QGroupBox("🖨️  Printer"); f1 = QFormLayout(g1); f1.setSpacing(8)
        self.cmb_printer = QComboBox()
        self.cmb_printer.currentIndexChanged.connect(self._update_preview)
        f1.addRow("Printer:", self.cmb_printer); ll.addWidget(g1)

        g2 = QGroupBox("📄  Paper"); f2 = QFormLayout(g2); f2.setSpacing(8)
        self.cmb_paper = QComboBox()
        for n in self.PAGE_SIZES:
            self.cmb_paper.addItem(n)
        self.cmb_paper.setCurrentText("A4  (210 × 297 mm)")
        self.cmb_paper.currentIndexChanged.connect(self._update_preview)
        self.cmb_orient = QComboBox()
        self.cmb_orient.addItems(["Portrait  ↕", "Landscape  ↔"])
        self.cmb_orient.currentIndexChanged.connect(self._update_preview)
        f2.addRow("Size:", self.cmb_paper)
        f2.addRow("Orientation:", self.cmb_orient)
        ll.addWidget(g2)

        g3 = QGroupBox("⚙️  Options"); f3 = QFormLayout(g3); f3.setSpacing(8)
        self.spn_copies = QSpinBox(); self.spn_copies.setRange(1, 99); self.spn_copies.setValue(1)
        self.spn_margin = QSpinBox(); self.spn_margin.setRange(0, 50)
        self.spn_margin.setValue(10); self.spn_margin.setSuffix(" mm")
        self.spn_margin.valueChanged.connect(self._update_preview)
        self.cmb_fit = QComboBox()
        self.cmb_fit.addItems(["Fit to Page (keep ratio)", "Fill Page (may crop)",
                               "Original Size (100%)", "Center on Page"])
        self.cmb_fit.currentIndexChanged.connect(self._update_preview)
        f3.addRow("Copies:", self.spn_copies)
        f3.addRow("Margins:", self.spn_margin)
        f3.addRow("Fit mode:", self.cmb_fit)
        ll.addWidget(g3)

        g4 = QGroupBox("ℹ️  Image Info"); v4 = QVBoxLayout(g4)
        self.lbl_info = QLabel(); self.lbl_info.setWordWrap(True)
        self.lbl_info.setStyleSheet("color:#94a3b8;font-size:11px;")
        w, h = self.source_pixmap.width(), self.source_pixmap.height()
        self.lbl_info.setText(f"File: {self.filename}\nSize: {w}×{h} px\n"
                              f"Est.: {w/96:.1f}″×{h/96:.1f}″ @96dpi")
        v4.addWidget(self.lbl_info); ll.addWidget(g4); ll.addStretch()

        bp = QPushButton("🖨️  Print Now"); bp.setObjectName("printBtn")
        bp.clicked.connect(self._do_print)
        bc = QPushButton("✖  Cancel"); bc.clicked.connect(self.reject)
        bl2 = QVBoxLayout(); bl2.addWidget(bp); bl2.addWidget(bc)
        ll.addLayout(bl2)

        rp = QWidget(); rl = QVBoxLayout(rp)
        rl.setContentsMargins(0, 0, 0, 0); rl.setSpacing(8)
        pt = QLabel("📋  Print Preview")
        pt.setStyleSheet("color:#60a5fa;font-size:14px;font-weight:bold;")
        pt.setAlignment(Qt.AlignmentFlag.AlignCenter)
        rl.addWidget(pt)

        self.preview_frame = QFrame(); self.preview_frame.setObjectName("previewFrame")
        self.preview_frame.setMinimumSize(500, 500)
        self.preview_frame.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.preview_frame.setStyleSheet("background-color:#4b5563;border-radius:6px;")
        fl = QVBoxLayout(self.preview_frame)
        fl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.preview_paper = QLabel()
        self.preview_paper.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.preview_paper.setStyleSheet("background-color:#ffffff;border-radius:2px;")
        fl.addWidget(self.preview_paper, alignment=Qt.AlignmentFlag.AlignCenter)
        rl.addWidget(self.preview_frame)
        self.lbl_preview_info = QLabel("Ready")
        self.lbl_preview_info.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lbl_preview_info.setStyleSheet("color:#64748b;font-size:11px;")
        rl.addWidget(self.lbl_preview_info)
        ml.addWidget(lp); ml.addWidget(rp, stretch=1)

    def _populate_printers(self):
        from PyQt6.QtPrintSupport import QPrinterInfo
        printers = QPrinterInfo.availablePrinters()
        default  = QPrinterInfo.defaultPrinter()
        if not printers:
            self.cmb_printer.addItem("⚠️  No printers found")
        else:
            dn = default.printerName() if default else ""
            for p in printers:
                name = p.printerName()
                disp = f"🖨️  {name}" + ("  ✓ (Default)" if name == dn else "")
                self.cmb_printer.addItem(disp, userData=name)
            for i in range(self.cmb_printer.count()):
                if "Default" in self.cmb_printer.itemText(i):
                    self.cmb_printer.setCurrentIndex(i); break

    def _get_page_size_mm(self):
        sid = self.PAGE_SIZES[self.cmb_paper.currentText()]
        r   = QPageSize(sid).rect(QPageSize.Unit.Millimeter)
        w, h = r.width(), r.height()
        if "Landscape" in self.cmb_orient.currentText():
            w, h = h, w
        return w, h

    def _update_preview(self):
        if self.source_pixmap.isNull():
            return
        mm = self.spn_margin.value(); wmm, hmm = self._get_page_size_mm()
        fw = max(200, self.preview_frame.width() - 40)
        fh = max(200, self.preview_frame.height() - 40)
        asp = wmm / hmm
        if fw / fh > asp: ph = min(fh, 520); pw = int(ph * asp)
        else:             pw = min(fw, 400); ph = int(pw / asp)
        pw, ph = max(pw, 100), max(ph, 100)
        mr = mm / min(wmm, hmm); mw = int(pw * mr); mh = int(ph * mr)
        paw = max(10, pw - 2 * mw); pah = max(10, ph - 2 * mh)
        paper = QPixmap(pw, ph); paper.fill(QColor("#ffffff"))
        p = QPainter(paper)
        p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        if mm > 0:
            p.setPen(QPen(QColor("#e2e8f0"), 1, Qt.PenStyle.DashLine))
            p.drawRect(mw, mh, paw, pah)
        fit = self.cmb_fit.currentIndex()
        iw  = self.source_pixmap.width(); ih = self.source_pixmap.height()
        if   fit == 0: s = min(paw/iw, pah/ih); dw,dh=int(iw*s),int(ih*s); x=mw+(paw-dw)//2; y=mh+(pah-dh)//2
        elif fit == 1: s = max(paw/iw, pah/ih); dw,dh=int(iw*s),int(ih*s); x=mw+(paw-dw)//2; y=mh+(pah-dh)//2
        elif fit == 2: ppm=pw/wmm; dw,dh=int(iw*ppm*25.4/96),int(ih*ppm*25.4/96); x,y=mw,mh
        else:          s=min(paw/iw,pah/ih)*.7; dw,dh=int(iw*s),int(ih*s); x=(pw-dw)//2; y=(ph-dh)//2
        dw, dh = max(1, dw), max(1, dh)
        si = self.source_pixmap.scaled(dw, dh, Qt.AspectRatioMode.IgnoreAspectRatio,
                                       Qt.TransformationMode.SmoothTransformation)
        p.drawPixmap(QRect(x, y, dw, dh), si)
        p.setPen(QPen(QColor("#94a3b8"), 1))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawRect(0, 0, pw - 1, ph - 1)
        p.end()
        self.preview_paper.setPixmap(paper)
        self.preview_paper.setFixedSize(pw, ph)
        self.lbl_preview_info.setText(
            f"Paper:{wmm:.0f}×{hmm:.0f}mm | Margin:{mm}mm | {dw}×{dh}px")

    def resizeEvent(self, event):
        super().resizeEvent(event)
        QTimer.singleShot(30, self._update_preview)

    def _do_print(self):
        pn = self.cmb_printer.currentData()
        if not pn:
            QMessageBox.warning(self, "No Printer", "Select a printer.")
            return
        try:
            pr = QPrinter(QPrinter.PrinterMode.HighResolution)
            pr.setPrinterName(pn); pr.setDocName(self.filename)
            pr.setCopyCount(self.spn_copies.value())
            sid = self.PAGE_SIZES[self.cmb_paper.currentText()]
            ori = (QPageLayout.Orientation.Landscape
                   if "Landscape" in self.cmb_orient.currentText()
                   else QPageLayout.Orientation.Portrait)
            mg  = float(self.spn_margin.value())
            pr.setPageLayout(QPageLayout(QPageSize(sid), ori,
                                         QMarginsF(mg, mg, mg, mg),
                                         QPageLayout.Unit.Millimeter))
            pa = QPainter()
            if not pa.begin(pr):
                QMessageBox.critical(self, "Error", "Cannot start print.")
                return
            try:
                pa.setRenderHint(QPainter.RenderHint.Antialiasing)
                pa.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
                rect = pr.pageRect(QPrinter.Unit.DevicePixel)
                iw   = self.source_pixmap.width()
                ih   = self.source_pixmap.height()
                fit  = self.cmb_fit.currentIndex()
                if   fit == 0: s=min(rect.width()/iw,rect.height()/ih); dw,dh=int(iw*s),int(ih*s); ox,oy=int((rect.width()-dw)/2),int((rect.height()-dh)/2)
                elif fit == 1: s=max(rect.width()/iw,rect.height()/ih); dw,dh=int(iw*s),int(ih*s); ox,oy=int((rect.width()-dw)/2),int((rect.height()-dh)/2)
                elif fit == 2: dpi=pr.resolution(); dw,dh=int(iw*dpi/96),int(ih*dpi/96); ox,oy=0,0
                else:          s=min(rect.width()/iw,rect.height()/ih)*.7; dw,dh=int(iw*s),int(ih*s); ox,oy=int((rect.width()-dw)/2),int((rect.height()-dh)/2)
                dw, dh = max(1, dw), max(1, dh)
                pa.drawPixmap(QRect(int(rect.x()) + ox, int(rect.y()) + oy, dw, dh),
                              self.source_pixmap)
            finally:
                pa.end()
            QMessageBox.information(self, "✅ Sent",
                                    f"Sent to: {pn}\nCopies: {self.spn_copies.value()}")
            self.accept()
        except Exception as e:
            QMessageBox.critical(self, "Print Error", f"Failed:\n{e}")


# ─────────────────────────────────────────────
#  واجهة المقارنة  (لم تتغير)
# ─────────────────────────────────────────────
class SplitCompareWidget(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.pixmap_before      = QPixmap()
        self.pixmap_after       = QPixmap()
        self.split_ratio        = 0.5
        self.label_before_text  = "Original"
        self.label_after_text   = "Modified"
        self.setMouseTracking(True)
        self.setCursor(Qt.CursorShape.SplitHCursor)
        self.setToolTip("💡 Move mouse left/right to slide. Press C to exit.")

    def set_pixmaps(self, pb, pa, nb="", na=""):
        self.pixmap_before     = pb
        self.pixmap_after      = pa
        self.label_before_text = nb
        self.label_after_text  = na
        self.update()

    def mouseMoveEvent(self, event):
        if self.width() > 0:
            self.split_ratio = max(0.0, min(1.0, event.position().x() / self.width()))
            self.update()

    def paintEvent(self, event):
        try:
            rect = self.rect()
            if rect.isEmpty() or self.pixmap_before.isNull() or self.pixmap_after.isNull():
                return
            size = self.pixmap_before.size()
            size.scale(rect.size(), Qt.AspectRatioMode.KeepAspectRatio)
            if size.width() <= 0 or size.height() <= 0:
                return
            painter = QPainter()
            if not painter.begin(self):
                return
            try:
                painter.setRenderHint(QPainter.RenderHint.Antialiasing)
                painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
                tx = rect.x() + (rect.width()  - size.width())  // 2
                ty = rect.y() + (rect.height() - size.height()) // 2
                tr = QRect(tx, ty, size.width(), size.height())
                sb = self.pixmap_before.scaled(size, Qt.AspectRatioMode.KeepAspectRatio,
                                               Qt.TransformationMode.SmoothTransformation)
                sa = self.pixmap_after.scaled(size,  Qt.AspectRatioMode.KeepAspectRatio,
                                               Qt.TransformationMode.SmoothTransformation)
                sx = tr.left() + int(tr.width() * self.split_ratio)
                painter.drawPixmap(tr.topLeft(), sb)
                painter.save()
                cr = QRect(rect.x(), rect.y(), rect.width(), rect.height())
                cr.setLeft(sx)
                painter.setClipRect(cr)
                painter.drawPixmap(tr.topLeft(), sa)
                painter.restore()
                painter.setPen(QPen(QColor("#3b82f6"), 3))
                painter.drawLine(sx, tr.top(), sx, tr.bottom())
                painter.setBrush(QColor("#3b82f6"))
                painter.drawEllipse(QPoint(sx, tr.center().y()), 10, 10)
                painter.setBrush(QColor("#ffffff"))
                painter.drawEllipse(QPoint(sx, tr.center().y()), 4, 4)
                font = QFont("Segoe UI", 10, QFont.Weight.Bold)
                painter.setFont(font)
                painter.setPen(QColor(255, 255, 255, 180))
                painter.drawText(tr.left() + 15, tr.top() + 30,
                                 f"◀ {self.label_before_text}")
                painter.setPen(QColor(96, 165, 250, 180))
                tw = painter.fontMetrics().horizontalAdvance(f"{self.label_after_text} ▶")
                painter.drawText(tr.right() - tw - 15, tr.top() + 30,
                                 f"{self.label_after_text} ▶")
            finally:
                painter.end()
        except Exception as e:
            print(f"Compare Error: {e}")


# ═══════════════════════════════════════════════════════════════
#  ██████╗  █████╗ ██╗     ██╗     ███████╗██████╗ ██╗   ██╗
#  ██╔════╝ ██╔══██╗██║     ██║     ██╔════╝██╔══██╗╚██╗ ██╔╝
#  ██║  ███╗███████║██║     ██║     █████╗  ██████╔╝ ╚████╔╝
#  ██║   ██║██╔══██║██║     ██║     ██╔══╝  ██╔══██╗  ╚██╔╝
#  ╚██████╔╝██║  ██║███████╗███████╗███████╗██║  ██║   ██║
#   ╚═════╝ ╚═╝  ╚═╝╚══════╝╚══════╝╚══════╝╚═╝  ╚═╝   ╚═╝
#  المعرض الذكي — Smart Gallery
# ═══════════════════════════════════════════════════════════════

# ── إشارات التحميل غير المتزامن ──────────────────────────────
class ThumbSignals(QObject):
    loaded  = pyqtSignal(str, QPixmap)   # filepath, thumbnail
    failed  = pyqtSignal(str)


class ThumbnailRunnable(QRunnable):
    """يُحمِّل مصغرة صورة في خيط خلفي"""
    _mutex = QMutex()

    def __init__(self, filepath: str, size: QSize):
        super().__init__()
        self.filepath = filepath
        self.size     = size
        self.signals  = ThumbSignals()
        self.setAutoDelete(True)

    def run(self):
        try:
            pm = QPixmap(self.filepath)
            if pm.isNull():
                self.signals.failed.emit(self.filepath)
                return
            thumb = pm.scaled(self.size,
                               Qt.AspectRatioMode.KeepAspectRatio,
                               Qt.TransformationMode.SmoothTransformation)
            self.signals.loaded.emit(self.filepath, thumb)
        except Exception:
            self.signals.failed.emit(self.filepath)


# ── بطاقة الصورة المصغرة ─────────────────────────────────────
class ThumbnailCard(QFrame):
    clicked = pyqtSignal(str)

    _CARD_STYLE = """
        ThumbnailCard{
            background-color:#1a1a20;
            border:1px solid #2d2d34;
            border-radius:10px;}
        ThumbnailCard:hover{
            background-color:#1e2a3a;
            border:1px solid #3b82f6;}
    """
    _CARD_SEL_STYLE = """
        ThumbnailCard{
            background-color:#1e3a5f;
            border:2px solid #60a5fa;
            border-radius:10px;}
    """

    def __init__(self, filepath: str, parent=None):
        super().__init__(parent)
        self.filepath   = filepath
        self.selected   = False
        self.setFixedSize(THUMB_W + 16, THUMB_H + 38)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setStyleSheet(self._CARD_STYLE)
        self.setToolTip(filepath)

        lyt = QVBoxLayout(self)
        lyt.setContentsMargins(6, 6, 6, 4)
        lyt.setSpacing(4)

        self.img_lbl = QLabel()
        self.img_lbl.setFixedSize(THUMB_W, THUMB_H)
        self.img_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.img_lbl.setStyleSheet(
            "background-color:#111116;border-radius:6px;color:#475569;font-size:10px;")
        self.img_lbl.setText("⏳")
        lyt.addWidget(self.img_lbl)

        name = os.path.basename(filepath)
        if len(name) > 20:
            name = name[:18] + "…"
        self.name_lbl = QLabel(name)
        self.name_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.name_lbl.setStyleSheet(
            "color:#94a3b8;font-size:10px;font-family:'Segoe UI';")
        lyt.addWidget(self.name_lbl)

    def set_thumbnail(self, pixmap: QPixmap):
        # توسيط المصغرة على خلفية معتمة بحجم ثابت
        canvas = QPixmap(THUMB_W, THUMB_H)
        canvas.fill(QColor("#111116"))
        p = QPainter(canvas)
        p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        x = (THUMB_W - pixmap.width())  // 2
        y = (THUMB_H - pixmap.height()) // 2
        p.drawPixmap(x, y, pixmap)
        p.end()
        self.img_lbl.setPixmap(canvas)

    def set_error(self):
        self.img_lbl.setText("❌")
        self.img_lbl.setStyleSheet(
            "background-color:#1a0a0a;border-radius:6px;color:#ef4444;font-size:18px;")

    def set_selected(self, val: bool):
        self.selected = val
        self.setStyleSheet(self._CARD_SEL_STYLE if val else self._CARD_STYLE)

    def mouseDoubleClickEvent(self, event):
        self.clicked.emit(self.filepath)

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.clicked.emit(self.filepath)


# ── قسم المجلد ───────────────────────────────────────────────
class FolderSection(QWidget):
    image_opened = pyqtSignal(str)

    def __init__(self, folder_path: str, parent=None):
        super().__init__(parent)
        self.folder_path = folder_path
        self.cards: dict[str, ThumbnailCard] = {}
        self.collapsed = False

        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 12)
        root.setSpacing(6)

        # ── رأس المجلد ──
        header = QFrame()
        header.setStyleSheet("""
            QFrame{background-color:#161620;border-radius:8px;
                   border:1px solid #2d2d34;}
            QFrame:hover{border-color:#3b82f6;}
        """)
        hl = QHBoxLayout(header)
        hl.setContentsMargins(12, 8, 12, 8)

        self.toggle_btn = QPushButton("▼")
        self.toggle_btn.setFixedSize(24, 24)
        self.toggle_btn.setStyleSheet(
            "QPushButton{background:transparent;border:none;color:#60a5fa;"
            "font-size:12px;font-weight:bold;}"
            "QPushButton:hover{color:#93c5fd;}")
        self.toggle_btn.clicked.connect(self._toggle_collapse)

        folder_icon = QLabel("📁")
        folder_icon.setStyleSheet("font-size:16px;")

        folder_name = os.path.basename(folder_path) or folder_path
        self.title_lbl = QLabel(f"  {folder_name}")
        self.title_lbl.setStyleSheet(
            "color:#f1f5f9;font-family:'Segoe UI';font-size:13px;font-weight:bold;")

        self.path_lbl = QLabel(folder_path)
        self.path_lbl.setStyleSheet("color:#475569;font-size:10px;")

        self.count_lbl = QLabel("0 images")
        self.count_lbl.setStyleSheet(
            "color:#3b82f6;font-family:'Segoe UI';font-size:11px;font-weight:bold;")
        self.count_lbl.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)

        hl.addWidget(self.toggle_btn)
        hl.addWidget(folder_icon)
        hl.addWidget(self.title_lbl)
        hl.addWidget(self.path_lbl, stretch=1)
        hl.addWidget(self.count_lbl)
        root.addWidget(header)

        # ── شبكة المصغرات ──
        self.grid_container = QWidget()
        self.grid_container.setStyleSheet("background:transparent;")
        self.grid_layout = QGridLayout(self.grid_container)
        self.grid_layout.setContentsMargins(4, 4, 4, 4)
        self.grid_layout.setSpacing(8)
        root.addWidget(self.grid_container)

        self._pool = QThreadPool.globalInstance()

    # ── طيّ / فتح ──
    def _toggle_collapse(self):
        self.collapsed = not self.collapsed
        self.grid_container.setVisible(not self.collapsed)
        self.toggle_btn.setText("▶" if self.collapsed else "▼")

    # ── إضافة صورة ──
    def add_image(self, filepath: str):
        if filepath in self.cards:
            return
        card = ThumbnailCard(filepath)
        card.clicked.connect(self.image_opened)
        self.cards[filepath] = card

        count = len(self.cards)
        row   = (count - 1) // THUMB_COLS
        col   = (count - 1) % THUMB_COLS
        self.grid_layout.addWidget(card, row, col)
        self._update_count()
        self._load_thumb(filepath, card)

    def remove_image(self, filepath: str):
        card = self.cards.pop(filepath, None)
        if card:
            self.grid_layout.removeWidget(card)
            card.deleteLater()
        self._rebuild_grid()
        self._update_count()

    def _rebuild_grid(self):
        """يُعيد ترتيب الشبكة بعد الحذف"""
        for i, (fp, card) in enumerate(self.cards.items()):
            self.grid_layout.addWidget(card, i // THUMB_COLS, i % THUMB_COLS)

    def _update_count(self):
        n = len(self.cards)
        self.count_lbl.setText(f"{n} image{'s' if n != 1 else ''}")

    def _load_thumb(self, filepath: str, card: ThumbnailCard):
        runnable = ThumbnailRunnable(filepath, QSize(THUMB_W, THUMB_H))
        runnable.signals.loaded.connect(lambda fp, px: self._on_thumb_loaded(fp, px))
        runnable.signals.failed.connect(lambda fp: self._on_thumb_failed(fp))
        self._pool.start(runnable)

    def _on_thumb_loaded(self, filepath: str, pixmap: QPixmap):
        card = self.cards.get(filepath)
        if card:
            card.set_thumbnail(pixmap)

    def _on_thumb_failed(self, filepath: str):
        card = self.cards.get(filepath)
        if card:
            card.set_error()

    def image_count(self) -> int:
        return len(self.cards)

    def has_images(self) -> bool:
        return bool(self.cards)


# ── المعرض الرئيسي ───────────────────────────────────────────
class SmartGalleryView(QWidget):
    """
    المعرض الذكي: يعرض جميع الصور مُنظَّمة بمجلدات،
    مع مراقبة فورية عبر QFileSystemWatcher.
    """
    image_open_requested = pyqtSignal(str)

    # نمط داكن موحّد
    _STYLE = """
        SmartGalleryView{background-color:#050506;}
        QScrollArea{background-color:#050506;border:none;}
        QWidget#galleryContent{background-color:#050506;}
        QLineEdit{background-color:#1e1e24;color:#f1f5f9;
            border:1px solid #2d2d34;border-radius:8px;
            padding:6px 12px;font-size:13px;font-family:'Segoe UI';}
        QLineEdit:focus{border-color:#3b82f6;}
        QPushButton#addFolderBtn{
            background-color:#0f2a45;color:#60a5fa;
            border:1px solid #1d4ed8;border-radius:8px;
            padding:6px 16px;font-size:12px;font-family:'Segoe UI';}
        QPushButton#addFolderBtn:hover{
            background-color:#1e3a5f;border-color:#3b82f6;}
        QPushButton#refreshBtn{
            background-color:#0f2a20;color:#4ade80;
            border:1px solid #166534;border-radius:8px;
            padding:6px 16px;font-size:12px;}
        QPushButton#refreshBtn:hover{
            background-color:#14532d;border-color:#22c55e;}
        QPushButton#manageFoldersBtn{
            background-color:#2a1f0f;color:#fbbf24;
            border:1px solid #92400e;border-radius:8px;
            padding:6px 16px;font-size:12px;}
        QPushButton#manageFoldersBtn:hover{
            background-color:#451a03;border-color:#f59e0b;}
        QLabel#statsLabel{
            color:#475569;font-size:11px;font-family:'Segoe UI';}
    """

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setStyleSheet(self._STYLE)

        self.watch_folders: list[str] = get_default_watch_folders()
        self.sections:      dict[str, FolderSection] = {}
        self._all_files:    set[str]  = set()

        # مراقب نظام الملفات
        self.watcher = QFileSystemWatcher(self)
        self.watcher.directoryChanged.connect(self._on_directory_changed)

        self._build_ui()
        # تأخير أوّلي حتى تظهر النافذة
        QTimer.singleShot(300, self.full_scan)

    # ── بناء الواجهة ──────────────────────────────────────────
    def _build_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        # ─ شريط الأدوات العلوي ─
        top_bar = QFrame()
        top_bar.setStyleSheet(
            "QFrame{background-color:#0d0d10;border-bottom:1px solid #1e1e24;}")
        top_bar.setFixedHeight(56)
        tbl = QHBoxLayout(top_bar)
        tbl.setContentsMargins(16, 8, 16, 8)
        tbl.setSpacing(10)

        gallery_title = QLabel("🖼️  Smart Gallery")
        gallery_title.setStyleSheet(
            "color:#60a5fa;font-family:'Segoe UI';font-size:15px;font-weight:bold;")
        tbl.addWidget(gallery_title)

        tbl.addSpacing(16)

        # شريط البحث
        self.search_edit = QLineEdit()
        self.search_edit.setPlaceholderText("🔍  Search images…")
        self.search_edit.setFixedWidth(280)
        self.search_edit.textChanged.connect(self._on_search)
        tbl.addWidget(self.search_edit)

        tbl.addStretch()

        # إحصائيات
        self.stats_lbl = QLabel("0 images · 0 folders")
        self.stats_lbl.setObjectName("statsLabel")
        tbl.addWidget(self.stats_lbl)

        tbl.addSpacing(8)

        btn_add = QPushButton("➕ Add Folder")
        btn_add.setObjectName("addFolderBtn")
        btn_add.setToolTip("Add a new folder to watch")
        btn_add.clicked.connect(self._add_folder_dialog)
        tbl.addWidget(btn_add)

        btn_manage = QPushButton("⚙️ Manage")
        btn_manage.setObjectName("manageFoldersBtn")
        btn_manage.setToolTip("Manage watched folders")
        btn_manage.clicked.connect(self._manage_folders_dialog)
        tbl.addWidget(btn_manage)

        btn_refresh = QPushButton("🔄 Refresh")
        btn_refresh.setObjectName("refreshBtn")
        btn_refresh.setToolTip("Rescan all folders")
        btn_refresh.clicked.connect(self.full_scan)
        tbl.addWidget(btn_refresh)

        root.addWidget(top_bar)

        # ─ منطقة التمرير ─
        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)

        self.content = QWidget()
        self.content.setObjectName("galleryContent")
        self.content_layout = QVBoxLayout(self.content)
        self.content_layout.setContentsMargins(16, 16, 16, 16)
        self.content_layout.setSpacing(4)
        self.content_layout.addStretch()

        self.scroll.setWidget(self.content)
        root.addWidget(self.scroll)

        # ─ شريط الحالة السفلي ─
        self.progress_bar = QProgressBar()
        self.progress_bar.setFixedHeight(3)
        self.progress_bar.setTextVisible(False)
        self.progress_bar.setStyleSheet(
            "QProgressBar{background:#111116;border:none;}"
            "QProgressBar::chunk{background:#3b82f6;}")
        self.progress_bar.hide()
        root.addWidget(self.progress_bar)

    # ── مسح كامل ─────────────────────────────────────────────
    def full_scan(self):
        """يمسح جميع المجلدات المراقبة ويُحدِّث المعرض"""
        self.progress_bar.setRange(0, 0)
        self.progress_bar.show()

        # تنظيف الأقسام القديمة
        for sec in self.sections.values():
            self.content_layout.removeWidget(sec)
            sec.deleteLater()
        self.sections.clear()
        self._all_files.clear()

        # تحديث المراقب
        current_watched = self.watcher.directories()
        if current_watched:
            self.watcher.removePaths(current_watched)

        total_images = 0
        for folder in self.watch_folders:
            if not os.path.isdir(folder):
                continue
            self.watcher.addPath(folder)
            images = self._collect_images(folder)
            if not images:
                continue
            sec = self._get_or_create_section(folder)
            for fp in images:
                sec.add_image(fp)
                self._all_files.add(fp)
                total_images += len(images)

        self._update_stats()
        self.progress_bar.hide()

    def _collect_images(self, folder: str) -> list[str]:
        """يجمع الصور من المجلد (غير متكرر - المستوى الأول فقط)"""
        try:
            files = []
            for f in sorted(os.listdir(folder)):
                fp = os.path.join(folder, f)
                if os.path.isfile(fp) and f.lower().endswith(IMAGE_EXTENSIONS):
                    files.append(fp)
            return files
        except PermissionError:
            return []

    def _get_or_create_section(self, folder: str) -> FolderSection:
        if folder not in self.sections:
            sec = FolderSection(folder)
            sec.image_opened.connect(self.image_open_requested)
            # أضف قبل الـ stretch
            idx = self.content_layout.count() - 1
            self.content_layout.insertWidget(idx, sec)
            self.sections[folder] = sec
        return self.sections[folder]

    # ── مراقبة التغييرات ─────────────────────────────────────
    def _on_directory_changed(self, folder_path: str):
        """يُستدعى تلقائيًا عند أي تغيير في المجلد"""
        if not os.path.isdir(folder_path):
            return
        QTimer.singleShot(500, lambda: self._rescan_folder(folder_path))

    def _rescan_folder(self, folder_path: str):
        """يُحدِّث قسم مجلد محدد"""
        current_files = set(self._collect_images(folder_path))
        sec = self._get_or_create_section(folder_path)

        # الملفات الجديدة
        existing = set(sec.cards.keys())
        new_files = current_files - existing
        removed   = existing - current_files

        for fp in new_files:
            sec.add_image(fp)
            self._all_files.add(fp)

        for fp in removed:
            sec.remove_image(fp)
            self._all_files.discard(fp)

        # إخفاء القسم إذا فَرَغ
        if not sec.has_images():
            self.content_layout.removeWidget(sec)
            sec.deleteLater()
            del self.sections[folder_path]

        self._update_stats()

    # ── البحث ────────────────────────────────────────────────
    def _on_search(self, text: str):
        text = text.strip().lower()
        for sec in self.sections.values():
            visible_in_section = 0
            for fp, card in sec.cards.items():
                match = not text or text in os.path.basename(fp).lower()
                card.setVisible(match)
                if match:
                    visible_in_section += 1
            sec.setVisible(visible_in_section > 0)

    # ── إدارة المجلدات ───────────────────────────────────────
    def _add_folder_dialog(self):
        folder = QFileDialog.getExistingDirectory(
            self, "Select Folder to Watch",
            os.path.expanduser("~"))
        if folder and folder not in self.watch_folders:
            self.watch_folders.append(folder)
            self.watcher.addPath(folder)
            # إضافة صور المجلد الجديد
            sec = self._get_or_create_section(folder)
            for fp in self._collect_images(folder):
                sec.add_image(fp)
                self._all_files.add(fp)
            self._update_stats()

    def _manage_folders_dialog(self):
        dlg = ManageFoldersDialog(self.watch_folders, self)
        if dlg.exec() == QDialog.DialogCode.Accepted:
            new_folders = dlg.get_folders()
            removed = set(self.watch_folders) - set(new_folders)
            added   = set(new_folders) - set(self.watch_folders)

            # إزالة المجلدات المحذوفة
            for folder in removed:
                if folder in self.sections:
                    sec = self.sections.pop(folder)
                    self.content_layout.removeWidget(sec)
                    sec.deleteLater()
                self.watcher.removePath(folder)

            self.watch_folders = new_folders

            # إضافة المجلدات الجديدة
            for folder in added:
                self.watcher.addPath(folder)
                sec = self._get_or_create_section(folder)
                for fp in self._collect_images(folder):
                    sec.add_image(fp)
                    self._all_files.add(fp)

            self._update_stats()

    def _update_stats(self):
        total = sum(sec.image_count() for sec in self.sections.values())
        folders = len(self.sections)
        self.stats_lbl.setText(
            f"{total} image{'s' if total != 1 else ''} · "
            f"{folders} folder{'s' if folders != 1 else ''}")

    def add_watch_folder(self, folder: str):
        """واجهة عامة: يضيف مجلدًا للمراقبة"""
        if os.path.isdir(folder) and folder not in self.watch_folders:
            self.watch_folders.append(folder)
            self.watcher.addPath(folder)
            sec = self._get_or_create_section(folder)
            for fp in self._collect_images(folder):
                sec.add_image(fp)
                self._all_files.add(fp)
            self._update_stats()


# ── حوار إدارة المجلدات ──────────────────────────────────────
class ManageFoldersDialog(QDialog):
    def __init__(self, folders: list[str], parent=None):
        super().__init__(parent)
        self.setWindowTitle("⚙️  Manage Watched Folders")
        self.setMinimumSize(600, 400)
        self.setModal(True)
        self.setStyleSheet("""
            QDialog{background-color:#0f0f12;color:#f1f5f9;
                    font-family:'Segoe UI',Arial;}
            QListWidget{background-color:#1a1a20;color:#f1f5f9;
                border:1px solid #2d2d34;border-radius:8px;
                font-size:12px;padding:4px;}
            QListWidget::item{padding:8px 12px;border-radius:4px;}
            QListWidget::item:selected{background-color:#1d4ed8;color:#fff;}
            QListWidget::item:hover{background-color:#1e2a3a;}
            QPushButton{background-color:#1e1e24;color:#f1f5f9;
                border:1px solid #2d2d34;border-radius:8px;
                padding:7px 18px;font-size:12px;}
            QPushButton:hover{background-color:#2d2d34;border-color:#3b82f6;color:#60a5fa;}
            QPushButton#addBtn{background-color:#0f2a45;color:#60a5fa;
                border-color:#1d4ed8;}
            QPushButton#addBtn:hover{background-color:#1e3a5f;border-color:#3b82f6;}
            QPushButton#removeBtn{background-color:#2d1515;color:#fca5a5;
                border-color:#7f1d1d;}
            QPushButton#removeBtn:hover{background-color:#7f1d1d;border-color:#ef4444;}
        """)

        lyt = QVBoxLayout(self)
        lyt.setContentsMargins(20, 20, 20, 20)
        lyt.setSpacing(12)

        title = QLabel("📁  Watched Folders")
        title.setStyleSheet(
            "color:#60a5fa;font-size:14px;font-weight:bold;")
        lyt.addWidget(title)

        info = QLabel(
            "OmniView monitors these folders for new images in real-time.\n"
            "Changes are reflected automatically in the gallery.")
        info.setStyleSheet("color:#64748b;font-size:11px;")
        lyt.addWidget(info)

        self.list_widget = QListWidget()
        for f in folders:
            self.list_widget.addItem(f)
        lyt.addWidget(self.list_widget)

        btn_row = QHBoxLayout()
        btn_row.setSpacing(8)

        btn_add = QPushButton("➕ Add Folder")
        btn_add.setObjectName("addBtn")
        btn_add.clicked.connect(self._add)

        btn_remove = QPushButton("🗑️ Remove Selected")
        btn_remove.setObjectName("removeBtn")
        btn_remove.clicked.connect(self._remove)

        btn_ok     = QPushButton("✅ Apply")
        btn_cancel = QPushButton("✖ Cancel")
        btn_ok.clicked.connect(self.accept)
        btn_cancel.clicked.connect(self.reject)

        btn_row.addWidget(btn_add)
        btn_row.addWidget(btn_remove)
        btn_row.addStretch()
        btn_row.addWidget(btn_ok)
        btn_row.addWidget(btn_cancel)
        lyt.addLayout(btn_row)

    def _add(self):
        folder = QFileDialog.getExistingDirectory(
            self, "Select Folder", os.path.expanduser("~"))
        if folder:
            # تحقق من عدم التكرار
            items = [self.list_widget.item(i).text()
                     for i in range(self.list_widget.count())]
            if folder not in items:
                self.list_widget.addItem(folder)

    def _remove(self):
        row = self.list_widget.currentRow()
        if row >= 0:
            self.list_widget.takeItem(row)

    def get_folders(self) -> list[str]:
        return [self.list_widget.item(i).text()
                for i in range(self.list_widget.count())]


# ═══════════════════════════════════════════════════════════════
#  التطبيق الرئيسي
# ═══════════════════════════════════════════════════════════════
class ProfessionalMediaPlatform(QMainWindow):
    def __init__(self, initial_file=None):
        super().__init__()
        self.current_filepath = None
        self.media_list       = []
        self.zoom_factor      = 1.0
        self.rotation_angle   = 0
        self.drag_position    = None
        self.is_looping       = False
        self._pending_fit     = False
        self._current_speed   = 1.0

        self.multimedia_enabled = MULTIMEDIA_AVAILABLE
        if self.multimedia_enabled:
            try:
                self.media_player = QMediaPlayer()
                self.audio_output = QAudioOutput()
                self.media_player.setAudioOutput(self.audio_output)
            except Exception:
                self.multimedia_enabled = False

        self.setAcceptDrops(True)
        self.init_ui()

        if self.multimedia_enabled:
            try:
                self.media_player.positionChanged.connect(self.on_video_position_changed)
                self.media_player.durationChanged.connect(self.on_video_duration_changed)
                self.media_player.mediaStatusChanged.connect(self.on_media_status_changed)
                self.media_player.playbackStateChanged.connect(self.on_playback_state_changed)
            except Exception:
                self.multimedia_enabled = False

        if initial_file and os.path.isfile(initial_file):
            self.load_media(initial_file)

    # ─────────────────────────────────────────────────────────
    def init_ui(self):
        self.setWindowTitle("OmniView Platform – Eng. Mohamed Shaheed Al-Aajibi")
        self.resize(1250, 820)
        self.setStyleSheet("""
            QMainWindow{background-color:#0b0b0d;}
            QToolBar{background-color:#121215;border-bottom:1px solid #1e1e24;
                spacing:10px;padding:5px;}
            QToolBar QToolButton{color:#f1f5f9;background-color:#1e1e24;
                border:1px solid #2d2d34;border-radius:8px;
                padding:6px 12px;font-family:'Segoe UI',Arial;font-size:13px;}
            QToolBar QToolButton:hover{background-color:#2d2d34;
                border-color:#3b82f6;color:#60a5fa;}
            QScrollArea{border:none;background-color:#050506;}
            QStatusBar{background-color:#121215;color:#94a3b8;
                font-family:'Segoe UI';font-size:12px;
                border-top:1px solid #1e1e24;}
            QSlider::groove:horizontal{border:1px solid #2d2d34;height:6px;
                background:#1e1e24;border-radius:3px;}
            QSlider::sub-page:horizontal{background:#3b82f6;border-radius:3px;}
            QSlider::handle:horizontal{background:#fff;border:2px solid #3b82f6;
                width:14px;height:14px;margin:-4px 0;border-radius:7px;}
            QToolTip{background-color:#1a1a1e;color:#60a5fa;
                border:1px solid #3b82f6;border-radius:6px;
                padding:8px;font-size:12px;}
            QComboBox{background-color:#1e1e24;color:#f1f5f9;
                border:1px solid #2d2d34;border-radius:6px;
                padding:3px 8px;font-size:12px;}
            QComboBox:hover{border-color:#3b82f6;}
            QComboBox QAbstractItemView{background-color:#1a1a20;
                color:#f1f5f9;selection-background-color:#3b82f6;
                border:1px solid #3b82f6;}
        """)

        self.central_stack = QStackedWidget()
        self.setCentralWidget(self.central_stack)

        # ── 0: شاشة البداية
        self.create_splash_screen()

        # ── 1: عارض الصور
        self.scroll_area      = QScrollArea()
        self.scroll_area.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.image_container  = QWidget()
        lyt = QVBoxLayout(self.image_container)
        lyt.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lyt.setContentsMargins(0, 0, 0, 0)
        self.image_label = QLabel()
        self.image_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.image_label.setScaledContents(False)
        lyt.addWidget(self.image_label)
        self.scroll_area.setWidget(self.image_container)
        self.scroll_area.setWidgetResizable(True)
        self.scroll_area.viewport().installEventFilter(self)
        self.central_stack.addWidget(self.scroll_area)

        # ── 2: مشغل الفيديو
        self.video_widget = QVideoWidget()
        self.video_widget.setStyleSheet("background:#000;")
        if self.multimedia_enabled:
            self.media_player.setVideoOutput(self.video_widget)
        self.central_stack.addWidget(self.video_widget)

        # ── 3: المقارنة
        self.compare_widget = SplitCompareWidget()
        self.central_stack.addWidget(self.compare_widget)

        # ── 4: المعرض الذكي ← جديد ──
        self.gallery_view = SmartGalleryView()
        self.gallery_view.image_open_requested.connect(self._open_from_gallery)
        self.central_stack.addWidget(self.gallery_view)

        self.central_stack.setCurrentIndex(0)
        self.create_navigation_overlays()
        self.create_actions()
        self.create_toolbar()
        self.create_bottom_dynamic_panels()

    # ─────────────────────────────────────────────────────────
    def create_splash_screen(self):
        w   = QWidget()
        lyt = QVBoxLayout(w)
        lyt.setAlignment(Qt.AlignmentFlag.AlignCenter)

        t = QLabel("OmniView Premium Platform")
        t.setStyleSheet(
            "color:#60a5fa;font-family:'Segoe UI';font-size:28px;font-weight:bold;")
        t.setAlignment(Qt.AlignmentFlag.AlignCenter)

        s = QLabel(
            "Drag & Drop any Image or Video here\n"
            "– or click Open to explore –\n\n"
            "🖼️  Click 'Gallery' to browse all images by folder\n"
            "💡  Click '🔗 Register' to enable right-click → Open with OmniView")
        s.setStyleSheet(
            "color:#64748b;font-family:'Segoe UI';font-size:15px;")
        s.setAlignment(Qt.AlignmentFlag.AlignCenter)

        d = QLabel("Designed & Built by Eng. Mohamed Shaheed Al-Aajibi")
        d.setStyleSheet(
            "color:#3b82f6;font-family:'Segoe UI';"
            "font-size:13px;font-weight:500;margin-top:30px;")
        d.setAlignment(Qt.AlignmentFlag.AlignCenter)

        lyt.addWidget(t)
        lyt.addSpacing(10)
        lyt.addWidget(s)
        lyt.addWidget(d)
        self.central_stack.addWidget(w)

    # ─────────────────────────────────────────────────────────
    def create_navigation_overlays(self):
        sty = (
            "QPushButton{background-color:rgba(18,18,21,180);color:#f8fafc;"
            "border:1px solid rgba(255,255,255,.10);border-radius:27px;"
            "font-size:24px;font-weight:bold;}"
            "QPushButton:hover{background-color:rgba(59,130,246,210);"
            "border-color:#60a5fa;color:#fff;}"
            "QPushButton:pressed{background-color:rgba(37,99,235,230);}")
        self.btn_prev = QPushButton("❮", self)
        self.btn_prev.setFixedSize(58, 58)
        self.btn_prev.setStyleSheet(sty)
        self.btn_prev.setToolTip("Previous (← / PageUp)")
        self.btn_prev.clicked.connect(self.show_previous_media)
        self.btn_prev.hide()

        self.btn_next = QPushButton("❯", self)
        self.btn_next.setFixedSize(58, 58)
        self.btn_next.setStyleSheet(sty)
        self.btn_next.setToolTip("Next (→ / PageDown)")
        self.btn_next.clicked.connect(self.show_next_media)
        self.btn_next.hide()

    def _reposition_nav_buttons(self):
        p  = 20
        y  = (self.height() - self.btn_prev.height()) // 2
        self.btn_prev.move(p, y)
        self.btn_next.move(self.width() - self.btn_next.width() - p, y)
        self.btn_prev.raise_()
        self.btn_next.raise_()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        idx = self.central_stack.currentIndex()
        if idx not in (0, 4):
            self._reposition_nav_buttons()
        if self._pending_fit and idx == 1:
            self._pending_fit = False
            self._apply_fit_to_screen()

    # ─────────────────────────────────────────────────────────
    def create_actions(self):
        self.open_act = QAction("📂 Open Media", self)
        self.open_act.setShortcut(QKeySequence.StandardKey.Open)
        self.open_act.triggered.connect(self.open_file_dialog)

        self.gallery_act = QAction("🖼️ Gallery", self)
        self.gallery_act.setShortcut(QKeySequence("G"))
        self.gallery_act.setToolTip(
            "<b>Smart Gallery (G)</b><br>"
            "Browse all images organized by folders.<br>"
            "Auto-syncs when new images are added.")
        self.gallery_act.triggered.connect(self.toggle_gallery)

        self.prev_act = QAction("◀ Prev", self)
        self.prev_act.setShortcuts([Qt.Key.Key_PageUp, Qt.Key.Key_A])
        self.prev_act.triggered.connect(self.show_previous_media)

        self.next_act = QAction("Next ▶", self)
        self.next_act.setShortcuts([Qt.Key.Key_PageDown, Qt.Key.Key_D])
        self.next_act.triggered.connect(self.show_next_media)

        self.zoom_in_act = QAction("➕ Zoom In", self)
        self.zoom_in_act.setShortcut(QKeySequence.StandardKey.ZoomIn)
        self.zoom_in_act.triggered.connect(self.zoom_in)

        self.zoom_out_act = QAction("➖ Zoom Out", self)
        self.zoom_out_act.setShortcut(QKeySequence.StandardKey.ZoomOut)
        self.zoom_out_act.triggered.connect(self.zoom_out)

        self.rot_right_act = QAction("⟳ Rotate", self)
        self.rot_right_act.triggered.connect(self.rotate_right)

        self.fit_act = QAction("🖥️ Fit Screen", self)
        self.fit_act.triggered.connect(self.fit_to_screen)

        self.compare_act = QAction("⚖️ Compare Split", self)
        self.compare_act.setShortcut(QKeySequence("C"))
        self.compare_act.triggered.connect(self.toggle_compare_mode)

        self.print_act = QAction("🖨️ Print / Preview", self)
        self.print_act.setShortcut(QKeySequence.StandardKey.Print)
        self.print_act.triggered.connect(self.open_print_dialog)

        self.delete_act = QAction("🗑️ Delete", self)
        self.delete_act.setShortcut(QKeySequence(Qt.Key.Key_Delete))
        self.delete_act.setToolTip(
            "<b>Delete File (Del)</b><br>Moves to Recycle Bin.")
        self.delete_act.triggered.connect(self.delete_current_file)

        self.register_act = QAction("🔗 Register", self)
        self.register_act.setToolTip(
            "<b>Register OmniView with Windows</b><br>"
            "Adds 'Open with OmniView' to right-click menu.")
        self.register_act.triggered.connect(self.show_register_dialog)

        self.about_act = QAction("ℹ️ About", self)
        self.about_act.triggered.connect(self.show_about)

    def create_toolbar(self):
        tb = QToolBar("Toolbar")
        tb.setMovable(False)
        tb.setIconSize(QSize(20, 20))
        self.addToolBar(tb)

        tb.addAction(self.open_act)
        tb.addAction(self.gallery_act)    # ← زر المعرض
        tb.addSeparator()
        tb.addAction(self.prev_act)
        tb.addAction(self.next_act)
        tb.addSeparator()
        tb.addAction(self.zoom_in_act)
        tb.addAction(self.zoom_out_act)
        tb.addAction(self.fit_act)
        tb.addAction(self.rot_right_act)
        tb.addAction(self.compare_act)
        tb.addSeparator()
        tb.addAction(self.print_act)
        tb.addSeparator()
        tb.addAction(self.delete_act)
        tb.addSeparator()
        tb.addAction(self.register_act)
        tb.addSeparator()
        tb.addAction(self.about_act)

        QTimer.singleShot(0, self._style_special_buttons)

    def _style_special_buttons(self):
        for tb in self.findChildren(QToolBar):
            for btn in tb.findChildren(QToolButton):
                act = btn.defaultAction()
                if act == self.delete_act:
                    btn.setObjectName("deleteBtn")
                    btn.setStyleSheet("""
                        QToolButton{color:#fca5a5;background-color:#2d1515;
                            border:1px solid #7f1d1d;border-radius:8px;
                            padding:6px 12px;font-family:'Segoe UI',Arial;font-size:13px;}
                        QToolButton:hover{background-color:#7f1d1d;
                            border-color:#ef4444;color:#ffffff;}
                        QToolButton:pressed{background-color:#991b1b;}""")
                elif act == self.register_act:
                    btn.setObjectName("registerBtn")
                    btn.setStyleSheet("""
                        QToolButton{color:#86efac;background-color:#052e16;
                            border:1px solid #166534;border-radius:8px;
                            padding:6px 12px;font-family:'Segoe UI',Arial;font-size:13px;}
                        QToolButton:hover{background-color:#166534;
                            border-color:#22c55e;color:#ffffff;}
                        QToolButton:pressed{background-color:#14532d;}""")
                elif act == self.gallery_act:
                    btn.setObjectName("galleryBtn")
                    btn.setStyleSheet("""
                        QToolButton{color:#c4b5fd;background-color:#1e1030;
                            border:1px solid #5b21b6;border-radius:8px;
                            padding:6px 12px;font-family:'Segoe UI',Arial;font-size:13px;}
                        QToolButton:hover{background-color:#2e1065;
                            border-color:#8b5cf6;color:#ddd6fe;}
                        QToolButton:checked{background-color:#4c1d95;
                            border-color:#7c3aed;color:#ede9fe;}
                        QToolButton:pressed{background-color:#3b0764;}""")
                    btn.setCheckable(True)

    # ─────────────────────────────────────────────────────────
    #  المعرض الذكي – toggle
    # ─────────────────────────────────────────────────────────
    def toggle_gallery(self):
        """تبديل عرض المعرض"""
        if self.central_stack.currentIndex() == 4:
            # الرجوع إلى آخر وضع كان عليه
            if self.current_filepath:
                if self.current_filepath.lower().endswith(VIDEO_EXTENSIONS):
                    self.show_video_mode()
                else:
                    self.show_image_mode()
            else:
                self.central_stack.setCurrentIndex(0)
            self._set_gallery_btn_checked(False)
        else:
            # الانتقال للمعرض
            if self.multimedia_enabled:
                try:
                    self.media_player.pause()
                except Exception:
                    pass
            self.central_stack.setCurrentIndex(4)
            self.image_control_widget.hide()
            self.video_control_widget.hide()
            self.btn_prev.hide()
            self.btn_next.hide()
            self.status_bar.showMessage(
                "🖼️  Smart Gallery | Double-click image to open | G = toggle | 🔄 auto-syncs")
            self._set_gallery_btn_checked(True)

    def _set_gallery_btn_checked(self, val: bool):
        """يضبط حالة زر Gallery في شريط الأدوات"""
        for tb in self.findChildren(QToolBar):
            for btn in tb.findChildren(QToolButton):
                if btn.defaultAction() == self.gallery_act:
                    btn.setChecked(val)

    def _open_from_gallery(self, filepath: str):
        """يُفتح من المعرض → يتحول لعارض الصور"""
        self._set_gallery_btn_checked(False)
        self.load_media(filepath)

    # ─────────────────────────────────────────────────────────
    #  Register dialog  (لم يتغير)
    # ─────────────────────────────────────────────────────────
    def show_register_dialog(self):
        if sys.platform != "win32":
            QMessageBox.information(self, "Windows Only",
                                    "This feature is only available on Windows.")
            return
        dlg = QDialog(self)
        dlg.setWindowTitle("🔗  Register OmniView with Windows")
        dlg.setFixedSize(520, 380)
        dlg.setStyleSheet("""
            QDialog{background-color:#0f0f12;color:#f1f5f9;font-family:'Segoe UI',Arial;}
            QLabel{color:#cbd5e1;font-size:12px;}
            QPushButton{background-color:#1e1e24;color:#f1f5f9;border:1px solid #2d2d34;
                border-radius:8px;padding:10px 24px;font-size:13px;font-weight:500;}
            QPushButton:hover{background-color:#2d2d34;border-color:#3b82f6;color:#60a5fa;}
            QPushButton#regBtn{background-color:#166534;border-color:#22c55e;color:#bbf7d0;}
            QPushButton#regBtn:hover{background-color:#15803d;border-color:#4ade80;color:#ffffff;}
            QPushButton#unregBtn{background-color:#7f1d1d;border-color:#ef4444;color:#fecaca;}
            QPushButton#unregBtn:hover{background-color:#991b1b;border-color:#f87171;color:#ffffff;}
        """)
        lyt = QVBoxLayout(dlg)
        lyt.setContentsMargins(24, 24, 24, 24)
        lyt.setSpacing(16)

        title = QLabel("🔗  Open with OmniView — Windows Integration")
        title.setStyleSheet("color:#60a5fa;font-size:15px;font-weight:bold;")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lyt.addWidget(title)

        info = QLabel(
            "Registering adds <b>'Open with OmniView'</b> to the right-click\n"
            "context menu for all supported image and video formats.\n\n"
            "✅ After registering:\n"
            "   Right-click any image/video → Open with → OmniView\n\n"
            "⚠️  Administrator rights may be required.")
        info.setStyleSheet("color:#94a3b8;font-size:12px;")
        info.setWordWrap(True)
        lyt.addWidget(info)

        if getattr(sys, 'frozen', False):
            current_path = sys.executable
        else:
            current_path = f'python "{os.path.abspath(sys.argv[0])}"'
        path_lbl = QLabel(f"📄 App path: {current_path}")
        path_lbl.setStyleSheet("color:#475569;font-size:10px;")
        path_lbl.setWordWrap(True)
        lyt.addWidget(path_lbl)
        lyt.addStretch()

        btn_row = QHBoxLayout(); btn_row.setSpacing(12)
        btn_reg   = QPushButton("✅  Register Now"); btn_reg.setObjectName("regBtn")
        btn_unreg = QPushButton("🗑️  Unregister");  btn_unreg.setObjectName("unregBtn")
        btn_close = QPushButton("✖  Close")
        btn_reg.clicked.connect(lambda: self._do_register(dlg))
        btn_unreg.clicked.connect(lambda: self._do_unregister(dlg))
        btn_close.clicked.connect(dlg.reject)
        btn_row.addWidget(btn_reg); btn_row.addWidget(btn_unreg)
        btn_row.addStretch(); btn_row.addWidget(btn_close)
        lyt.addLayout(btn_row)
        dlg.exec()

    def _do_register(self, parent_dlg=None):
        ok, msg = register_with_windows()
        icon = QMessageBox.Icon.Information if ok else QMessageBox.Icon.Warning
        box  = QMessageBox(icon, "Registration Result", msg, parent=self)
        box.setStyleSheet(
            "QMessageBox{background-color:#0f0f12;color:#f1f5f9;font-family:'Segoe UI';}"
            "QMessageBox QLabel{color:#f1f5f9;font-size:13px;}"
            "QPushButton{background:#1e1e24;color:#f1f5f9;border:1px solid #2d2d34;"
            "border-radius:6px;padding:6px 16px;}")
        box.exec()
        if ok:
            self.status_bar.showMessage(
                "✅ OmniView registered! Right-click images → Open with OmniView", 6000)

    def _do_unregister(self, parent_dlg=None):
        ok, msg = unregister_from_windows()
        icon = QMessageBox.Icon.Information if ok else QMessageBox.Icon.Warning
        box  = QMessageBox(icon, "Unregister Result", msg, parent=self)
        box.setStyleSheet(
            "QMessageBox{background-color:#0f0f12;color:#f1f5f9;font-family:'Segoe UI';}"
            "QMessageBox QLabel{color:#f1f5f9;font-size:13px;}"
            "QPushButton{background:#1e1e24;color:#f1f5f9;border:1px solid #2d2d34;"
            "border-radius:6px;padding:6px 16px;}")
        box.exec()

    # ─────────────────────────────────────────────────────────
    def create_bottom_dynamic_panels(self):
        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)
        self.status_bar.showMessage("Ready | Eng. Mohamed Shaheed Al-Aajibi")

        # ── لوحة الصور ──
        self.image_control_widget = QWidget()
        il = QHBoxLayout(self.image_control_widget)
        il.setContentsMargins(5, 0, 15, 0)
        il.setSpacing(10)
        self.zoom_label = QLabel("100%")
        self.zoom_label.setStyleSheet(
            "color:#f1f5f9;font-weight:bold;font-family:'Segoe UI';font-size:12px;")
        self.zoom_slider = QSlider(Qt.Orientation.Horizontal)
        self.zoom_slider.setMinimum(5); self.zoom_slider.setMaximum(1000)
        self.zoom_slider.setValue(100); self.zoom_slider.setFixedWidth(160)
        self.zoom_slider.valueChanged.connect(self.on_slider_zoom_changed)
        il.addWidget(self.zoom_label)
        il.addWidget(self.zoom_slider)

        # ── لوحة الفيديو ──
        self.video_control_widget = QWidget()
        vl = QHBoxLayout(self.video_control_widget)
        vl.setContentsMargins(5, 0, 15, 0)
        vl.setSpacing(8)
        bsty = ("QPushButton{background:#1e1e24;border:1px solid #2d2d34;"
                "border-radius:4px;color:white;font-size:12px;}"
                "QPushButton:hover{background:#2d2d34;border-color:#3b82f6;}")

        self.btn_play_pause = QPushButton("▶️")
        self.btn_play_pause.setFixedSize(32, 28)
        self.btn_play_pause.setStyleSheet(bsty)
        self.btn_play_pause.clicked.connect(self.toggle_play_pause)

        self.btn_stop = QPushButton("⏹️")
        self.btn_stop.setFixedSize(32, 28)
        self.btn_stop.setStyleSheet(
            "QPushButton{background:#1e1e24;border:1px solid #2d2d34;"
            "border-radius:4px;color:white;font-size:11px;}"
            "QPushButton:hover{background:#2d2d34;border-color:#ef4444;color:#ef4444;}")
        self.btn_stop.clicked.connect(self.stop_video)

        self.btn_loop = QPushButton("🔁")
        self.btn_loop.setCheckable(True)
        self.btn_loop.setFixedSize(32, 28)
        self.btn_loop.setStyleSheet(
            "QPushButton{background:#1e1e24;border:1px solid #2d2d34;"
            "border-radius:4px;color:#94a3b8;font-size:12px;}"
            "QPushButton:hover{background:#2d2d34;border-color:#3b82f6;}"
            "QPushButton:checked{background:#3b82f6;border-color:#60a5fa;color:white;}")
        self.btn_loop.toggled.connect(self.toggle_loop)

        self.time_label = QLabel("00:00 / 00:00")
        self.time_label.setStyleSheet(
            "color:#94a3b8;font-family:Consolas,monospace;font-size:12px;")

        self.timeline_slider = QSlider(Qt.Orientation.Horizontal)
        self.timeline_slider.setMinimum(0)
        self.timeline_slider.sliderMoved.connect(self.set_video_position)

        self.btn_volume = QPushButton("🔊")
        self.btn_volume.setFixedSize(28, 28)
        self.btn_volume.setStyleSheet(
            "background:transparent;border:none;font-size:14px;color:#94a3b8;")
        self.btn_volume.clicked.connect(self.toggle_mute)

        self.volume_slider = QSlider(Qt.Orientation.Horizontal)
        self.volume_slider.setRange(0, 100)
        self.volume_slider.setValue(70)
        self.volume_slider.setFixedWidth(80)
        self.volume_slider.valueChanged.connect(self.on_volume_changed)

        speed_label = QLabel("⚡")
        speed_label.setStyleSheet("color:#94a3b8;font-size:13px;")

        self.cmb_speed = QComboBox()
        self.cmb_speed.setFixedWidth(80)
        self.cmb_speed.setToolTip(
            "<b>Playback Speed</b><br>[ = slower  ] = faster  \\ = reset")
        for spd in PLAYBACK_SPEEDS:
            self.cmb_speed.addItem(
                f"{spd}×" if spd != 1.0 else "1.0× ▶", userData=spd)
        self.cmb_speed.setCurrentIndex(PLAYBACK_SPEEDS.index(1.0))
        self.cmb_speed.currentIndexChanged.connect(self.on_speed_changed)

        vl.addWidget(self.btn_play_pause)
        vl.addWidget(self.btn_stop)
        vl.addWidget(self.btn_loop)
        vl.addWidget(self.time_label)
        vl.addWidget(self.timeline_slider)
        vl.addWidget(self.btn_volume)
        vl.addWidget(self.volume_slider)
        vl.addWidget(speed_label)
        vl.addWidget(self.cmb_speed)

        self.status_bar.addPermanentWidget(self.image_control_widget)
        self.status_bar.addPermanentWidget(self.video_control_widget)
        self.image_control_widget.hide()
        self.video_control_widget.hide()

    # ─────────────────────────────────────────────────────────
    def on_speed_changed(self, index):
        spd = self.cmb_speed.currentData()
        if spd is None:
            return
        self._current_speed = spd
        if self.multimedia_enabled:
            try:
                self.media_player.setPlaybackRate(spd)
            except Exception:
                pass
        self.status_bar.showMessage(f"⚡ Speed: {spd}×", 2000)

    def _step_speed(self, direction):
        idx = self.cmb_speed.currentIndex()
        new = max(0, min(len(PLAYBACK_SPEEDS) - 1, idx + direction))
        if new != idx:
            self.cmb_speed.setCurrentIndex(new)

    def reset_speed(self):
        self.cmb_speed.setCurrentIndex(PLAYBACK_SPEEDS.index(1.0))

    # ─────────────────────────────────────────────────────────
    def dragEnterEvent(self, e):
        if e.mimeData().hasUrls():
            e.acceptProposedAction()

    def dropEvent(self, e):
        for url in e.mimeData().urls():
            fp = url.toLocalFile()
            if fp.lower().endswith(MEDIA_EXTENSIONS):
                self.load_media(fp)
                break

    def open_file_dialog(self):
        fmt = " ".join(f"*{x}" for x in MEDIA_EXTENSIONS)
        fp, _ = QFileDialog.getOpenFileName(
            self, "Open Media File", "",
            f"Media Files ({fmt});;All Files (*)")
        if fp:
            self.load_media(fp)

    def load_media(self, filepath):
        try:
            if self.multimedia_enabled:
                self.media_player.stop()
        except Exception:
            pass

        self.current_filepath = os.path.abspath(filepath)
        directory = os.path.dirname(self.current_filepath)

        try:
            self.media_list = sorted([
                os.path.abspath(os.path.join(directory, f))
                for f in os.listdir(directory)
                if f.lower().endswith(MEDIA_EXTENSIONS)])
        except Exception:
            self.media_list = [self.current_filepath]

        self.btn_prev.show()
        self.btn_next.show()
        self._reposition_nav_buttons()
        self._set_gallery_btn_checked(False)

        # أضف مجلد الصورة للمعرض تلقائيًا إذا لم يكن مُراقَبًا
        self.gallery_view.add_watch_folder(directory)

        if self.central_stack.currentIndex() == 3:
            if not self.setup_compare_mode():
                self.show_image_mode()
        else:
            if self.current_filepath.lower().endswith(VIDEO_EXTENSIONS):
                self.show_video_mode()
            else:
                self.show_image_mode()

    # ─────────────────────────────────────────────────────────
    def show_image_mode(self):
        self.central_stack.setCurrentIndex(1)
        self.video_control_widget.hide()
        self.image_control_widget.show()
        self.compare_act.setText("⚖️ Compare Split")
        self.rotation_angle = 0
        if not self._apply_fit_to_screen():
            self._pending_fit = True
            QTimer.singleShot(50, self._delayed_fit)

    def _delayed_fit(self):
        if self._pending_fit:
            self._pending_fit = False
            self._apply_fit_to_screen()

    def _apply_fit_to_screen(self) -> bool:
        if not self.current_filepath:
            return False
        try:
            pm = QPixmap(self.current_filepath)
            if pm.isNull() or pm.width() <= 0:
                return False
            vw = self.scroll_area.viewport().width()
            vh = self.scroll_area.viewport().height()
            if vw < 50 or vh < 50:
                return False
            self.zoom_factor = max(ZOOM_MIN, min(ZOOM_MAX,
                                                  min(vw / pm.width(),
                                                      vh / pm.height()) * 0.97))
            self.display_image()
            return True
        except Exception:
            return False

    def show_video_mode(self):
        if not self.multimedia_enabled:
            QMessageBox.warning(self, "Codec Warning",
                                "Video playback unavailable.")
            return
        self.central_stack.setCurrentIndex(2)
        self.image_control_widget.hide()
        self.video_control_widget.show()
        self.compare_act.setText("⚖️ Compare Split")
        self.reset_speed()
        try:
            self.media_player.setSource(
                QUrl.fromLocalFile(self.current_filepath))
            self.media_player.play()
        except Exception as e:
            self.status_bar.showMessage(f"Codec error: {e}")
        self.setWindowTitle(
            f"OmniView – {os.path.basename(self.current_filepath)}")
        self.status_bar.showMessage(
            "Video | Space=Play | ←→=Seek | ↑↓=Vol | []=Speed | Del=Delete")

    def display_image(self, update_slider=True):
        if not self.current_filepath:
            return
        pm = QPixmap(self.current_filepath)
        if pm.isNull():
            return
        if self.rotation_angle:
            pm = pm.transformed(
                QTransform().rotate(self.rotation_angle),
                Qt.TransformationMode.SmoothTransformation)
        w = max(1, int(pm.width()  * self.zoom_factor))
        h = max(1, int(pm.height() * self.zoom_factor))
        scaled = pm.scaled(w, h,
                            Qt.AspectRatioMode.KeepAspectRatio,
                            Qt.TransformationMode.SmoothTransformation)
        self.image_label.setPixmap(scaled)
        self.image_label.setFixedSize(scaled.size())
        if update_slider:
            self.zoom_slider.blockSignals(True)
            self.zoom_slider.setValue(
                max(5, min(1000, int(self.zoom_factor * 100))))
            self.zoom_slider.blockSignals(False)
        self.zoom_label.setText(f"{int(self.zoom_factor * 100)}%")
        self.setWindowTitle(
            f"OmniView – {os.path.basename(self.current_filepath)}")
        self.status_bar.showMessage(
            "Image | Scroll=Zoom | ←→=Navigate | Ctrl+P=Print | Del=Delete")

    def on_slider_zoom_changed(self, value):
        self.zoom_factor = value / 100.0
        self.display_image(update_slider=False)

    def open_print_dialog(self):
        if not self.current_filepath:
            QMessageBox.information(self, "No Image", "Open an image first.")
            return
        if self.current_filepath.lower().endswith(VIDEO_EXTENSIONS):
            QMessageBox.information(self, "Print", "Images only.")
            return
        pm = QPixmap(self.current_filepath)
        if pm.isNull():
            return
        if self.rotation_angle:
            pm = pm.transformed(
                QTransform().rotate(self.rotation_angle),
                Qt.TransformationMode.SmoothTransformation)
        PrintDialog(pm, os.path.basename(self.current_filepath), self).exec()

    def delete_current_file(self):
        if not self.current_filepath:
            QMessageBox.information(self, "No File", "Open a file first.")
            return
        filepath = self.current_filepath
        filename = os.path.basename(filepath)
        confirm  = QMessageBox(self)
        confirm.setWindowTitle("🗑️  Confirm Delete")
        confirm.setIcon(QMessageBox.Icon.Warning)
        confirm.setText("<b>Move this file to Recycle Bin?</b>")
        confirm.setInformativeText(
            f"📄 <b>{filename}</b><br><br>"
            f"<span style='color:#94a3b8;font-size:11px;'>"
            f"Path: {filepath}<br>"
            f"File can be restored from Recycle Bin.</span>")
        confirm.setStandardButtons(
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
        confirm.setDefaultButton(QMessageBox.StandardButton.No)
        confirm.setStyleSheet(
            "QMessageBox{background-color:#0f0f12;color:#f1f5f9;"
            "font-family:'Segoe UI',Arial;}"
            "QMessageBox QLabel{color:#f1f5f9;font-size:13px;}"
            "QPushButton{background-color:#1e1e24;color:#f1f5f9;"
            "border:1px solid #2d2d34;border-radius:6px;"
            "padding:6px 18px;font-size:12px;min-width:80px;}"
            "QPushButton:hover{background-color:#2d2d34;border-color:#3b82f6;}"
            'QPushButton[text="&Yes"]{background-color:#7f1d1d;'
            'border-color:#ef4444;color:#fecaca;}'
            'QPushButton[text="&Yes"]:hover{background-color:#991b1b;'
            'border-color:#f87171;color:#fff;}')
        confirm.button(QMessageBox.StandardButton.Yes).setText("🗑️  Delete")
        confirm.button(QMessageBox.StandardButton.No).setText("✖  Cancel")
        if confirm.exec() != QMessageBox.StandardButton.Yes:
            return

        try:
            if self.multimedia_enabled:
                self.media_player.stop()
                self.media_player.setSource(QUrl())
        except Exception:
            pass

        next_file = None
        try:
            idx = self.media_list.index(filepath)
            next_file = (self.media_list[idx + 1]
                         if idx < len(self.media_list) - 1
                         else self.media_list[idx - 1] if idx > 0
                         else None)
        except (ValueError, IndexError):
            pass

        try:
            send2trash.send2trash(filepath)
        except Exception as e:
            QMessageBox.critical(self, "Delete Error",
                                 f"Could not delete:\n{e}")
            return

        self.media_list = [f for f in self.media_list if f != filepath]
        self.current_filepath = None
        self.status_bar.showMessage(
            f"🗑️  Deleted: {filename} → Recycle Bin", 5000)

        if next_file and os.path.isfile(next_file):
            self.load_media(next_file)
        else:
            self.image_label.clear()
            self.image_control_widget.hide()
            self.video_control_widget.hide()
            self.btn_prev.hide()
            self.btn_next.hide()
            self.central_stack.setCurrentIndex(0)
            self.setWindowTitle(
                "OmniView Platform – Eng. Mohamed Shaheed Al-Aajibi")

    # ─────────────────────────────────────────────────────────
    def _zoom_at_mouse(self, delta, pos):
        old = self.zoom_factor
        new = max(ZOOM_MIN, min(ZOOM_MAX, old + delta))
        if new == old:
            return
        r  = new / old
        hb = self.scroll_area.horizontalScrollBar()
        vb = self.scroll_area.verticalScrollBar()
        cx = hb.value() + pos.x()
        cy = vb.value() + pos.y()
        self.zoom_factor = new
        self.display_image()
        hb.setValue(int(cx * r) - pos.x())
        vb.setValue(int(cy * r) - pos.y())
        self.status_bar.showMessage(
            f"Zoom: {int(self.zoom_factor * 100)}%", 1200)

    def eventFilter(self, source, event):
        if (source == self.scroll_area.viewport()
                and self.central_stack.currentIndex() == 1):
            if event.type() == QEvent.Type.Wheel:
                d = event.angleDelta().y()
                if (QApplication.keyboardModifiers()
                        == Qt.KeyboardModifier.ControlModifier):
                    if d > 0: self.show_previous_media()
                    else:     self.show_next_media()
                else:
                    mp = event.position().toPoint()
                    self._zoom_at_mouse(
                        +ZOOM_STEP_WHEEL if d > 0 else -ZOOM_STEP_WHEEL, mp)
                return True
            elif event.type() == QEvent.Type.MouseButtonPress:
                if event.button() == Qt.MouseButton.LeftButton:
                    self.drag_position = event.pos()
                    self.scroll_area.viewport().setCursor(
                        Qt.CursorShape.ClosedHandCursor)
                    return True
            elif event.type() == QEvent.Type.MouseButtonRelease:
                if event.button() == Qt.MouseButton.LeftButton:
                    self.drag_position = None
                    self.scroll_area.viewport().setCursor(
                        Qt.CursorShape.ArrowCursor)
                    return True
            elif event.type() == QEvent.Type.MouseMove:
                if self.drag_position is not None:
                    d = event.pos() - self.drag_position
                    self.drag_position = event.pos()
                    self.scroll_area.horizontalScrollBar().setValue(
                        self.scroll_area.horizontalScrollBar().value() - d.x())
                    self.scroll_area.verticalScrollBar().setValue(
                        self.scroll_area.verticalScrollBar().value() - d.y())
                    return True
        return super().eventFilter(source, event)

    # ─────────────────────────────────────────────────────────
    def zoom_in(self):
        if self.central_stack.currentIndex() == 1:
            self.zoom_factor = min(ZOOM_MAX, self.zoom_factor + ZOOM_STEP_WHEEL)
            self.display_image()

    def zoom_out(self):
        if self.central_stack.currentIndex() == 1:
            self.zoom_factor = max(ZOOM_MIN, self.zoom_factor - ZOOM_STEP_WHEEL)
            self.display_image()

    def rotate_right(self):
        if self.central_stack.currentIndex() == 1:
            self.rotation_angle = (self.rotation_angle + 90) % 360
            self.display_image()

    def fit_to_screen(self):
        if self.central_stack.currentIndex() == 1:
            self._apply_fit_to_screen()

    def toggle_compare_mode(self):
        if self.central_stack.currentIndex() == 3:
            self.show_image_mode()
        else:
            if self.central_stack.currentIndex() != 1:
                self.status_bar.showMessage("Compare: images only.")
                return
            if not self.current_filepath:
                return
            if self.setup_compare_mode():
                self.central_stack.setCurrentIndex(3)
                self.compare_act.setText("❌ Exit Compare")
                self.image_control_widget.hide()
                self.video_control_widget.hide()

    def setup_compare_mode(self):
        if not self.current_filepath or len(self.media_list) < 2:
            self.status_bar.showMessage("Need ≥2 images to compare.")
            return False
        try:
            idx = self.media_list.index(self.current_filepath)
        except ValueError:
            return False
        try:
            bp = self.media_list[0 if idx == 0 else idx - 1]
            ap = self.media_list[1 if idx == 0 else idx]
            if (bp.lower().endswith(VIDEO_EXTENSIONS)
                    or ap.lower().endswith(VIDEO_EXTENSIONS)):
                self.status_bar.showMessage("Videos cannot be compared.")
                return False
            pb, pa = QPixmap(bp), QPixmap(ap)
            if pb.isNull() or pa.isNull():
                return False
            self.compare_widget.set_pixmaps(
                pb, pa, os.path.basename(bp), os.path.basename(ap))
            return True
        except Exception as e:
            self.status_bar.showMessage(f"Compare error: {e}")
            return False

    def show_previous_media(self):
        if not self.current_filepath or not self.media_list:
            return
        try:
            idx = self.media_list.index(self.current_filepath)
            if idx > 0:
                np_ = self.media_list[idx - 1]
                if (self.central_stack.currentIndex() == 3
                        and np_.lower().endswith(VIDEO_EXTENSIONS)):
                    return
                self.load_media(np_)
        except ValueError:
            pass

    def show_next_media(self):
        if not self.current_filepath or not self.media_list:
            return
        try:
            idx = self.media_list.index(self.current_filepath)
            if idx < len(self.media_list) - 1:
                np_ = self.media_list[idx + 1]
                if (self.central_stack.currentIndex() == 3
                        and np_.lower().endswith(VIDEO_EXTENSIONS)):
                    return
                self.load_media(np_)
        except ValueError:
            pass

    # ─────────────────────────────────────────────────────────
    def toggle_play_pause(self):
        if not self.multimedia_enabled:
            return
        try:
            if (self.media_player.playbackState()
                    == QMediaPlayer.PlaybackState.PlayingState):
                self.media_player.pause()
            else:
                self.media_player.play()
        except Exception:
            pass

    def stop_video(self):
        if not self.multimedia_enabled:
            return
        try:
            self.media_player.stop()
        except Exception:
            pass

    def toggle_loop(self, checked):
        self.is_looping = checked

    def set_video_position(self, pos):
        if self.multimedia_enabled:
            try:
                self.media_player.setPosition(pos)
            except Exception:
                pass

    def on_video_position_changed(self, pos):
        self.timeline_slider.blockSignals(True)
        self.timeline_slider.setValue(pos)
        self.timeline_slider.blockSignals(False)
        try:
            self.update_time_label(pos, self.media_player.duration())
        except Exception:
            pass

    def on_video_duration_changed(self, dur):
        self.timeline_slider.setRange(0, dur)
        try:
            self.update_time_label(self.media_player.position(), dur)
        except Exception:
            pass

    def on_media_status_changed(self, status):
        if status == QMediaPlayer.MediaStatus.EndOfMedia:
            if self.is_looping and self.multimedia_enabled:
                try:
                    self.media_player.setPosition(0)
                    self.media_player.play()
                except Exception:
                    pass

    def on_playback_state_changed(self, state):
        self.btn_play_pause.setText(
            "⏸️" if state == QMediaPlayer.PlaybackState.PlayingState else "▶️")

    def update_time_label(self, pos, dur):
        self.time_label.setText(f"{self.fmt(pos)} / {self.fmt(dur)}")

    def fmt(self, ms):
        s = (ms // 1000)    % 60
        m = (ms // 60000)   % 60
        h = (ms // 3600000) % 24
        return f"{h:02d}:{m:02d}:{s:02d}" if h else f"{m:02d}:{s:02d}"

    def on_volume_changed(self, v):
        if not self.multimedia_enabled:
            return
        try:
            self.audio_output.setVolume(v / 100)
            self.btn_volume.setText(
                "🔇" if v == 0 else "🔈" if v < 40 else "🔊")
        except Exception:
            pass

    def toggle_mute(self):
        if not self.multimedia_enabled:
            return
        try:
            m = self.audio_output.isMuted()
            self.audio_output.setMuted(not m)
            self.btn_volume.setText(
                ("🔊" if self.volume_slider.value() >= 40 else "🔈")
                if m else "🔇")
        except Exception:
            pass

    # ─────────────────────────────────────────────────────────
    def keyPressEvent(self, event):
        key = event.key()
        idx = self.central_stack.currentIndex()

        if idx == 2:   # وضع الفيديو
            if key == Qt.Key.Key_Space:
                self.toggle_play_pause(); event.accept(); return
            elif key == Qt.Key.Key_Left:
                if self.multimedia_enabled:
                    try:
                        self.media_player.setPosition(
                            max(0, self.media_player.position() - 10000))
                    except Exception:
                        pass
                event.accept(); return
            elif key == Qt.Key.Key_Right:
                if self.multimedia_enabled:
                    try:
                        self.media_player.setPosition(
                            min(self.media_player.duration(),
                                self.media_player.position() + 10000))
                    except Exception:
                        pass
                event.accept(); return
            elif key == Qt.Key.Key_Up:
                v = min(100, self.volume_slider.value() + 5)
                self.volume_slider.setValue(v)
                self.status_bar.showMessage(f"Volume: {v}%", 1500)
                event.accept(); return
            elif key == Qt.Key.Key_Down:
                v = max(0, self.volume_slider.value() - 5)
                self.volume_slider.setValue(v)
                self.status_bar.showMessage(f"Volume: {v}%", 1500)
                event.accept(); return
            elif key == Qt.Key.Key_BracketLeft:
                self._step_speed(-1); event.accept(); return
            elif key == Qt.Key.Key_BracketRight:
                self._step_speed(+1); event.accept(); return
            elif key == Qt.Key.Key_Backslash:
                self.reset_speed(); event.accept(); return
            elif key == Qt.Key.Key_PageUp:
                self.show_previous_media(); event.accept(); return
            elif key == Qt.Key.Key_PageDown:
                self.show_next_media(); event.accept(); return

        elif idx in (1, 3):   # وضع الصورة / المقارنة
            if key == Qt.Key.Key_Left:
                self.show_previous_media(); event.accept(); return
            elif key == Qt.Key.Key_Right:
                self.show_next_media(); event.accept(); return
            elif key == Qt.Key.Key_Up:
                self.zoom_in(); event.accept(); return
            elif key == Qt.Key.Key_Down:
                self.zoom_out(); event.accept(); return
            elif key == Qt.Key.Key_PageUp:
                self.show_previous_media(); event.accept(); return
            elif key == Qt.Key.Key_PageDown:
                self.show_next_media(); event.accept(); return

        elif idx == 4:   # المعرض
            if key == Qt.Key.Key_Escape:
                self.toggle_gallery(); event.accept(); return

        super().keyPressEvent(event)

    def closeEvent(self, event):
        try:
            if self.multimedia_enabled:
                self.media_player.stop()
        except Exception:
            pass
        # إيقاف تجمع الخيوط
        QThreadPool.globalInstance().waitForDone(1000)
        event.accept()

    def show_about(self):
        QMessageBox.about(
            self, "About OmniView",
            "<h3>OmniView Premium Platform v4.0.0</h3>"
            "<p>Professional Image &amp; Video Viewer</p><hr>"
            "<p><b>🖼️ v4.0 – Smart Gallery:</b></p><ul>"
            "<li>Auto-detects Pictures / Downloads / Desktop / Documents</li>"
            "<li>Organized by folders with real-time sync (QFileSystemWatcher)</li>"
            "<li>Async thumbnail loading (QThreadPool) — no UI freeze</li>"
            "<li>Collapsible folder sections · live search · folder management</li>"
            "<li>Opening any image auto-adds its folder to the gallery</li>"
            "<li>Press <b>G</b> to toggle · <b>Esc</b> to close gallery</li></ul><hr>"
            "<p><b>🔗 Windows Integration:</b> '🔗 Register' in toolbar</p>"
            "<p><b>⚡ Speed:</b> 0.25× – 4× | [ ] \\ keys</p>"
            "<p><b>🗑️ Delete:</b> Del → Recycle Bin</p>"
            "<p><b>🖨️ Print:</b> Ctrl+P → live preview</p>"
            "<p><b>Developer:</b> Eng. Mohamed Shaheed Al-Aajibi</p>"
            "<p>© 2026 All rights reserved</p>")


# ─────────────────────────────────────────────────────────────
if __name__ == "__main__":
    app = QApplication(sys.argv)
    f   = sys.argv[1] if len(sys.argv) > 1 else None
    w   = ProfessionalMediaPlatform(f)
    w.show()
    sys.exit(app.exec())