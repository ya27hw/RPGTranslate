"""Shared visual language and original line icons."""

from pathlib import Path

from PySide6.QtCore import Qt, QSize, QThread, Signal
from PySide6.QtGui import QIcon, QPainter, QPixmap
from PySide6.QtSvg import QSvgRenderer
from PySide6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
)

from .. import jobs

STYLES = """
* { font-size: 13px; color: #e1e4eb; }
QMainWindow, QDialog, QMessageBox, QWidget#canvas, QWidget#page { background: #202228; }
QFrame#panel, QWidget#rail { background:#24272f; }
QLabel { background: transparent; border: none; }
QLabel#brand { font-size: 24px; font-weight: 700; letter-spacing: -0.7px; }
QLabel#heading { font-size: 19px; font-weight: 650; }
QLabel#title { font-size: 14px; font-weight: 650; }
QLabel#strong { font-weight: 600; }
QLabel#eyebrow { font-size: 11px; font-weight: 700; letter-spacing: 1px; color:#a4aec3; }
QLabel#muted { color:#adb5c7; font-size: 12px; }
QLabel#tag { color:#98baff; font-size: 12px; font-weight: 650; }
QLabel#warning { color:#ffbc79; }
QMenuBar { background:#24272f; border-bottom:1px solid #15171b; padding:2px 4px; }
QMenuBar::item { padding:4px 9px; background:transparent; }
QMenuBar::item:selected, QMenuBar::item:pressed { background:#394255; }
QToolBar { background:#2d3039; border:none; padding:4px 6px; spacing:3px; border-bottom:1px solid #15171b; }
QToolBar::separator { background:#464a56; width:1px; margin:5px 4px; }
QToolButton, QPushButton { border:1px solid #484d5a; border-radius:4px; font-weight:500; background:#333741; padding:4px 9px; min-height:19px; }
QToolButton, QPushButton#quiet, QPushButton#nav { border-color:transparent; background:transparent; padding:4px 7px; }
QPushButton#nav { text-align:left; }
QToolButton:hover, QPushButton:hover, QPushButton#quiet:hover, QPushButton#nav:hover { background:#3c424f; border-color:#555e70; }
QPushButton:pressed, QToolButton:pressed { background:#454e63; }
QPushButton#nav:checked { background:#314262; color:#e4efff; }
QPushButton#main { background:#365fc6; border-color:#547ae0; color:white; font-weight:600; }
QPushButton#main:hover { background:#436ed8; }
QPushButton#stop { color:#ffbcba; background:#4e3037; border-color:#90505b; }
QPushButton#stop:hover { background:#653942; }
QPushButton:disabled, QPushButton#main:disabled, QToolButton:disabled { color:#858b99; background:transparent; border-color:transparent; }
QPushButton::menu-indicator { image:none; }
QLineEdit, QPlainTextEdit, QComboBox, QSpinBox { border:1px solid #444956; background:#191b21; border-radius:3px; padding:5px 8px; selection-background-color:#395ba2; selection-color:white; }
QPlainTextEdit { font-size: 15px; padding:8px; }
QComboBox { min-height:18px; padding-right:22px; }
QComboBox::drop-down { border:none; width:24px; }
QComboBox::down-arrow { image: url("DOWN_ICON"); width:14px; height:14px; }
QComboBox QAbstractItemView { background:#2e323c; selection-background-color:#3c5381; selection-color:white; }
QPushButton:focus, QPushButton#quiet:focus, QPushButton#main:focus, QComboBox:focus, QLineEdit:focus, QPlainTextEdit:focus, QSpinBox:focus { border:1px solid #799fff; }
QPlainTextEdit:read-only { background:#22252c; }
QTableView, QListWidget { background:#1c1f25; alternate-background-color:#20232b; border:none; outline:0; gridline-color:#2e323b; selection-background-color:#344c79; selection-color:white; }
QListWidget { background:transparent; }
QListWidget::item { padding:5px 6px; border-radius:3px; }
QListWidget::item:hover, QTableView::item:hover { background:#2e3647; }
QListWidget::item:selected, QTableView::item:selected { background:#31466d; color:#f4f7ff; }
QTableView::item { border:none; border-right:1px solid #30333c; border-bottom:1px solid #2b2f37; padding:0 8px; }
QHeaderView::section { border:0; border-right:1px solid #414652; border-bottom:1px solid #16191e; color:#c8cfdf; background:#2e323c; padding:7px; font-size:12px; font-weight:650; }
QHeaderView { background:#2e323c; }
QProgressBar { background:#414653; border:none; border-radius:2px; }
QProgressBar::chunk { background:#709bff; border-radius:2px; }
QSplitter::handle { background:#14161b; }
QSplitter::handle:hover { background:#5887ed; }
QFrame#activity { background:#27354f; border-top:1px solid #425d8a; }
QFrame#footer { background:#292c34; border-top:1px solid #14161b; }
QFrame#line { background:#414550; }
QMenu { background:#2b2e37; border:1px solid #535a6a; padding:4px; }
QMenu::item { padding:6px 25px 6px 28px; border-radius:3px; }
QMenu::item:selected { background:#3b5385; color:white; }
QMenu::item:disabled { color:#858b9b; }
QMenu::separator { height:1px; background:#484e5d; margin:4px; }
QScrollBar:vertical { background:#1e2027; width:12px; }
QScrollBar:horizontal { background:#1e2027; height:12px; }
QScrollBar::handle { background:#505767; border:2px solid #1e2027; border-radius:4px; min-height:26px; min-width:26px; }
QScrollBar::handle:hover { background:#717a90; }
QScrollBar::add-page, QScrollBar::sub-page { background:transparent; }
QScrollBar::add-line, QScrollBar::sub-line { height:0; width:0; }
QToolTip { background:#353a46; color:#f0f4ff; padding:5px; border:1px solid #545c6c; }
""".replace("DOWN_ICON", Path(__file__).with_name("down.svg").as_posix())
ICONS = {
    "server": "M3 4h18v6H3zM3 14h18v6H3zM6 7h2M6 17h2",
    "save": "M4 3h13l3 3v15H4z M8 3v6h8V3 M8 21v-8h8v8",
    "translate": "M2 5h12M8 2v3M4 8q2 5 7 7M12 5Q11 13 3 17M12 21l5-12 5 12m-8-4h6",
    "pause": "M8 5v14M16 5v14",
    "stop": "M5 5h14v14H5z",
    "play": "M6 4l13 8-13 8z",
    "search": "M17 10a7 7 0 1 1-14 0 7 7 0 0 1 14 0M15 15l6 6",
    "all": "M4 5h16M4 12h16M4 19h16",
    "missing": "M21 12a9 9 0 1 1-18 0 9 9 0 1 1 18 0",
    "review": "M12 3l10 17H2z M12 9v4m0 3v.4",
    "done": "M21 12a9 9 0 1 1-18 0 9 9 0 1 1 18 0M8 12l3 3 5-6",
    "redo": "M15 5l5 5-5 5M20 10H9q-5 0-5 6v3",
    "undo": "M9 5l-5 5 5 5M4 10h11q5 0 5 6v3",
    "more": "M5 12h.8M11.5 12h.8M18 12h.8",
    "history": "M3 11a9 9 0 1 1 2 7M3 5v6h6M12 7v5l4 2",
    "chevron": "M8 5l7 7-7 7",
    "grid": "M3 4h18v16H3z M3 10h18M9 4v16",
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


def icon(name, color="#b4c8ef"):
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
        b.setIcon(icon(glyph, "white" if style == "main" else "#b4c8ef"))
        b.setIconSize(QSize(18, 18))
    b.setCursor(Qt.PointingHandCursor)
    b.clicked.connect(action)
    return b


def layout(parent=None, horizontal=False, margin=0, space=10):
    row = (QHBoxLayout if horizontal else QVBoxLayout)(parent)
    row.setContentsMargins(*((margin,) * 4 if isinstance(margin, int) else margin))
    row.setSpacing(space)
    return row


def notice(parent, title, message, confirm=None, *, checkbox=None):
    box = QMessageBox(parent)
    box.setWindowTitle("RPGTranslate")
    box.setTextFormat(Qt.PlainText)
    box.setText(title)
    box.setInformativeText(message)
    if checkbox is not None:
        box.setCheckBox(checkbox)
    if confirm:
        box.setStandardButtons(QMessageBox.Cancel)
        accept = box.addButton(confirm, QMessageBox.AcceptRole)
        box.setDefaultButton(QMessageBox.Cancel)
        box.exec()
        return box.clickedButton() == accept
    box.exec()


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
