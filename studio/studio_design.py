"""Soft studio surfaces and original code-drawn style cards."""
from pathlib import Path
from PySide6.QtCore import Qt, QRectF, QSize
from PySide6.QtGui import QPainter,QColor,QLinearGradient,QPen
from PySide6.QtWidgets import QPushButton

STYLE = '''
QDialog { background:#20232e; }
QWidget { color:#e9eaf6; font-size:14px; }
QLabel { background:transparent; }
QLabel#Subtitle { color:#a9adc5; font-size:13px; }
QLabel#Hero { background:qlineargradient(x1:0,y1:0,x2:1,y2:1,stop:0 #393448,stop:1 #233b45); border:1px solid #50465e; border-radius:22px; padding:23px; font-size:24px; font-weight:600; }
QLabel#Notice { background:#242937; border:1px solid #3c4756; border-radius:14px; padding:13px; color:#c5d8d8; }
QFrame#Sidebar { background:#252936; border:1px solid #303447; border-radius:20px; }
QListWidget#Navigation { background:transparent; border:0; padding:5px; outline:0; }
QListWidget#Navigation::item { padding:8px 8px; border-radius:12px; margin:1px 0; color:#bfc4db; }
QListWidget#Navigation::item:hover { background:#2b2d41; }
QListWidget#Navigation::item:selected { background:#3b3854; color:#f0e6ff; }
QScrollArea { border:0; background:transparent; }
QScrollArea > QWidget > QWidget { background:#252936; }
QTabWidget::pane { background:#252936; border:0; border-radius:24px; padding:18px; }
QTabBar::tab { background:#242838; color:#bfc4db; padding:11px 18px; margin:3px; border-radius:11px; }
QTabBar::tab:selected { background:#4b4566; color:#f4eaff; }
QPushButton { background:#34394a; border:0; border-radius:18px; padding:11px 15px; }
QPushButton:hover { background:#393e54; border-color:#72728f; }
QPushButton:pressed { background:#47435e; }
QPushButton:checked { background:#48415f; border-color:#b6a1d6; }
QPushButton[role="primary"] { background:#b5a3d7; color:#211c32; border:1px solid #c2b2e2; font-weight:600; padding:13px 18px; }
QPushButton[role="primary"]:hover { background:#c8b8e6; }
QPushButton[role="primary"]:disabled { background:#363347; color:#88839b; border-color:#464254; }
QPushButton:disabled { color:#80859a; background:#242737; border-color:#303547; }
QLineEdit,QComboBox,QSpinBox,QPlainTextEdit { background:#242838; color:#e7e9f6; border:1px solid #42485f; border-radius:11px; padding:10px; selection-background-color:#595071; }
QLineEdit:focus,QComboBox:focus,QPlainTextEdit:focus { border-color:#b4a3d7; }
QComboBox QAbstractItemView { background:#242838; color:#e7e9f6; selection-background-color:#4b4566; padding:5px; }
QListWidget { background:#222637; border:1px solid #3c4258; border-radius:14px; padding:6px; outline:0; }
QListWidget::item { padding:6px; border-radius:9px; }
QListWidget::item:selected { background:#44405e; }
QSlider::groove:horizontal { height:5px; background:#3a4056; border-radius:2px; }
QSlider::sub-page:horizontal { background:#b5a3d7; border-radius:2px; }
QSlider::handle:horizontal { background:#e0d2f3; width:16px; margin:-6px 0; border-radius:8px; }
QCheckBox { spacing:9px; padding:5px 0; }
QScrollBar:vertical { width:10px; background:transparent; margin:6px 1px; }
QScrollBar::handle:vertical { background:#4b5067; border-radius:4px; min-height:35px; }
QScrollBar::add-line:vertical,QScrollBar::sub-line:vertical { height:0; }
QScrollBar::add-page:vertical,QScrollBar::sub-page:vertical { background:transparent; }
QToolTip { color:#eee9fa; background:#343247; border:1px solid #706781; padding:7px; }
'''

_ASSETS=Path(__file__).with_name('assets')/'ui'
STYLE += r'''
QCheckBox::indicator { width:17px; height:17px; border:1px solid #66647d; border-radius:5px; background:#292b3c; }
QCheckBox::indicator:checked { background:#b5a3d7; border-color:#c2b2e2; image:url("@CHECK@"); }
QCheckBox::indicator:disabled { background:#242636; border-color:#383c4f; }
QComboBox::drop-down { border:0; width:28px; }
QComboBox::down-arrow { width:12px; height:12px; image:url("@CHEVRON@"); }
'''.replace('@CHECK@',str(_ASSETS/'check.svg')).replace('@CHEVRON@',str(_ASSETS/'chevron.svg'))

PALETTES = {
 'sakura':('#47394e','#c58aab'),'stars':('#242c49','#6379ad'),
 'sunset':('#63444c','#d69a7d'),'aurora':('#23454a','#7ba9a0'),
 'matrix':('#233b39','#6b9f87'),'ocean':('#29414f','#79abb3'),
 'rain':('#343752','#8993c5')}

class StyleCard(QPushButton):
    def __init__(self,name,scene,parent=None):
        super().__init__(parent)
        self.name=name;self.scene=scene
        self.setCheckable(True);self.setMinimumSize(125,86)
        self.setAccessibleName(name);self.setToolTip('Переглянути стиль «'+name+'»')
        self.setCursor(Qt.CursorShape.PointingHandCursor)
    def sizeHint(self):return QSize(195,94)
    def paintEvent(self,event):
        p=QPainter(self);p.setRenderHint(QPainter.RenderHint.Antialiasing)
        rect=QRectF(self.rect()).adjusted(2,2,-2,-2)
        a,b=('#111111','#303030') if self.name=='Dotline' else PALETTES.get(self.scene,PALETTES['aurora'])
        gradient=QLinearGradient(rect.topLeft(),rect.bottomRight());gradient.setColorAt(0,QColor(a));gradient.setColorAt(1,QColor(b))
        p.setBrush(gradient);p.setPen(QPen(QColor('#e0cff8' if self.isChecked() or self.hasFocus() else '#9a8da9' if self.underMouse() else '#68647c'),2 if self.isChecked() else 1));p.drawRoundedRect(rect,17,17)
        p.save();p.setClipRect(rect.adjusted(4,4,-4,-30));p.setPen(Qt.PenStyle.NoPen)
        for i in range(16):
            x=12+(i*61) % max(1,self.width()-25);y=8+(i*29)%42
            p.setBrush(QColor(239,228,248,35+i%4*13));p.drawEllipse(QRectF(x,y,3+i%4,3+i%4))
        p.restore()
        if self.name=='Dotline':
            p.setBrush(QColor('#e64439'));p.setPen(Qt.PenStyle.NoPen);p.drawEllipse(QRectF(rect.right()-30,rect.top()+24,12,12))
        p.setPen(QColor('#fff5ff'));font=p.font();font.setPointSize(11);font.setBold(True);p.setFont(font)
        text=p.fontMetrics().elidedText(self.name,Qt.TextElideMode.ElideRight,int(rect.width()-25))
        p.drawText(rect.adjusted(13,10,-10,-12),Qt.AlignmentFlag.AlignBottom|Qt.AlignmentFlag.AlignLeft,text)
        if self.isChecked():p.drawText(rect.adjusted(0,7,-12,0),Qt.AlignmentFlag.AlignTop|Qt.AlignmentFlag.AlignRight,'✓')
        p.end()

STYLE += """
QLabel#HomeTitle { font-size:29px; font-weight:600; }
QPushButton#HomeAction { background:#303646; border:0; border-radius:24px; text-align:left; padding:24px; font-size:17px; }
QPushButton#HomeAction:hover { background:#414359; }
QMenu { background:#2a2e3d; color:#ededf8; padding:8px; border:1px solid #45495c; border-radius:14px; }
QMenu::item { padding:10px 18px; border-radius:8px; }
QMenu::item:selected { background:#4c4665; }
"""
