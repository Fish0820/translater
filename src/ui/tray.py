# src/ui/tray.py
from PySide6.QtWidgets import QSystemTrayIcon, QMenu
from PySide6.QtGui import QIcon, QAction, QPixmap, QPainter, QColor, QPen, QBrush, QFont
from PySide6.QtCore import Qt


def _make_tray_icon() -> QIcon:
    pixmap = QPixmap(32, 32)
    pixmap.fill(Qt.GlobalColor.transparent)

    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)

    painter.setBrush(QBrush(QColor(59, 130, 246, 60)))
    painter.setPen(QPen(QColor(59, 130, 246, 180), 1.5))
    painter.drawRoundedRect(4, 4, 24, 24, 6, 6)

    font = QFont("Segoe UI", 11, QFont.Weight.Bold)
    painter.setFont(font)
    painter.setPen(QColor(147, 197, 253))
    painter.drawText(4, 4, 24, 24, Qt.AlignmentFlag.AlignCenter, "T")

    painter.end()
    return QIcon(pixmap)


class TrayIcon(QSystemTrayIcon):
    def __init__(self, app, parent=None):
        super().__init__(parent)
        self._app = app
        self.setIcon(_make_tray_icon())
        self.setToolTip("Translator")

        self._menu = QMenu()
        self._setup_menu()
        self.setContextMenu(self._menu)

    def _setup_menu(self):
        self._status_action = QAction("Translator 运行中")
        self._status_action.setEnabled(False)
        self._menu.addAction(self._status_action)

        self._menu.addSeparator()

        self._engine_label = QAction("引擎: 本地模型")
        self._engine_label.setEnabled(False)
        self._menu.addAction(self._engine_label)

        self._menu.addSeparator()

        self._settings_action = QAction("设置...")
        self._menu.addAction(self._settings_action)

        self._menu.addSeparator()

        self._quit_action = QAction("退出")
        self._menu.addAction(self._quit_action)

    def set_engine_status(self, engine: str):
        name = {"local": "本地模型", "api": "混元 API"}.get(engine, engine)
        self._engine_label.setText(f"引擎: {name}")

    def show_loading(self):
        self._status_action.setText("模型加载中...")

    def show_ready(self):
        self._status_action.setText("Translator 就绪")

    def show_error(self, msg: str):
        self._status_action.setText(f"错误: {msg}")
        self.showMessage("Translator", msg, QSystemTrayIcon.MessageIcon.Warning)
