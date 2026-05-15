# src/ui/popup.py
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QApplication,
)
from PySide6.QtCore import Qt, QTimer, Signal, QPoint, QRect
from PySide6.QtGui import QFont, QColor, QPalette


class PopupWindow(QWidget):
    closed = Signal()

    def __init__(self, timeout_ms: int = 15000, parent=None):
        super().__init__(parent)
        self.setWindowFlags(
            Qt.WindowType.ToolTip
            | Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.NoDropShadowWindowHint
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating, True)

        self._timeout = timeout_ms
        self._timer = QTimer(self)
        self._timer.setSingleShot(True)
        self._timer.timeout.connect(self.close)

        self._setup_ui()
        self._apply_style()

    def _setup_ui(self):
        self.setFixedWidth(400)
        self.setMinimumHeight(80)

        container = QWidget(self)
        container.setObjectName("container")
        layout = QVBoxLayout(container)
        layout.setContentsMargins(16, 12, 16, 12)
        layout.setSpacing(8)

        header = QHBoxLayout()
        header.setSpacing(6)

        self.src_label = QLabel("EN")
        self.src_label.setObjectName("srcTag")
        self.src_label.setFixedHeight(20)

        arrow = QLabel("→")
        arrow.setObjectName("arrow")

        self.tgt_label = QLabel("中文")
        self.tgt_label.setObjectName("tgtTag")
        self.tgt_label.setFixedHeight(20)

        header.addWidget(self.src_label)
        header.addWidget(arrow)
        header.addWidget(self.tgt_label)
        header.addStretch()

        close_btn = QPushButton("×")
        close_btn.setObjectName("closeBtn")
        close_btn.setFixedSize(20, 20)
        close_btn.clicked.connect(self.close)
        header.addWidget(close_btn)

        layout.addLayout(header)

        self.original_text = QLabel("")
        self.original_text.setObjectName("originalText")
        self.original_text.setWordWrap(True)
        self.original_text.setMaximumHeight(60)
        layout.addWidget(self.original_text)

        self.translated_text = QLabel("")
        self.translated_text.setObjectName("translatedText")
        self.translated_text.setWordWrap(True)
        layout.addWidget(self.translated_text)

        footer = QHBoxLayout()
        footer.setSpacing(6)
        footer.addStretch()

        copy_btn = QPushButton("复制")
        copy_btn.setObjectName("copyBtn")
        copy_btn.setFixedSize(48, 26)
        copy_btn.clicked.connect(self._copy_translation)
        footer.addWidget(copy_btn)

        layout.addLayout(footer)
        self.setLayout(layout)

        vbox = QVBoxLayout(self)
        vbox.setContentsMargins(0, 0, 0, 0)
        vbox.addWidget(container)

    def _apply_style(self):
        self.setStyleSheet("""
            #container {
                background: rgba(30, 30, 50, 0.82);
                border: 1px solid rgba(255, 255, 255, 0.08);
                border-radius: 12px;
            }
            #srcTag, #tgtTag {
                background: rgba(59, 130, 246, 0.25);
                color: #93c5fd;
                padding: 2px 10px;
                border-radius: 10px;
                font-size: 11px;
                font-weight: 600;
                border: 1px solid rgba(59, 130, 246, 0.2);
            }
            #arrow {
                color: rgba(255, 255, 255, 0.4);
                font-size: 12px;
            }
            #closeBtn {
                background: transparent;
                color: rgba(255, 255, 255, 0.4);
                border: none;
                font-size: 16px;
                padding: 0;
            }
            #closeBtn:hover {
                color: rgba(255, 255, 255, 0.8);
            }
            #originalText {
                color: rgba(255, 255, 255, 0.55);
                font-size: 12px;
                padding: 8px 10px;
                background: rgba(255, 255, 255, 0.03);
                border-radius: 8px;
                border-left: 2px solid rgba(59, 130, 246, 0.5);
            }
            #translatedText {
                color: rgba(255, 255, 255, 0.9);
                font-size: 14px;
                line-height: 1.5;
                padding: 4px 6px;
            }
            #copyBtn {
                background: rgba(255, 255, 255, 0.06);
                color: rgba(255, 255, 255, 0.6);
                border: 1px solid rgba(255, 255, 255, 0.1);
                border-radius: 10px;
                font-size: 11px;
            }
            #copyBtn:hover {
                background: rgba(255, 255, 255, 0.12);
                color: rgba(255, 255, 255, 0.85);
            }
        """)

    def show_translation(self, original: str, translated: str, src_lang: str, tgt_lang: str,
                         cursor_x: int, cursor_y: int):
        lang_names = {"zh": "中文", "en": "EN", "ja": "日本語"}
        self.src_label.setText(lang_names.get(src_lang, src_lang.upper()))
        self.tgt_label.setText(lang_names.get(tgt_lang, tgt_lang.upper()))
        self.original_text.setText(original[:500])
        self.translated_text.setText(translated)

        self.adjustSize()
        self._position_near(cursor_x, cursor_y)

        self.show()
        self._timer.start(self._timeout)

    def _position_near(self, x: int, y: int):
        screen = QApplication.screenAt(QPoint(x, y))
        if screen is None:
            screen = QApplication.primaryScreen()
        screen_rect = screen.availableGeometry()

        pw = self.width()
        ph = self.height()

        pos_x = x
        pos_y = y + 20

        if pos_x + pw > screen_rect.right():
            pos_x = screen_rect.right() - pw - 8
        if pos_x < screen_rect.left():
            pos_x = screen_rect.left() + 8

        if pos_y + ph > screen_rect.bottom():
            pos_y = y - ph - 8
            if pos_y < screen_rect.top():
                pos_y = screen_rect.top() + 8

        self.move(pos_x, pos_y)

    def _copy_translation(self):
        from PySide6.QtWidgets import QApplication as QApp
        clipboard = QApp.clipboard()
        clipboard.setText(self.translated_text.text())

    def focusOutEvent(self, event):
        self.close()
        super().focusOutEvent(event)

    def keyPressEvent(self, event):
        if event.key() == Qt.Key.Key_Escape:
            self.close()
        super().keyPressEvent(event)

    def closeEvent(self, event):
        self._timer.stop()
        self.closed.emit()
        super().closeEvent(event)
