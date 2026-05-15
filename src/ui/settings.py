# src/ui/settings.py
from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QLineEdit, QCheckBox, QWidget, QMessageBox,
)
from PySide6.QtCore import Qt, Signal


ENGINE_OPTIONS = [
    ("local", "本地模型"),
    ("api", "混元 API"),
]

LANG_OPTIONS = [
    ("zh", "中文"),
    ("en", "English"),
    ("ja", "日本語"),
    ("ko", "한국어"),
    ("fr", "Français"),
]


class SettingsWindow(QDialog):
    settings_saved = Signal(dict)

    def __init__(self, config: dict, check_hotkey_conflict, parent=None):
        super().__init__(parent)
        self._config = config
        self._check_conflict = check_hotkey_conflict
        self._engine_btns = {}
        self._lang_btns = {}
        self.setWindowTitle("Translator 设置")
        self.setFixedSize(440, 380)
        self.setWindowFlags(
            Qt.WindowType.Dialog
            | Qt.WindowType.WindowCloseButtonHint
            | Qt.WindowType.WindowTitleHint
        )
        self._setup_ui()
        self._apply_style()
        self._load_config()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 20, 24, 20)
        layout.setSpacing(16)

        title = QLabel("设置")
        title.setObjectName("settingsTitle")
        layout.addWidget(title)

        layout.addWidget(self._make_engine_section())
        layout.addWidget(self._make_lang_section())
        layout.addWidget(self._make_hotkey_section())
        layout.addWidget(self._make_autostart_section())
        layout.addStretch()

        btn_row = QHBoxLayout()
        btn_row.addStretch()

        cancel_btn = QPushButton("取消")
        cancel_btn.setObjectName("cancelBtn")
        cancel_btn.clicked.connect(self.reject)
        btn_row.addWidget(cancel_btn)

        save_btn = QPushButton("保存")
        save_btn.setObjectName("saveBtn")
        save_btn.clicked.connect(self._on_save)
        btn_row.addWidget(save_btn)

        layout.addLayout(btn_row)

    def _make_engine_section(self) -> QWidget:
        w = QWidget()
        layout = QVBoxLayout(w)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(6)

        label = QLabel("翻译引擎")
        label.setObjectName("sectionLabel")
        layout.addWidget(label)

        row = QHBoxLayout()
        row.setSpacing(8)
        for key, name in ENGINE_OPTIONS:
            btn = QPushButton(name)
            btn.setObjectName("engineBtn")
            btn.setCheckable(True)
            btn.setFixedHeight(30)
            btn.clicked.connect(lambda checked, k=key: self._on_engine_click(k))
            self._engine_btns[key] = btn
            row.addWidget(btn)
        row.addStretch()
        layout.addLayout(row)
        return w

    def _make_lang_section(self) -> QWidget:
        w = QWidget()
        layout = QVBoxLayout(w)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(6)

        label = QLabel("目标语言")
        label.setObjectName("sectionLabel")
        layout.addWidget(label)

        row = QHBoxLayout()
        row.setSpacing(8)
        for key, name in LANG_OPTIONS:
            btn = QPushButton(name)
            btn.setObjectName("langBtn")
            btn.setCheckable(True)
            btn.setFixedHeight(30)
            btn.clicked.connect(lambda checked, k=key: self._on_lang_click(k))
            self._lang_btns[key] = btn
            row.addWidget(btn)
        row.addStretch()
        layout.addLayout(row)
        return w

    def _make_hotkey_section(self) -> QWidget:
        w = QWidget()
        layout = QVBoxLayout(w)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(6)

        label = QLabel("快捷键")
        label.setObjectName("sectionLabel")
        layout.addWidget(label)

        row = QHBoxLayout()
        row.setSpacing(8)
        self.hotkey_input = QLineEdit()
        self.hotkey_input.setObjectName("hotkeyInput")
        self.hotkey_input.setFixedWidth(180)
        self.hotkey_input.setFixedHeight(30)
        self.hotkey_input.textChanged.connect(self._on_hotkey_changed)
        row.addWidget(self.hotkey_input)

        self.hotkey_status = QLabel("")
        self.hotkey_status.setObjectName("hotkeyStatus")
        row.addWidget(self.hotkey_status)
        row.addStretch()

        layout.addLayout(row)
        return w

    def _make_autostart_section(self) -> QWidget:
        w = QWidget()
        layout = QHBoxLayout(w)
        layout.setContentsMargins(0, 0, 0, 0)

        label = QLabel("开机自启")
        label.setObjectName("sectionLabel")
        layout.addWidget(label)

        layout.addStretch()
        self.autostart_check = QCheckBox()
        self.autostart_check.setObjectName("autoStartCheck")
        self.autostart_check.setText("已启用" if self._config.get("auto_start") else "已禁用")
        self.autostart_check.toggled.connect(
            lambda checked: self.autostart_check.setText("已启用" if checked else "已禁用")
        )
        layout.addWidget(self.autostart_check)
        return w

    def _load_config(self):
        engine = self._config.get("engine", "local")
        if engine in self._engine_btns:
            self._engine_btns[engine].setChecked(True)

        lang = self._config.get("target_lang", "zh")
        if lang in self._lang_btns:
            self._lang_btns[lang].setChecked(True)

        self.hotkey_input.setText(self._config.get("hotkey", "ctrl+shift+q"))
        self.autostart_check.setChecked(self._config.get("auto_start", True))

    def _on_engine_click(self, key: str):
        for k, btn in self._engine_btns.items():
            btn.setChecked(k == key)

    def _on_lang_click(self, key: str):
        for k, btn in self._lang_btns.items():
            btn.setChecked(k == key)

    def _on_hotkey_changed(self):
        hotkey = self.hotkey_input.text().strip()
        if not hotkey:
            self.hotkey_status.setText("")
            return
        if self._check_conflict and self._check_conflict(hotkey):
            self.hotkey_status.setText("⚠ 冲突")
            self.hotkey_status.setStyleSheet("color: #f59e0b; font-size: 11px;")
        else:
            self.hotkey_status.setText("✓ 可用")
            self.hotkey_status.setStyleSheet("color: #10b981; font-size: 11px;")

    def _on_save(self):
        hotkey = self.hotkey_input.text().strip().lower()
        if not hotkey:
            QMessageBox.warning(self, "错误", "快捷键不能为空")
            return

        if self._check_conflict and self._check_conflict(hotkey):
            reply = QMessageBox.question(
                self, "快捷键冲突",
                f"快捷键 {hotkey} 已被占用，确定使用吗？",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            )
            if reply != QMessageBox.StandardButton.Yes:
                return

        engine = "local"
        for k, btn in self._engine_btns.items():
            if btn.isChecked():
                engine = k

        target_lang = "zh"
        for k, btn in self._lang_btns.items():
            if btn.isChecked():
                target_lang = k

        result = {
            "hotkey": hotkey,
            "engine": engine,
            "target_lang": target_lang,
            "auto_start": self.autostart_check.isChecked(),
        }
        self.settings_saved.emit(result)
        self.accept()

    def _apply_style(self):
        self.setStyleSheet("""
            QDialog {
                background: #1a1a2e;
                color: #e5e7eb;
            }
            #settingsTitle {
                font-size: 16px;
                font-weight: 700;
                color: rgba(255, 255, 255, 0.9);
                margin-bottom: 4px;
            }
            #sectionLabel {
                font-size: 11px;
                color: rgba(255, 255, 255, 0.45);
                text-transform: uppercase;
                letter-spacing: 0.5px;
            }
            #engineBtn, #langBtn {
                background: transparent;
                color: rgba(255, 255, 255, 0.5);
                border: 1px solid rgba(255, 255, 255, 0.08);
                border-radius: 6px;
                padding: 4px 14px;
                font-size: 12px;
            }
            #engineBtn:checked, #langBtn:checked {
                background: rgba(59, 130, 246, 0.25);
                color: #93c5fd;
                border: 1px solid rgba(59, 130, 246, 0.2);
            }
            #engineBtn:hover, #langBtn:hover {
                background: rgba(255, 255, 255, 0.05);
                color: rgba(255, 255, 255, 0.7);
            }
            #engineBtn:checked:hover, #langBtn:checked:hover {
                background: rgba(59, 130, 246, 0.3);
            }
            #hotkeyInput {
                background: rgba(255, 255, 255, 0.06);
                border: 1px solid rgba(255, 255, 255, 0.1);
                border-radius: 6px;
                padding: 4px 10px;
                color: rgba(255, 255, 255, 0.85);
                font-size: 12px;
                font-family: "Consolas", monospace;
            }
            #hotkeyInput:focus {
                border-color: rgba(59, 130, 246, 0.4);
            }
            #autoStartCheck {
                color: rgba(255, 255, 255, 0.7);
            }
            #autoStartCheck::indicator {
                width: 16px;
                height: 16px;
                border-radius: 4px;
                border: 1px solid rgba(255, 255, 255, 0.2);
                background: transparent;
            }
            #autoStartCheck::indicator:checked {
                background: #10b981;
                border-color: #10b981;
            }
            #saveBtn {
                background: rgba(59, 130, 246, 0.35);
                color: #93c5fd;
                border: 1px solid rgba(59, 130, 246, 0.25);
                border-radius: 8px;
                padding: 6px 20px;
                font-size: 12px;
            }
            #saveBtn:hover {
                background: rgba(59, 130, 246, 0.5);
                color: white;
            }
            #cancelBtn {
                background: transparent;
                color: rgba(255, 255, 255, 0.4);
                border: 1px solid rgba(255, 255, 255, 0.08);
                border-radius: 8px;
                padding: 6px 20px;
                font-size: 12px;
            }
            #cancelBtn:hover {
                background: rgba(255, 255, 255, 0.05);
                color: rgba(255, 255, 255, 0.7);
            }
        """)
