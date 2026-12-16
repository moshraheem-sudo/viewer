import sys
import os
import winreg  # مدمج في Python على Windows
import send2trash
from PyQt6.QtWidgets import (QApplication, QMainWindow, QLabel, QFileDialog,
                             QToolBar, QStatusBar, QMessageBox, QScrollArea,
                             QPushButton, QSlider, QHBoxLayout, QVBoxLayout,
                             QWidget, QStackedWidget, QDialog, QComboBox,
                             QSpinBox, QGroupBox, QFormLayout, QDialogButtonBox,
                             QSizePolicy, QFrame)
from PyQt6.QtGui import (QPixmap, QTransform, QKeySequence, QAction,
                         QDragEnterEvent, QDropEvent, QPainter, QPen,
                         QColor, QFont, QPageSize, QPageLayout)
from PyQt6.QtCore import (Qt, QSize, QPoint, QEvent, QUrl, QRect,
                          QTimer, QMarginsF, QSizeF)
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

ZOOM_STEP_WHEEL = 0.12
ZOOM_MIN        = 0.05
ZOOM_MAX        = 10.0


# =============================================================
#  تسجيل / إلغاء تسجيل التطبيق في Windows Registry
# =============================================================
def register_with_windows(exe_path: str = None) -> tuple[bool, str]:
    """
    يُضيف 'Open with OmniView' في قائمة النقر الأيمن لجميع
    امتدادات الصور والفيديو المدعومة.
    يعمل فقط على Windows.
    يعيد (نجح, رسالة).
    """
    if sys.platform != "win32":
        return False, "Registry registration is Windows-only."

    if exe_path is None:
        # إذا شُغِّل كـ .py، نستخدم Python + المسار الحالي
        if getattr(sys, 'frozen', False):
            exe_path = sys.executable          # .exe مجمّع بـ PyInstaller
        else:
            script   = os.path.abspath(sys.argv[0])
            python   = sys.executable
            exe_path = f'"{python}" "{script}"'

    try:
        app_key_name = r"OmniViewPlatform\shell\open\command"
        cmd          = f'{exe_path} "%1"'

        # 1. تسجيل أمر الفتح الرئيسي
        with winreg.CreateKey(winreg.HKEY_CLASSES_ROOT,
                              "OmniViewPlatform") as k:
            winreg.SetValue(k, "", winreg.REG_SZ,
                            "OmniView Media Platform")

        with winreg.CreateKey(winreg.HKEY_CLASSES_ROOT,
                              app_key_name) as k:
            winreg.SetValue(k, "", winreg.REG_SZ, cmd)

        # 2. ربط كل امتداد بـ OmniView في قائمة "Open with"
        all_ext = IMAGE_EXTENSIONS + VIDEO_EXTENSIONS
        for ext in all_ext:
            key_path = (rf"SOFTWARE\Classes\SystemFileAssociations"
                        rf"\{ext}\OpenWithProgids")
            try:
                with winreg.CreateKey(winreg.HKEY_CURRENT_USER,
                                      key_path) as k:
                    winreg.SetValueEx(k, "OmniViewPlatform",
                                      0, winreg.REG_SZ, "")
            except Exception:
                pass

        return True, "✅ OmniView registered successfully!\nRight-click any image/video → 'Open with' → OmniView."
    except PermissionError:
        return False, (
            "❌ Permission denied.\n\n"
            "Please run the application as Administrator:\n"
            "Right-click the script → 'Run as administrator'\n"
            "then register again.")
    except Exception as e:
        return False, f"❌ Registration failed:\n{str(e)}"


def unregister_from_windows() -> tuple[bool, str]:
    """يحذف تسجيل OmniView من Registry"""
    if sys.platform != "win32":
        return False, "Windows only."
    try:
        # حذف المفاتيح الفرعية أولاً
        for sub in [r"shell\open\command", r"shell\open",
                    r"shell", ""]:
            try:
                key = rf"OmniViewPlatform\{sub}".rstrip("\\")
                winreg.DeleteKey(winreg.HKEY_CLASSES_ROOT, key)
            except Exception:
                pass

        # حذف روابط الامتدادات
        for ext in MEDIA_EXTENSIONS:
            key_path = (rf"SOFTWARE\Classes\SystemFileAssociations"
                        rf"\{ext}\OpenWithProgids")
            try:
                with winreg.OpenKey(winreg.HKEY_CURRENT_USER,
                                    key_path,
                                    0, winreg.KEY_SET_VALUE) as k:
                    winreg.DeleteValue(k, "OmniViewPlatform")
            except Exception:
                pass

        return True, "✅ OmniView unregistered from Windows."
    except Exception as e:
        return False, f"❌ Unregister failed:\n{str(e)}"


# =============================================================
#  نافذة الطباعة
# =============================================================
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
        ml=QHBoxLayout(self); ml.setContentsMargins(16,16,16,16); ml.setSpacing(16)
        lp=QWidget(); lp.setFixedWidth(280)
        ll=QVBoxLayout(lp); ll.setContentsMargins(0,0,0,0); ll.setSpacing(12)

        g1=QGroupBox("🖨️  Printer"); f1=QFormLayout(g1); f1.setSpacing(8)
        self.cmb_printer=QComboBox()
        self.cmb_printer.currentIndexChanged.connect(self._update_preview)
        f1.addRow("Printer:",self.cmb_printer); ll.addWidget(g1)

        g2=QGroupBox("📄  Paper"); f2=QFormLayout(g2); f2.setSpacing(8)
        self.cmb_paper=QComboBox()
        for n in self.PAGE_SIZES: self.cmb_paper.addItem(n)
        self.cmb_paper.setCurrentText("A4  (210 × 297 mm)")
        self.cmb_paper.currentIndexChanged.connect(self._update_preview)
        self.cmb_orient=QComboBox()
        self.cmb_orient.addItems(["Portrait  ↕","Landscape  ↔"])
        self.cmb_orient.currentIndexChanged.connect(self._update_preview)
        f2.addRow("Size:",self.cmb_paper); f2.addRow("Orientation:",self.cmb_orient)
        ll.addWidget(g2)

        g3=QGroupBox("⚙️  Options"); f3=QFormLayout(g3); f3.setSpacing(8)
        self.spn_copies=QSpinBox(); self.spn_copies.setRange(1,99); self.spn_copies.setValue(1)
        self.spn_margin=QSpinBox(); self.spn_margin.setRange(0,50)
        self.spn_margin.setValue(10); self.spn_margin.setSuffix(" mm")
        self.spn_margin.valueChanged.connect(self._update_preview)
        self.cmb_fit=QComboBox()
        self.cmb_fit.addItems(["Fit to Page (keep ratio)","Fill Page (may crop)",
                               "Original Size (100%)","Center on Page"])
        self.cmb_fit.currentIndexChanged.connect(self._update_preview)
        f3.addRow("Copies:",self.spn_copies); f3.addRow("Margins:",self.spn_margin)
        f3.addRow("Fit mode:",self.cmb_fit); ll.addWidget(g3)

        g4=QGroupBox("ℹ️  Image Info"); v4=QVBoxLayout(g4)
        self.lbl_info=QLabel(); self.lbl_info.setWordWrap(True)
        self.lbl_info.setStyleSheet("color:#94a3b8;font-size:11px;")
        w,h=self.source_pixmap.width(),self.source_pixmap.height()
        self.lbl_info.setText(f"File: {self.filename}\nSize: {w}×{h} px\n"
                              f"Est.: {w/96:.1f}″×{h/96:.1f}″ @96dpi")
        v4.addWidget(self.lbl_info); ll.addWidget(g4); ll.addStretch()

        bp=QPushButton("🖨️  Print Now"); bp.setObjectName("printBtn"); bp.clicked.connect(self._do_print)
        bc=QPushButton("✖  Cancel"); bc.clicked.connect(self.reject)
        bl2=QVBoxLayout(); bl2.addWidget(bp); bl2.addWidget(bc); ll.addLayout(bl2)

        rp=QWidget(); rl=QVBoxLayout(rp); rl.setContentsMargins(0,0,0,0); rl.setSpacing(8)
        pt=QLabel("📋  Print Preview")
        pt.setStyleSheet("color:#60a5fa;font-size:14px;font-weight:bold;")
        pt.setAlignment(Qt.AlignmentFlag.AlignCenter); rl.addWidget(pt)

        self.preview_frame=QFrame(); self.preview_frame.setObjectName("previewFrame")
        self.preview_frame.setMinimumSize(500,500)
        self.preview_frame.setSizePolicy(QSizePolicy.Policy.Expanding,QSizePolicy.Policy.Expanding)
        self.preview_frame.setStyleSheet("background-color:#4b5563;border-radius:6px;")
        fl=QVBoxLayout(self.preview_frame); fl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.preview_paper=QLabel()
        self.preview_paper.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.preview_paper.setStyleSheet("background-color:#ffffff;border-radius:2px;")
        fl.addWidget(self.preview_paper,alignment=Qt.AlignmentFlag.AlignCenter)
        rl.addWidget(self.preview_frame)
        self.lbl_preview_info=QLabel("Ready")
        self.lbl_preview_info.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lbl_preview_info.setStyleSheet("color:#64748b;font-size:11px;")
        rl.addWidget(self.lbl_preview_info)
        ml.addWidget(lp); ml.addWidget(rp,stretch=1)

    def _populate_printers(self):
        from PyQt6.QtPrintSupport import QPrinterInfo
        printers=QPrinterInfo.availablePrinters(); default=QPrinterInfo.defaultPrinter()
        if not printers: self.cmb_printer.addItem("⚠️  No printers found")
        else:
            dn=default.printerName() if default else ""
            for p in printers:
                name=p.printerName()
                disp=f"🖨️  {name}"+("  ✓ (Default)" if name==dn else "")
                self.cmb_printer.addItem(disp,userData=name)
            for i in range(self.cmb_printer.count()):
                if "Default" in self.cmb_printer.itemText(i):
                    self.cmb_printer.setCurrentIndex(i); break

    def _get_page_size_mm(self):
        sid=self.PAGE_SIZES[self.cmb_paper.currentText()]
        r=QPageSize(sid).rect(QPageSize.Unit.Millimeter); w,h=r.width(),r.height()
        if "Landscape" in self.cmb_orient.currentText(): w,h=h,w
        return w,h

    def _update_preview(self):
        if self.source_pixmap.isNull(): return
        mm=self.spn_margin.value(); wmm,hmm=self._get_page_size_mm()
        fw=max(200,self.preview_frame.width()-40); fh=max(200,self.preview_frame.height()-40)
        asp=wmm/hmm
        if fw/fh>asp: ph=min(fh,520); pw=int(ph*asp)
        else:         pw=min(fw,400); ph=int(pw/asp)
        pw,ph=max(pw,100),max(ph,100)
        mr=mm/min(wmm,hmm); mw=int(pw*mr); mh=int(ph*mr)
        paw=max(10,pw-2*mw); pah=max(10,ph-2*mh)
        paper=QPixmap(pw,ph); paper.fill(QColor("#ffffff"))
        p=QPainter(paper); p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        if mm>0: p.setPen(QPen(QColor("#e2e8f0"),1,Qt.PenStyle.DashLine)); p.drawRect(mw,mh,paw,pah)
        fit=self.cmb_fit.currentIndex(); iw=self.source_pixmap.width(); ih=self.source_pixmap.height()
        if fit==0:   s=min(paw/iw,pah/ih); dw,dh=int(iw*s),int(ih*s); x=mw+(paw-dw)//2; y=mh+(pah-dh)//2
        elif fit==1: s=max(paw/iw,pah/ih); dw,dh=int(iw*s),int(ih*s); x=mw+(paw-dw)//2; y=mh+(pah-dh)//2
        elif fit==2: ppm=pw/wmm; dw,dh=int(iw*ppm*25.4/96),int(ih*ppm*25.4/96); x,y=mw,mh
        else:        s=min(paw/iw,pah/ih)*.7; dw,dh=int(iw*s),int(ih*s); x=(pw-dw)//2; y=(ph-dh)//2
        dw,dh=max(1,dw),max(1,dh)
        si=self.source_pixmap.scaled(dw,dh,Qt.AspectRatioMode.IgnoreAspectRatio,Qt.TransformationMode.SmoothTransformation)
        p.drawPixmap(QRect(x,y,dw,dh),si)
        p.setPen(QPen(QColor("#94a3b8"),1)); p.setBrush(Qt.BrushStyle.NoBrush); p.drawRect(0,0,pw-1,ph-1); p.end()
        self.preview_paper.setPixmap(paper); self.preview_paper.setFixedSize(pw,ph)
        self.lbl_preview_info.setText(f"Paper:{wmm:.0f}×{hmm:.0f}mm | Margin:{mm}mm | {dw}×{dh}px")

    def resizeEvent(self,event):
        super().resizeEvent(event); QTimer.singleShot(30,self._update_preview)

    def _do_print(self):
        pn=self.cmb_printer.currentData()
        if not pn: QMessageBox.warning(self,"No Printer","Select a printer."); return
        try:
            pr=QPrinter(QPrinter.PrinterMode.HighResolution); pr.setPrinterName(pn)
            pr.setDocName(self.filename); pr.setCopyCount(self.spn_copies.value())
            sid=self.PAGE_SIZES[self.cmb_paper.currentText()]
            ori=(QPageLayout.Orientation.Landscape if "Landscape" in self.cmb_orient.currentText()
                 else QPageLayout.Orientation.Portrait)
            mg=float(self.spn_margin.value())
            pr.setPageLayout(QPageLayout(QPageSize(sid),ori,QMarginsF(mg,mg,mg,mg),QPageLayout.Unit.Millimeter))
            pa=QPainter()
            if not pa.begin(pr): QMessageBox.critical(self,"Error","Cannot start print."); return
            try:
                pa.setRenderHint(QPainter.RenderHint.Antialiasing)
                pa.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
                rect=pr.pageRect(QPrinter.Unit.DevicePixel)
                iw=self.source_pixmap.width(); ih=self.source_pixmap.height()
                fit=self.cmb_fit.currentIndex()
                if fit==0:   s=min(rect.width()/iw,rect.height()/ih); dw,dh=int(iw*s),int(ih*s); ox,oy=int((rect.width()-dw)/2),int((rect.height()-dh)/2)
                elif fit==1: s=max(rect.width()/iw,rect.height()/ih); dw,dh=int(iw*s),int(ih*s); ox,oy=int((rect.width()-dw)/2),int((rect.height()-dh)/2)
                elif fit==2: dpi=pr.resolution(); dw,dh=int(iw*dpi/96),int(ih*dpi/96); ox,oy=0,0
                else:        s=min(rect.width()/iw,rect.height()/ih)*.7; dw,dh=int(iw*s),int(ih*s); ox,oy=int((rect.width()-dw)/2),int((rect.height()-dh)/2)
                dw,dh=max(1,dw),max(1,dh)
                pa.drawPixmap(QRect(int(rect.x())+ox,int(rect.y())+oy,dw,dh),self.source_pixmap)
            finally: pa.end()
            QMessageBox.information(self,"✅ Sent",f"Sent to: {pn}\nCopies: {self.spn_copies.value()}")
            self.accept()
        except Exception as e: QMessageBox.critical(self,"Print Error",f"Failed:\n{e}")


# =============================================================
#  واجهة المقارنة
# =============================================================
class SplitCompareWidget(QWidget):
    def __init__(self,parent=None):
        super().__init__(parent)
        self.pixmap_before=QPixmap(); self.pixmap_after=QPixmap()
        self.split_ratio=0.5; self.label_before_text="Original"; self.label_after_text="Modified"
        self.setMouseTracking(True); self.setCursor(Qt.CursorShape.SplitHCursor)
        self.setToolTip("💡 Move mouse left/right to slide. Press C to exit.")

    def set_pixmaps(self,pb,pa,nb="",na=""):
        self.pixmap_before,self.pixmap_after=pb,pa
        self.label_before_text,self.label_after_text=nb,na; self.update()

    def mouseMoveEvent(self,event):
        if self.width()>0:
            self.split_ratio=max(0.0,min(1.0,event.position().x()/self.width())); self.update()

    def paintEvent(self,event):
        try:
            rect=self.rect()
            if rect.isEmpty() or self.pixmap_before.isNull() or self.pixmap_after.isNull(): return
            size=self.pixmap_before.size(); size.scale(rect.size(),Qt.AspectRatioMode.KeepAspectRatio)
            if size.width()<=0 or size.height()<=0: return
            painter=QPainter()
            if not painter.begin(self): return
            try:
                painter.setRenderHint(QPainter.RenderHint.Antialiasing)
                painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
                tx=rect.x()+(rect.width()-size.width())//2; ty=rect.y()+(rect.height()-size.height())//2
                tr=QRect(tx,ty,size.width(),size.height())
                sb=self.pixmap_before.scaled(size,Qt.AspectRatioMode.KeepAspectRatio,Qt.TransformationMode.SmoothTransformation)
                sa=self.pixmap_after.scaled(size,Qt.AspectRatioMode.KeepAspectRatio,Qt.TransformationMode.SmoothTransformation)
                sx=tr.left()+int(tr.width()*self.split_ratio)
                painter.drawPixmap(tr.topLeft(),sb)
                painter.save(); cr=QRect(rect.x(),rect.y(),rect.width(),rect.height()); cr.setLeft(sx)
                painter.setClipRect(cr); painter.drawPixmap(tr.topLeft(),sa); painter.restore()
                painter.setPen(QPen(QColor("#3b82f6"),3)); painter.drawLine(sx,tr.top(),sx,tr.bottom())
                painter.setBrush(QColor("#3b82f6")); painter.drawEllipse(QPoint(sx,tr.center().y()),10,10)
                painter.setBrush(QColor("#ffffff")); painter.drawEllipse(QPoint(sx,tr.center().y()),4,4)
                font=QFont("Segoe UI",10,QFont.Weight.Bold); painter.setFont(font)
                painter.setPen(QColor(255,255,255,180))
                painter.drawText(tr.left()+15,tr.top()+30,f"◀ {self.label_before_text}")
                painter.setPen(QColor(96,165,250,180))
                tw=painter.fontMetrics().horizontalAdvance(f"{self.label_after_text} ▶")
                painter.drawText(tr.right()-tw-15,tr.top()+30,f"{self.label_after_text} ▶")
            finally: painter.end()
        except Exception as e: print(f"Compare Error: {e}")


# =============================================================
#  التطبيق الرئيسي
# =============================================================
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

    # =========================================================
    def init_ui(self):
        self.setWindowTitle("OmniView Platform – Eng. Mohamed Shaheed Al-Aajibi")
        self.resize(1150, 780)
        self.setStyleSheet("""
            QMainWindow{background-color:#0b0b0d;}
            QToolBar{background-color:#121215;border-bottom:1px solid #1e1e24;spacing:10px;padding:5px;}
            QToolBar QToolButton{color:#f1f5f9;background-color:#1e1e24;border:1px solid #2d2d34;
                border-radius:8px;padding:6px 12px;font-family:'Segoe UI',Arial;font-size:13px;}
            QToolBar QToolButton:hover{background-color:#2d2d34;border-color:#3b82f6;color:#60a5fa;}
            QToolBar QToolButton#deleteBtn{color:#fca5a5;background-color:#2d1515;
                border:1px solid #7f1d1d;border-radius:8px;}
            QToolBar QToolButton#deleteBtn:hover{background-color:#7f1d1d;border-color:#ef4444;color:#ffffff;}
            QToolBar QToolButton#registerBtn{color:#86efac;background-color:#052e16;
                border:1px solid #166534;border-radius:8px;}
            QToolBar QToolButton#registerBtn:hover{background-color:#166534;
                border-color:#22c55e;color:#ffffff;}
            QScrollArea{border:none;background-color:#050506;}
            QStatusBar{background-color:#121215;color:#94a3b8;font-family:'Segoe UI';
                font-size:12px;border-top:1px solid #1e1e24;}
            QSlider::groove:horizontal{border:1px solid #2d2d34;height:6px;
                background:#1e1e24;border-radius:3px;}
            QSlider::sub-page:horizontal{background:#3b82f6;border-radius:3px;}
            QSlider::handle:horizontal{background:#fff;border:2px solid #3b82f6;
                width:14px;height:14px;margin:-4px 0;border-radius:7px;}
            QToolTip{background-color:#1a1a1e;color:#60a5fa;border:1px solid #3b82f6;
                border-radius:6px;padding:8px;font-size:12px;}
            QComboBox{background-color:#1e1e24;color:#f1f5f9;border:1px solid #2d2d34;
                border-radius:6px;padding:3px 8px;font-size:12px;}
            QComboBox:hover{border-color:#3b82f6;}
            QComboBox QAbstractItemView{background-color:#1a1a20;color:#f1f5f9;
                selection-background-color:#3b82f6;border:1px solid #3b82f6;}
        """)

        self.central_stack = QStackedWidget()
        self.setCentralWidget(self.central_stack)
        self.create_splash_screen()

        # عارض الصور (1)
        self.scroll_area=QScrollArea(); self.scroll_area.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.image_container=QWidget()
        lyt=QVBoxLayout(self.image_container); lyt.setAlignment(Qt.AlignmentFlag.AlignCenter); lyt.setContentsMargins(0,0,0,0)
        self.image_label=QLabel(); self.image_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.image_label.setScaledContents(False); lyt.addWidget(self.image_label)
        self.scroll_area.setWidget(self.image_container); self.scroll_area.setWidgetResizable(True)
        self.scroll_area.viewport().installEventFilter(self); self.central_stack.addWidget(self.scroll_area)

        # مشغل الفيديو (2)
        self.video_widget=QVideoWidget(); self.video_widget.setStyleSheet("background:#000;")
        if self.multimedia_enabled: self.media_player.setVideoOutput(self.video_widget)
        self.central_stack.addWidget(self.video_widget)

        # المقارنة (3)
        self.compare_widget=SplitCompareWidget(); self.central_stack.addWidget(self.compare_widget)

        self.central_stack.setCurrentIndex(0)
        self.create_navigation_overlays()
        self.create_actions()
        self.create_toolbar()
        self.create_bottom_dynamic_panels()

    def create_splash_screen(self):
        w=QWidget(); lyt=QVBoxLayout(w); lyt.setAlignment(Qt.AlignmentFlag.AlignCenter)
        t=QLabel("OmniView Premium Platform")
        t.setStyleSheet("color:#60a5fa;font-family:'Segoe UI';font-size:28px;font-weight:bold;")
        t.setAlignment(Qt.AlignmentFlag.AlignCenter)
        s=QLabel("Drag & Drop any Image or Video here\n– or click Open to explore –\n\n"
                 "💡 Tip: Click '🔗 Register' in toolbar to enable right-click → Open with OmniView")
        s.setStyleSheet("color:#64748b;font-family:'Segoe UI';font-size:15px;")
        s.setAlignment(Qt.AlignmentFlag.AlignCenter)
        d=QLabel("Designed & Built by Eng. Mohamed Shaheed Al-Aajibi")
        d.setStyleSheet("color:#3b82f6;font-family:'Segoe UI';font-size:13px;font-weight:500;margin-top:30px;")
        d.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lyt.addWidget(t); lyt.addSpacing(10); lyt.addWidget(s); lyt.addWidget(d)
        self.central_stack.addWidget(w)

    def create_navigation_overlays(self):
        sty="""QPushButton{background-color:rgba(18,18,21,180);color:#f8fafc;
            border:1px solid rgba(255,255,255,.10);border-radius:27px;font-size:24px;font-weight:bold;}
            QPushButton:hover{background-color:rgba(59,130,246,210);border-color:#60a5fa;color:#fff;}
            QPushButton:pressed{background-color:rgba(37,99,235,230);}"""
        self.btn_prev=QPushButton("❮",self); self.btn_prev.setFixedSize(58,58)
        self.btn_prev.setStyleSheet(sty); self.btn_prev.setToolTip("Previous (← / PageUp)")
        self.btn_prev.clicked.connect(self.show_previous_media); self.btn_prev.hide()
        self.btn_next=QPushButton("❯",self); self.btn_next.setFixedSize(58,58)
        self.btn_next.setStyleSheet(sty); self.btn_next.setToolTip("Next (→ / PageDown)")
        self.btn_next.clicked.connect(self.show_next_media); self.btn_next.hide()

    def _reposition_nav_buttons(self):
        p=20; y=(self.height()-self.btn_prev.height())//2
        self.btn_prev.move(p,y); self.btn_next.move(self.width()-self.btn_next.width()-p,y)
        self.btn_prev.raise_(); self.btn_next.raise_()

    def resizeEvent(self,event):
        super().resizeEvent(event)
        if self.central_stack.currentIndex()!=0: self._reposition_nav_buttons()
        if self._pending_fit and self.central_stack.currentIndex()==1:
            self._pending_fit=False; self._apply_fit_to_screen()

    # =========================================================
    def create_actions(self):
        self.open_act=QAction("📂 Open Media",self)
        self.open_act.setShortcut(QKeySequence.StandardKey.Open)
        self.open_act.triggered.connect(self.open_file_dialog)

        self.prev_act=QAction("◀ Prev",self)
        self.prev_act.setShortcuts([Qt.Key.Key_PageUp,Qt.Key.Key_A])
        self.prev_act.triggered.connect(self.show_previous_media)

        self.next_act=QAction("Next ▶",self)
        self.next_act.setShortcuts([Qt.Key.Key_PageDown,Qt.Key.Key_D])
        self.next_act.triggered.connect(self.show_next_media)

        self.zoom_in_act=QAction("➕ Zoom In",self)
        self.zoom_in_act.setShortcut(QKeySequence.StandardKey.ZoomIn)
        self.zoom_in_act.triggered.connect(self.zoom_in)

        self.zoom_out_act=QAction("➖ Zoom Out",self)
        self.zoom_out_act.setShortcut(QKeySequence.StandardKey.ZoomOut)
        self.zoom_out_act.triggered.connect(self.zoom_out)

        self.rot_right_act=QAction("⟳ Rotate",self)
        self.rot_right_act.triggered.connect(self.rotate_right)

        self.fit_act=QAction("🖥️ Fit Screen",self)
        self.fit_act.triggered.connect(self.fit_to_screen)

        self.compare_act=QAction("⚖️ Compare Split",self)
        self.compare_act.setShortcut(QKeySequence("C"))
        self.compare_act.triggered.connect(self.toggle_compare_mode)

        self.print_act=QAction("🖨️ Print / Preview",self)
        self.print_act.setShortcut(QKeySequence.StandardKey.Print)
        self.print_act.triggered.connect(self.open_print_dialog)

        self.delete_act=QAction("🗑️ Delete",self)
        self.delete_act.setShortcut(QKeySequence(Qt.Key.Key_Delete))
        self.delete_act.setToolTip("<b>Delete File (Del)</b><br>Moves to Recycle Bin.")
        self.delete_act.triggered.connect(self.delete_current_file)

        # ══ إجراء التسجيل في Windows ══
        self.register_act=QAction("🔗 Register",self)
        self.register_act.setToolTip(
            "<b>Register OmniView with Windows</b><br>"
            "Adds 'Open with OmniView' to right-click menu<br>"
            "for all supported image & video formats.<br>"
            "⚠️ May require Administrator rights.")
        self.register_act.triggered.connect(self.show_register_dialog)

        self.about_act=QAction("ℹ️ About",self)
        self.about_act.triggered.connect(self.show_about)

    def create_toolbar(self):
        tb=QToolBar("Toolbar"); tb.setMovable(False)
        tb.setIconSize(QSize(20,20)); self.addToolBar(tb)
        tb.addAction(self.open_act); tb.addSeparator()
        tb.addAction(self.prev_act); tb.addAction(self.next_act); tb.addSeparator()
        tb.addAction(self.zoom_in_act); tb.addAction(self.zoom_out_act)
        tb.addAction(self.fit_act); tb.addAction(self.rot_right_act)
        tb.addAction(self.compare_act); tb.addSeparator()
        tb.addAction(self.print_act); tb.addSeparator()
        tb.addAction(self.delete_act)
        tb.addSeparator()
        tb.addAction(self.register_act)   # ← زر التسجيل
        tb.addSeparator()
        tb.addAction(self.about_act)
        QTimer.singleShot(0, self._style_special_buttons)

    def _style_special_buttons(self):
        from PyQt6.QtWidgets import QToolButton
        for tb in self.findChildren(QToolBar):
            for btn in tb.findChildren(QToolButton):
                act = btn.defaultAction()
                if act == self.delete_act:
                    btn.setObjectName("deleteBtn")
                    btn.setStyleSheet("""
                        QToolButton#deleteBtn{color:#fca5a5;background-color:#2d1515;
                            border:1px solid #7f1d1d;border-radius:8px;
                            padding:6px 12px;font-family:'Segoe UI',Arial;font-size:13px;}
                        QToolButton#deleteBtn:hover{background-color:#7f1d1d;
                            border-color:#ef4444;color:#ffffff;}
                        QToolButton#deleteBtn:pressed{background-color:#991b1b;}""")
                elif act == self.register_act:
                    btn.setObjectName("registerBtn")
                    btn.setStyleSheet("""
                        QToolButton#registerBtn{color:#86efac;background-color:#052e16;
                            border:1px solid #166534;border-radius:8px;
                            padding:6px 12px;font-family:'Segoe UI',Arial;font-size:13px;}
                        QToolButton#registerBtn:hover{background-color:#166534;
                            border-color:#22c55e;color:#ffffff;}
                        QToolButton#registerBtn:pressed{background-color:#14532d;}""")

    # =========================================================
    #  🔗  نافذة التسجيل في Windows
    # =========================================================
    def show_register_dialog(self):
        """يعرض نافذة خيارات التسجيل وإلغاء التسجيل"""
        if sys.platform != "win32":
            QMessageBox.information(
                self, "Windows Only",
                "This feature registers OmniView in Windows Registry\n"
                "and is only available on Windows.")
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
        lyt.setContentsMargins(24,24,24,24); lyt.setSpacing(16)

        title = QLabel("🔗  Open with OmniView — Windows Integration")
        title.setStyleSheet("color:#60a5fa;font-size:15px;font-weight:bold;")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lyt.addWidget(title)

        info = QLabel(
            "Registering adds <b>'Open with OmniView'</b> to the right-click\n"
            "context menu for all supported image and video formats.\n\n"
            "✅ After registering:\n"
            "   Right-click any image/video → Open with → OmniView\n\n"
            "⚠️  Administrator rights may be required for full registration.\n"
            "   If it fails, right-click the app and choose 'Run as administrator'.")
        info.setStyleSheet("color:#94a3b8;font-size:12px;line-height:1.5;")
        info.setWordWrap(True)
        lyt.addWidget(info)

        # عرض المسار الحالي
        if getattr(sys,'frozen',False):
            current_path = sys.executable
        else:
            current_path = f'python "{os.path.abspath(sys.argv[0])}"'
        path_lbl = QLabel(f"📄 App path: {current_path}")
        path_lbl.setStyleSheet("color:#475569;font-size:10px;")
        path_lbl.setWordWrap(True)
        lyt.addWidget(path_lbl)

        lyt.addStretch()

        btn_row = QHBoxLayout(); btn_row.setSpacing(12)

        btn_reg = QPushButton("✅  Register Now"); btn_reg.setObjectName("regBtn")
        btn_unreg = QPushButton("🗑️  Unregister");  btn_unreg.setObjectName("unregBtn")
        btn_close = QPushButton("✖  Close")

        btn_reg.clicked.connect(lambda: self._do_register(dlg))
        btn_unreg.clicked.connect(lambda: self._do_unregister(dlg))
        btn_close.clicked.connect(dlg.reject)

        btn_row.addWidget(btn_reg)
        btn_row.addWidget(btn_unreg)
        btn_row.addStretch()
        btn_row.addWidget(btn_close)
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

    # =========================================================
    def create_bottom_dynamic_panels(self):
        self.status_bar=QStatusBar(); self.setStatusBar(self.status_bar)
        self.status_bar.showMessage("Ready | Eng. Mohamed Shaheed Al-Aajibi")

        self.image_control_widget=QWidget()
        il=QHBoxLayout(self.image_control_widget); il.setContentsMargins(5,0,15,0); il.setSpacing(10)
        self.zoom_label=QLabel("100%")
        self.zoom_label.setStyleSheet("color:#f1f5f9;font-weight:bold;font-family:'Segoe UI';font-size:12px;")
        self.zoom_slider=QSlider(Qt.Orientation.Horizontal)
        self.zoom_slider.setMinimum(5); self.zoom_slider.setMaximum(1000)
        self.zoom_slider.setValue(100); self.zoom_slider.setFixedWidth(160)
        self.zoom_slider.valueChanged.connect(self.on_slider_zoom_changed)
        il.addWidget(self.zoom_label); il.addWidget(self.zoom_slider)

        self.video_control_widget=QWidget()
        vl=QHBoxLayout(self.video_control_widget); vl.setContentsMargins(5,0,15,0); vl.setSpacing(8)
        bsty=("QPushButton{background:#1e1e24;border:1px solid #2d2d34;"
              "border-radius:4px;color:white;font-size:12px;}"
              "QPushButton:hover{background:#2d2d34;border-color:#3b82f6;}")
        self.btn_play_pause=QPushButton("▶️"); self.btn_play_pause.setFixedSize(32,28)
        self.btn_play_pause.setStyleSheet(bsty); self.btn_play_pause.clicked.connect(self.toggle_play_pause)
        self.btn_stop=QPushButton("⏹️"); self.btn_stop.setFixedSize(32,28)
        self.btn_stop.setStyleSheet(
            "QPushButton{background:#1e1e24;border:1px solid #2d2d34;border-radius:4px;color:white;font-size:11px;}"
            "QPushButton:hover{background:#2d2d34;border-color:#ef4444;color:#ef4444;}")
        self.btn_stop.clicked.connect(self.stop_video)
        self.btn_loop=QPushButton("🔁"); self.btn_loop.setCheckable(True); self.btn_loop.setFixedSize(32,28)
        self.btn_loop.setStyleSheet(
            "QPushButton{background:#1e1e24;border:1px solid #2d2d34;border-radius:4px;color:#94a3b8;font-size:12px;}"
            "QPushButton:hover{background:#2d2d34;border-color:#3b82f6;}"
            "QPushButton:checked{background:#3b82f6;border-color:#60a5fa;color:white;}")
        self.btn_loop.toggled.connect(self.toggle_loop)
        self.time_label=QLabel("00:00 / 00:00")
        self.time_label.setStyleSheet("color:#94a3b8;font-family:Consolas,monospace;font-size:12px;")
        self.timeline_slider=QSlider(Qt.Orientation.Horizontal); self.timeline_slider.setMinimum(0)
        self.timeline_slider.sliderMoved.connect(self.set_video_position)
        self.btn_volume=QPushButton("🔊"); self.btn_volume.setFixedSize(28,28)
        self.btn_volume.setStyleSheet("background:transparent;border:none;font-size:14px;color:#94a3b8;")
        self.btn_volume.clicked.connect(self.toggle_mute)
        self.volume_slider=QSlider(Qt.Orientation.Horizontal)
        self.volume_slider.setRange(0,100); self.volume_slider.setValue(70); self.volume_slider.setFixedWidth(80)
        self.volume_slider.valueChanged.connect(self.on_volume_changed)
        speed_label=QLabel("⚡"); speed_label.setStyleSheet("color:#94a3b8;font-size:13px;")
        self.cmb_speed=QComboBox(); self.cmb_speed.setFixedWidth(80)
        self.cmb_speed.setToolTip("<b>Playback Speed</b><br>[ = slower  ] = faster  \\ = reset")
        for spd in PLAYBACK_SPEEDS:
            self.cmb_speed.addItem(f"{spd}×" if spd!=1.0 else "1.0× ▶",userData=spd)
        self.cmb_speed.setCurrentIndex(PLAYBACK_SPEEDS.index(1.0))
        self.cmb_speed.currentIndexChanged.connect(self.on_speed_changed)
        vl.addWidget(self.btn_play_pause); vl.addWidget(self.btn_stop); vl.addWidget(self.btn_loop)
        vl.addWidget(self.time_label); vl.addWidget(self.timeline_slider)
        vl.addWidget(self.btn_volume); vl.addWidget(self.volume_slider)
        vl.addWidget(speed_label); vl.addWidget(self.cmb_speed)

        self.status_bar.addPermanentWidget(self.image_control_widget)
        self.status_bar.addPermanentWidget(self.video_control_widget)
        self.image_control_widget.hide(); self.video_control_widget.hide()

    # ── سرعة ──
    def on_speed_changed(self,index):
        spd=self.cmb_speed.currentData()
        if spd is None: return
        self._current_speed=spd
        if self.multimedia_enabled:
            try: self.media_player.setPlaybackRate(spd)
            except Exception: pass
        self.status_bar.showMessage(f"⚡ Speed: {spd}×",2000)

    def _step_speed(self,direction):
        idx=self.cmb_speed.currentIndex()
        new=max(0,min(len(PLAYBACK_SPEEDS)-1,idx+direction))
        if new!=idx: self.cmb_speed.setCurrentIndex(new)

    def reset_speed(self):
        self.cmb_speed.setCurrentIndex(PLAYBACK_SPEEDS.index(1.0))

    # ── Drag & Drop ──
    def dragEnterEvent(self,e):
        if e.mimeData().hasUrls(): e.acceptProposedAction()

    def dropEvent(self,e):
        for url in e.mimeData().urls():
            fp=url.toLocalFile()
            if fp.lower().endswith(MEDIA_EXTENSIONS): self.load_media(fp); break

    def open_file_dialog(self):
        fmt=" ".join(f"*{x}" for x in MEDIA_EXTENSIONS)
        fp,_=QFileDialog.getOpenFileName(self,"Open Media File","",f"Media Files ({fmt});;All Files (*)")
        if fp: self.load_media(fp)

    def load_media(self,filepath):
        try:
            if self.multimedia_enabled: self.media_player.stop()
        except Exception: pass
        self.current_filepath=os.path.abspath(filepath)
        directory=os.path.dirname(self.current_filepath)
        try:
            self.media_list=sorted([os.path.abspath(os.path.join(directory,f))
                for f in os.listdir(directory) if f.lower().endswith(MEDIA_EXTENSIONS)])
        except Exception: self.media_list=[self.current_filepath]
        self.btn_prev.show(); self.btn_next.show(); self._reposition_nav_buttons()
        if self.central_stack.currentIndex()==3:
            if not self.setup_compare_mode(): self.show_image_mode()
        else:
            if self.current_filepath.lower().endswith(VIDEO_EXTENSIONS): self.show_video_mode()
            else: self.show_image_mode()

    def show_image_mode(self):
        self.central_stack.setCurrentIndex(1)
        self.video_control_widget.hide(); self.image_control_widget.show()
        self.compare_act.setText("⚖️ Compare Split"); self.rotation_angle=0
        if not self._apply_fit_to_screen():
            self._pending_fit=True; QTimer.singleShot(50,self._delayed_fit)

    def _delayed_fit(self):
        if self._pending_fit: self._pending_fit=False; self._apply_fit_to_screen()

    def _apply_fit_to_screen(self)->bool:
        if not self.current_filepath: return False
        try:
            pm=QPixmap(self.current_filepath)
            if pm.isNull() or pm.width()<=0: return False
            vw=self.scroll_area.viewport().width(); vh=self.scroll_area.viewport().height()
            if vw<50 or vh<50: return False
            self.zoom_factor=max(ZOOM_MIN,min(ZOOM_MAX,min(vw/pm.width(),vh/pm.height())*0.97))
            self.display_image(); return True
        except Exception: return False

    def show_video_mode(self):
        if not self.multimedia_enabled:
            QMessageBox.warning(self,"Codec Warning","Video playback unavailable."); return
        self.central_stack.setCurrentIndex(2)
        self.image_control_widget.hide(); self.video_control_widget.show()
        self.compare_act.setText("⚖️ Compare Split"); self.reset_speed()
        try:
            self.media_player.setSource(QUrl.fromLocalFile(self.current_filepath)); self.media_player.play()
        except Exception as e: self.status_bar.showMessage(f"Codec error: {e}")
        self.setWindowTitle(f"OmniView – {os.path.basename(self.current_filepath)}")
        self.status_bar.showMessage("Video | Space=Play | ←→=Seek | ↑↓=Vol | []=Speed | Del=Delete")

    def display_image(self,update_slider=True):
        if not self.current_filepath: return
        pm=QPixmap(self.current_filepath)
        if pm.isNull(): return
        if self.rotation_angle:
            pm=pm.transformed(QTransform().rotate(self.rotation_angle),Qt.TransformationMode.SmoothTransformation)
        w=max(1,int(pm.width()*self.zoom_factor)); h=max(1,int(pm.height()*self.zoom_factor))
        scaled=pm.scaled(w,h,Qt.AspectRatioMode.KeepAspectRatio,Qt.TransformationMode.SmoothTransformation)
        self.image_label.setPixmap(scaled); self.image_label.setFixedSize(scaled.size())
        if update_slider:
            self.zoom_slider.blockSignals(True)
            self.zoom_slider.setValue(max(5,min(1000,int(self.zoom_factor*100))))
            self.zoom_slider.blockSignals(False)
        self.zoom_label.setText(f"{int(self.zoom_factor*100)}%")
        self.setWindowTitle(f"OmniView – {os.path.basename(self.current_filepath)}")
        self.status_bar.showMessage("Image | Scroll=Zoom | ←→=Navigate | Ctrl+P=Print | Del=Delete")

    def on_slider_zoom_changed(self,value):
        self.zoom_factor=value/100.0; self.display_image(update_slider=False)

    def open_print_dialog(self):
        if not self.current_filepath: QMessageBox.information(self,"No Image","Open an image first."); return
        if self.current_filepath.lower().endswith(VIDEO_EXTENSIONS):
            QMessageBox.information(self,"Print","Images only."); return
        pm=QPixmap(self.current_filepath)
        if pm.isNull(): return
        if self.rotation_angle:
            pm=pm.transformed(QTransform().rotate(self.rotation_angle),Qt.TransformationMode.SmoothTransformation)
        PrintDialog(pm,os.path.basename(self.current_filepath),self).exec()

    def delete_current_file(self):
        if not self.current_filepath: QMessageBox.information(self,"No File","Open a file first."); return
        filepath=self.current_filepath; filename=os.path.basename(filepath)
        confirm=QMessageBox(self); confirm.setWindowTitle("🗑️  Confirm Delete")
        confirm.setIcon(QMessageBox.Icon.Warning)
        confirm.setText("<b>Move this file to Recycle Bin?</b>")
        confirm.setInformativeText(
            f"📄 <b>{filename}</b><br><br>"
            f"<span style='color:#94a3b8;font-size:11px;'>Path: {filepath}<br>"
            f"File can be restored from Recycle Bin.</span>")
        confirm.setStandardButtons(QMessageBox.StandardButton.Yes|QMessageBox.StandardButton.No)
        confirm.setDefaultButton(QMessageBox.StandardButton.No)
        confirm.setStyleSheet(
            "QMessageBox{background-color:#0f0f12;color:#f1f5f9;font-family:'Segoe UI',Arial;}"
            "QMessageBox QLabel{color:#f1f5f9;font-size:13px;}"
            "QPushButton{background-color:#1e1e24;color:#f1f5f9;border:1px solid #2d2d34;"
            "border-radius:6px;padding:6px 18px;font-size:12px;min-width:80px;}"
            "QPushButton:hover{background-color:#2d2d34;border-color:#3b82f6;}"
            'QPushButton[text="&Yes"]{background-color:#7f1d1d;border-color:#ef4444;color:#fecaca;}'
            'QPushButton[text="&Yes"]:hover{background-color:#991b1b;border-color:#f87171;color:#fff;}')
        confirm.button(QMessageBox.StandardButton.Yes).setText("🗑️  Delete")
        confirm.button(QMessageBox.StandardButton.No).setText("✖  Cancel")
        if confirm.exec()!=QMessageBox.StandardButton.Yes: return
        try:
            if self.multimedia_enabled: self.media_player.stop(); self.media_player.setSource(QUrl())
        except Exception: pass
        next_file=None
        try:
            idx=self.media_list.index(filepath)
            next_file=self.media_list[idx+1] if idx<len(self.media_list)-1 else \
                      self.media_list[idx-1] if idx>0 else None
        except (ValueError,IndexError): pass
        try: send2trash.send2trash(filepath)
        except Exception as e: QMessageBox.critical(self,"Delete Error",f"Could not delete:\n{e}"); return
        self.media_list=[f for f in self.media_list if f!=filepath]
        self.current_filepath=None
        self.status_bar.showMessage(f"🗑️  Deleted: {filename} → Recycle Bin",5000)
        if next_file and os.path.isfile(next_file): self.load_media(next_file)
        else:
            self.image_label.clear(); self.image_control_widget.hide()
            self.video_control_widget.hide(); self.btn_prev.hide(); self.btn_next.hide()
            self.central_stack.setCurrentIndex(0)
            self.setWindowTitle("OmniView Platform – Eng. Mohamed Shaheed Al-Aajibi")

    def _zoom_at_mouse(self,delta,pos):
        old=self.zoom_factor; new=max(ZOOM_MIN,min(ZOOM_MAX,old+delta))
        if new==old: return
        r=new/old; hb=self.scroll_area.horizontalScrollBar(); vb=self.scroll_area.verticalScrollBar()
        cx=hb.value()+pos.x(); cy=vb.value()+pos.y()
        self.zoom_factor=new; self.display_image()
        hb.setValue(int(cx*r)-pos.x()); vb.setValue(int(cy*r)-pos.y())
        self.status_bar.showMessage(f"Zoom: {int(self.zoom_factor*100)}%",1200)

    def eventFilter(self,source,event):
        if source==self.scroll_area.viewport() and self.central_stack.currentIndex()==1:
            if event.type()==QEvent.Type.Wheel:
                d=event.angleDelta().y()
                if QApplication.keyboardModifiers()==Qt.KeyboardModifier.ControlModifier:
                    self.show_previous_media() if d>0 else self.show_next_media()
                else:
                    mp=event.position().toPoint()
                    self._zoom_at_mouse(+ZOOM_STEP_WHEEL if d>0 else -ZOOM_STEP_WHEEL,mp)
                return True
            elif event.type()==QEvent.Type.MouseButtonPress:
                if event.button()==Qt.MouseButton.LeftButton:
                    self.drag_position=event.pos()
                    self.scroll_area.viewport().setCursor(Qt.CursorShape.ClosedHandCursor); return True
            elif event.type()==QEvent.Type.MouseButtonRelease:
                if event.button()==Qt.MouseButton.LeftButton:
                    self.drag_position=None
                    self.scroll_area.viewport().setCursor(Qt.CursorShape.ArrowCursor); return True
            elif event.type()==QEvent.Type.MouseMove:
                if self.drag_position is not None:
                    d=event.pos()-self.drag_position; self.drag_position=event.pos()
                    self.scroll_area.horizontalScrollBar().setValue(
                        self.scroll_area.horizontalScrollBar().value()-d.x())
                    self.scroll_area.verticalScrollBar().setValue(
                        self.scroll_area.verticalScrollBar().value()-d.y())
                    return True
        return super().eventFilter(source,event)

    def zoom_in(self):
        if self.central_stack.currentIndex()==1:
            self.zoom_factor=min(ZOOM_MAX,self.zoom_factor+ZOOM_STEP_WHEEL); self.display_image()

    def zoom_out(self):
        if self.central_stack.currentIndex()==1:
            self.zoom_factor=max(ZOOM_MIN,self.zoom_factor-ZOOM_STEP_WHEEL); self.display_image()

    def rotate_right(self):
        if self.central_stack.currentIndex()==1:
            self.rotation_angle=(self.rotation_angle+90)%360; self.display_image()

    def fit_to_screen(self):
        if self.central_stack.currentIndex()==1: self._apply_fit_to_screen()

    def toggle_compare_mode(self):
        if self.central_stack.currentIndex()==3: self.show_image_mode()
        else:
            if self.central_stack.currentIndex()!=1: self.status_bar.showMessage("Compare: images only."); return
            if not self.current_filepath: return
            if self.setup_compare_mode():
                self.central_stack.setCurrentIndex(3); self.compare_act.setText("❌ Exit Compare")
                self.image_control_widget.hide(); self.video_control_widget.hide()

    def setup_compare_mode(self):
        if not self.current_filepath or len(self.media_list)<2:
            self.status_bar.showMessage("Need ≥2 images to compare."); return False
        try: idx=self.media_list.index(self.current_filepath)
        except ValueError: return False
        try:
            bp=self.media_list[0 if idx==0 else idx-1]; ap=self.media_list[1] if idx==0 else self.current_filepath
            if bp.lower().endswith(VIDEO_EXTENSIONS) or ap.lower().endswith(VIDEO_EXTENSIONS):
                self.status_bar.showMessage("Videos cannot be compared."); return False
            pb,pa=QPixmap(bp),QPixmap(ap)
            if pb.isNull() or pa.isNull(): return False
            self.compare_widget.set_pixmaps(pb,pa,os.path.basename(bp),os.path.basename(ap)); return True
        except Exception as e: self.status_bar.showMessage(f"Compare error: {e}"); return False

    def show_previous_media(self):
        if not self.current_filepath or not self.media_list: return
        try:
            idx=self.media_list.index(self.current_filepath)
            if idx>0:
                np_=self.media_list[idx-1]
                if self.central_stack.currentIndex()==3 and np_.lower().endswith(VIDEO_EXTENSIONS): return
                self.load_media(np_)
        except ValueError: pass

    def show_next_media(self):
        if not self.current_filepath or not self.media_list: return
        try:
            idx=self.media_list.index(self.current_filepath)
            if idx<len(self.media_list)-1:
                np_=self.media_list[idx+1]
                if self.central_stack.currentIndex()==3 and np_.lower().endswith(VIDEO_EXTENSIONS): return
                self.load_media(np_)
        except ValueError: pass

    def toggle_play_pause(self):
        if not self.multimedia_enabled: return
        try:
            if self.media_player.playbackState()==QMediaPlayer.PlaybackState.PlayingState: self.media_player.pause()
            else: self.media_player.play()
        except Exception: pass

    def stop_video(self):
        if not self.multimedia_enabled: return
        try: self.media_player.stop()
        except Exception: pass

    def toggle_loop(self,checked): self.is_looping=checked

    def set_video_position(self,pos):
        if self.multimedia_enabled:
            try: self.media_player.setPosition(pos)
            except Exception: pass

    def on_video_position_changed(self,pos):
        self.timeline_slider.blockSignals(True); self.timeline_slider.setValue(pos); self.timeline_slider.blockSignals(False)
        try: self.update_time_label(pos,self.media_player.duration())
        except Exception: pass

    def on_video_duration_changed(self,dur):
        self.timeline_slider.setRange(0,dur)
        try: self.update_time_label(self.media_player.position(),dur)
        except Exception: pass

    def on_media_status_changed(self,status):
        if status==QMediaPlayer.MediaStatus.EndOfMedia:
            if self.is_looping and self.multimedia_enabled:
                try: self.media_player.setPosition(0); self.media_player.play()
                except Exception: pass

    def on_playback_state_changed(self,state):
        self.btn_play_pause.setText("⏸️" if state==QMediaPlayer.PlaybackState.PlayingState else "▶️")

    def update_time_label(self,pos,dur):
        self.time_label.setText(f"{self.fmt(pos)} / {self.fmt(dur)}")

    def fmt(self,ms):
        s=(ms//1000)%60; m=(ms//60000)%60; h=(ms//3600000)%24
        return f"{h:02d}:{m:02d}:{s:02d}" if h else f"{m:02d}:{s:02d}"

    def on_volume_changed(self,v):
        if not self.multimedia_enabled: return
        try:
            self.audio_output.setVolume(v/100)
            self.btn_volume.setText("🔇" if v==0 else "🔈" if v<40 else "🔊")
        except Exception: pass

    def toggle_mute(self):
        if not self.multimedia_enabled: return
        try:
            m=self.audio_output.isMuted(); self.audio_output.setMuted(not m)
            self.btn_volume.setText(("🔊" if self.volume_slider.value()>=40 else "🔈") if m else "🔇")
        except Exception: pass

    def keyPressEvent(self,event):
        key=event.key(); idx=self.central_stack.currentIndex()
        if idx==2:
            if key==Qt.Key.Key_Space: self.toggle_play_pause(); event.accept(); return
            elif key==Qt.Key.Key_Left:
                if self.multimedia_enabled:
                    try: self.media_player.setPosition(max(0,self.media_player.position()-10000))
                    except Exception: pass
                event.accept(); return
            elif key==Qt.Key.Key_Right:
                if self.multimedia_enabled:
                    try: self.media_player.setPosition(min(self.media_player.duration(),self.media_player.position()+10000))
                    except Exception: pass
                event.accept(); return
            elif key==Qt.Key.Key_Up:
                v=min(100,self.volume_slider.value()+5); self.volume_slider.setValue(v)
                self.status_bar.showMessage(f"Volume: {v}%",1500); event.accept(); return
            elif key==Qt.Key.Key_Down:
                v=max(0,self.volume_slider.value()-5); self.volume_slider.setValue(v)
                self.status_bar.showMessage(f"Volume: {v}%",1500); event.accept(); return
            elif key==Qt.Key.Key_BracketLeft: self._step_speed(-1); event.accept(); return
            elif key==Qt.Key.Key_BracketRight: self._step_speed(+1); event.accept(); return
            elif key==Qt.Key.Key_Backslash: self.reset_speed(); event.accept(); return
            elif key==Qt.Key.Key_PageUp: self.show_previous_media(); event.accept(); return
            elif key==Qt.Key.Key_PageDown: self.show_next_media(); event.accept(); return
        elif idx in (1,3):
            if key==Qt.Key.Key_Left: self.show_previous_media(); event.accept(); return
            elif key==Qt.Key.Key_Right: self.show_next_media(); event.accept(); return
            elif key==Qt.Key.Key_Up: self.zoom_in(); event.accept(); return
            elif key==Qt.Key.Key_Down: self.zoom_out(); event.accept(); return
            elif key==Qt.Key.Key_PageUp: self.show_previous_media(); event.accept(); return
            elif key==Qt.Key.Key_PageDown: self.show_next_media(); event.accept(); return
        super().keyPressEvent(event)

    def closeEvent(self,event):
        try:
            if self.multimedia_enabled: self.media_player.stop()
        except Exception: pass
        event.accept()

    def show_about(self):
        QMessageBox.about(self,"About OmniView",
            "<h3>OmniView Premium Platform v3.0.0</h3>"
            "<p>Professional Image &amp; Video Viewer</p><hr>"
            "<p><b>🔗 v3.0 – Windows Integration:</b></p><ul>"
            "<li>Click <b>'🔗 Register'</b> in toolbar</li>"
            "<li>Right-click any image/video → Open with → OmniView</li>"
            "<li>May require running as Administrator</li>"
            "<li>Works for all supported formats: PNG, JPG, MP4, MKV…</li></ul><hr>"
            "<p><b>⚡ Speed Control:</b> 0.25× to 4× | [ slower ] faster \\ reset</p>"
            "<p><b>🗑️ Delete:</b> Del → Recycle Bin</p>"
            "<p><b>🖨️ Print:</b> Ctrl+P → live preview</p>"
            "<p><b>Developer:</b> Eng. Mohamed Shaheed Al-Aajibi</p>"
            "<p>© 2026 All rights reserved</p>")


if __name__=="__main__":
    app=QApplication(sys.argv)
    f=sys.argv[1] if len(sys.argv)>1 else None
    w=ProfessionalMediaPlatform(f)
    w.show()
    sys.exit(app.exec())