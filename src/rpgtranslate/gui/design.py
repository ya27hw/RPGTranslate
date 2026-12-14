"""Shared visual language and original line icons."""

from pathlib import Path

from PySide6.QtCore import Qt, QRectF, QSize, QThread, Signal
from PySide6.QtGui import QColor, QIcon, QPainter, QPainterPath, QPixmap
from PySide6.QtSvg import QSvgRenderer
from PySide6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from .. import jobs

STYLES = """
* { font-size: 14px; color: #193844; }
QMainWindow, QDialog, QMessageBox, QWidget#canvas { background: #f4f7f8; }
QLabel { background: transparent; border: none; }
QFrame#bar { background: #fff; border-bottom: 1px solid #dce6e7; }
QFrame#card, QWidget#box { background: white; border: 1px solid #dbe5e6; border-radius: 13px; }
QLabel#brand { font-size: 20px; font-weight: 750; letter-spacing: -0.5px; }
QLabel#heading { font-size: 30px; font-weight: 750; letter-spacing: -0.8px; color:#123c40; }
QLabel#title { font-size: 18px; font-weight: 680; }
QLabel#strong { font-weight: 650; }
QLabel#eyebrow { font-size: 12px; font-weight: 700; letter-spacing: 1.2px; color:#146b60; }
QLabel#muted { color:#526d76; font-size: 13px; }
QLabel#tag { color:#136052; font-size: 12px; font-weight: 650; background:#def4ec; border-radius: 6px; padding:4px 9px; }
QLabel#warning { color:#9b451c; font-size: 13px; }
QPushButton { border:1px solid #cad9dc; border-radius:8px; font-weight:600; background:#fff; padding:8px 14px; min-height:19px; }
QPushButton:hover { background:#f1faf7; border-color:#7eb9ae; }
QPushButton:pressed { background:#deeee9; }
QPushButton#main { background:#116c60; border-color:#116c60; color:white; }
QPushButton#main:hover { background:#0b584e; }
QPushButton#quiet { border:1px solid transparent; background:transparent; padding:7px 9px; color:#355963; }
QPushButton#quiet:hover { background:#e7f2ef; }
QPushButton:disabled, QPushButton#main:disabled { color:#738b91; background:#e4ecee; border-color:#e4ecee; }
QLineEdit, QPlainTextEdit, QComboBox { border:1px solid #cbd9dc; background:white; border-radius:7px; padding:8px 10px; selection-background-color:#136e64; selection-color:white; }
QComboBox { min-height:20px; padding-right:20px; }
QComboBox::drop-down { border: none; width:30px; }
QComboBox::down-arrow { image: url("DOWN_ICON"); width: 14px; height: 14px; }
QComboBox QAbstractItemView { background:white; selection-background-color:#d9f1ec; selection-color:#124a46; }
QPushButton:focus, QPushButton#quiet:focus, QPushButton#main:focus, QComboBox:focus, QLineEdit:focus, QPlainTextEdit:focus, QTableView:focus, QListWidget:focus { border: 1px solid #13a293; }
QPlainTextEdit:read-only { background:#f6f9fa; }
QTableView, QListWidget { background:white; border:1px solid #dbe5e6; border-radius:8px; outline:0; gridline-color:#e9efef; selection-background-color:#ddf3ee; selection-color:#134c47; }
QListWidget { padding:4px; }
QListWidget::item { padding:9px 6px; border-radius:5px; }
QListWidget::item:hover, QTableView::item:hover { background:#edf6f5; }
QListWidget::item:selected, QTableView::item:selected { background:#daf1eb; color:#144f47; }
QTableView::item { border:none; border-bottom:1px solid #ebf0f1; padding:0 9px; }
QHeaderView::section { border:0; border-bottom:1px solid #dbe5e6; color:#46636d; background:#f8fafa; padding:10px; font-size:13px; font-weight:650; }
QProgressBar { background:#dce8e8; border:none; border-radius:3px; }
QProgressBar::chunk { background:#188879; border-radius:3px; }
QToolTip { background:#193844; color:#fff; padding:4px; }
""".replace("DOWN_ICON", Path(__file__).with_name("down.svg").as_posix())
ICONS = {
    "folder": "M3 19V5h7l2 3h9v11z M3 10h18",
    "archive": "M3 4h18v5H3z M5 9v11h14V9 M10 13h4",
    "help": "M22 12a10 10 0 1 1-20 0 10 10 0 1 1 20 0 M9 9a3 3 0 1 1 4 2.8L12 13v1 M12 17h.01",
    "arrow": "M4 12h16m-6-6 6 6-6 6",
    "back": "M20 12H4m6-6-6 6 6 6",
    "export": "M12 15V3m-5 5 5-5 5 5M4 14v6h16v-6",
    "auto": "M10 3l2.5 7 7 2.5-7 2.5-2.5 7-2.5-7-7-2.5 7-2.5z M19 2v6m-3-3h6",
    "shield": "M12 2l8 3v6q0 7-8 11-8-4-8-11V5z M8 12l3 3 5-6",
    "edit": "M4 20h4L21 7l-4-4L4 16z M14 6l4 4 M13 20h8",
    "copy": "M8 8h12v13H8z M15 5V3H3v13h2",
    "check": "M4 12l5 5L20 6",
    "file": "M5 3h9l5 5v13H5z M13 3v6h6M9 13h6M9 17h4",
    "model": "M3 7h18M3 17h18 M7 4h4v6H7zM13 14h4v6h-4z",
}


def icon(name, color="#226559"):
    svg = f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24"><path d="{ICONS[name]}" stroke="{color}" stroke-width="1.8" stroke-linejoin="round" stroke-linecap="round" fill="none"/></svg>'
    return artwork(svg, 24)


def artwork(svg, size):
    pm = QPixmap(size * 2, size * 2)
    pm.fill(Qt.transparent)
    painter = QPainter(pm)
    QSvgRenderer(svg.encode()).render(painter)
    painter.end()
    pm.setDevicePixelRatio(2)
    return QIcon(pm)


def logo():
    return artwork(
        Path(__file__).with_name("logo.svg").read_text("utf-8"),
        40,
    )


def label(value, style="", wrap=False):
    item = QLabel()
    item.setTextFormat(Qt.PlainText)
    item.setObjectName(style)
    item.setWordWrap(wrap)
    item.setText(value)
    return item


def button(value, action, glyph=None, style=""):
    b = QPushButton(value)
    b.setObjectName(style)
    if glyph:
        b.setIcon(icon(glyph, "white" if style == "main" else "#226559"))
        b.setIconSize(QSize(18, 18))
    b.setCursor(Qt.PointingHandCursor)
    b.clicked.connect(action)
    return b


def layout(parent=None, horizontal=False, margin=0, space=10):
    row = (QHBoxLayout if horizontal else QVBoxLayout)(parent)
    row.setContentsMargins(*((margin,) * 4 if isinstance(margin, int) else margin))
    row.setSpacing(space)
    return row


def notice(parent, title, message, confirm=None):
    box = QMessageBox(parent)
    box.setWindowTitle("RPGTranslate")
    box.setTextFormat(Qt.PlainText)
    box.setText(title)
    box.setInformativeText(message)
    if confirm:
        box.setStandardButtons(QMessageBox.Cancel)
        accept = box.addButton(confirm, QMessageBox.AcceptRole)
        box.setDefaultButton(QMessageBox.Cancel)
        box.exec()
        return box.clickedButton() == accept
    box.exec()


class Banner(QWidget):
    def __init__(self):
        super().__init__()
        self.art = QSvgRenderer(str(Path(__file__).with_name("coast.svg")))
        self.setMinimumHeight(234)

    def paintEvent(self, event):
        painter = QPainter(self)
        mask = QPainterPath()
        mask.addRoundedRect(QRectF(self.rect()), 16, 16)
        painter.setClipPath(mask)

        painter.fillRect(self.rect(), QColor("#e5f4ee"))
        w = round(min(self.width() * 0.61, self.height() * 2.25))
        self.art.render(painter, QRectF(self.width() - w, 0, w, self.height()))
        painter.end()


class Worker(QThread):
    progress = Signal(str, int, int)

    def __init__(self, parent, action):
        super().__init__(parent)
        self.action = action
        self.error = None
        self.result = None

    def run(self):
        try:
            self.result = self.action(self.progress.emit)
        except Exception as exc:
            self.error = jobs.describe(exc)
