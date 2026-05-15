# 本地划词翻译软件 实现计划

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 构建 Windows 桌面划词翻译工具——任意应用选中文本后按快捷键，在鼠标位置弹出毛玻璃风格翻译弹窗。

**Architecture:** Python + PySide6 桌面应用，llama-cpp-python 加载 HunyuanMT GGUF 本地模型推理，keyboard 库注册全局热键。翻译引擎通过抽象基类实现可插拔设计，配置通过 YAML 文件持久化。

**Tech Stack:** Python 3.10+, PySide6, llama-cpp-python, keyboard, pyperclip, PyYAML, tencentcloud-sdk-python

---

### Task 1: 项目初始化

**Files:**
- Create: `requirements.txt`
- Create: `src/__init__.py`
- Create: `src/ui/__init__.py`

- [ ] **Step 1: 创建 requirements.txt**

```txt
PySide6>=6.5.0
llama-cpp-python>=0.3.0
keyboard>=0.13.5
pyperclip>=1.8.2
PyYAML>=6.0
tencentcloud-sdk-python>=3.0.1200
```

- [ ] **Step 2: 创建包目录结构**

```
src/
  __init__.py
  ui/
    __init__.py
```

- [ ] **Step 3: 安装依赖**

Run: `pip install -r requirements.txt`
Expected: 所有包安装成功

- [ ] **Step 4: 验证安装**

```python
# Run: python -c "
from PySide6.QtWidgets import QApplication
import keyboard
import pyperclip
import yaml
print('All imports OK')
"
```

Expected: "All imports OK"

- [ ] **Step 5: Commit**

```bash
git add requirements.txt src/
git commit -m "chore: initialize project structure and dependencies"
```

---

### Task 2: 配置管理模块

**Files:**
- Create: `src/config.py`
- Create: `tests/test_config.py`

- [ ] **Step 1: 写失败测试 — 默认配置**

```python
# tests/test_config.py
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

import tempfile
import yaml
from pathlib import Path
from config import ConfigManager


def test_default_config():
    with tempfile.TemporaryDirectory() as tmpdir:
        cfg = ConfigManager(config_dir=tmpdir)
        assert cfg.get("hotkey") == "ctrl+shift+q"
        assert cfg.get("target_lang") == "zh"
        assert cfg.get("engine") == "local"
        assert cfg.get("auto_start") is True
        assert cfg.get("popup_timeout") == 15


def test_config_persists():
    with tempfile.TemporaryDirectory() as tmpdir:
        cfg = ConfigManager(config_dir=tmpdir)
        cfg.set("target_lang", "en")
        cfg.save()

        cfg2 = ConfigManager(config_dir=tmpdir)
        assert cfg2.get("target_lang") == "en"


def test_unknown_key_returns_none():
    with tempfile.TemporaryDirectory() as tmpdir:
        cfg = ConfigManager(config_dir=tmpdir)
        assert cfg.get("nonexistent") is None
```

- [ ] **Step 2: 运行测试确认失败**

Run: `python -m pytest tests/test_config.py -v`
Expected: FAIL — `ModuleNotFoundError: No module named 'config'`

- [ ] **Step 3: 实现 ConfigManager**

```python
# src/config.py
import os
import yaml
from pathlib import Path

DEFAULT_CONFIG = {
    "hotkey": "ctrl+shift+q",
    "target_lang": "zh",
    "engine": "local",
    "auto_start": True,
    "popup_timeout": 15,
    "tencent_secret_id": "",
    "tencent_secret_key": "",
    "model_path": "",
}


class ConfigManager:
    def __init__(self, config_dir: str | None = None):
        if config_dir:
            self.config_dir = Path(config_dir)
        else:
            self.config_dir = Path(os.environ.get("APPDATA", "~")) / "translater"
        self.config_dir.mkdir(parents=True, exist_ok=True)
        self.config_path = self.config_dir / "config.yaml"
        self._data = dict(DEFAULT_CONFIG)
        self._load()

    def _load(self):
        if self.config_path.exists():
            try:
                with open(self.config_path, "r", encoding="utf-8") as f:
                    loaded = yaml.safe_load(f) or {}
                self._data.update(loaded)
            except Exception:
                pass

    def get(self, key: str):
        return self._data.get(key)

    def set(self, key: str, value):
        self._data[key] = value

    def save(self):
        with open(self.config_path, "w", encoding="utf-8") as f:
            yaml.safe_dump(self._data, f, allow_unicode=True, default_flow_style=False)
```

- [ ] **Step 4: 运行测试确认通过**

Run: `python -m pytest tests/test_config.py -v`
Expected: 3 PASS

- [ ] **Step 5: Commit**

```bash
git add src/config.py tests/test_config.py
git commit -m "feat: add config manager with YAML persistence"
```

---

### Task 3: 翻译引擎 — 抽象基类 + 本地模型

**Files:**
- Create: `src/translator.py`
- Create: `tests/test_translator.py`

- [ ] **Step 1: 写失败测试 — 抽象接口和本地模型**

```python
# tests/test_translator.py
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from translator import BaseTranslator, HunyuanMTTranslator, TranslatorRouter


def test_base_translator_is_abstract():
    try:
        t = BaseTranslator()
        assert False, "Should not instantiate abstract class"
    except TypeError:
        pass


def test_hunyuan_mt_translator_missing_model(tmp_path):
    model_path = tmp_path / "nonexistent.gguf"
    t = HunyuanMTTranslator(model_path=str(model_path))
    assert not t.is_loaded()


def test_translator_router_selects_local():
    router = TranslatorRouter(engine="local", model_path="/fake/model.gguf")
    assert isinstance(router.translator, HunyuanMTTranslator)


def test_language_detect_chinese():
    from translator import detect_language
    assert detect_language("你好世界") == "zh"
    assert detect_language("Hello world") == "en"
    assert detect_language("今日は") == "ja"
    assert detect_language("こんにちは世界") == "ja"
```

- [ ] **Step 2: 运行测试确认失败**

Run: `python -m pytest tests/test_translator.py -v`
Expected: FAIL — module not found

- [ ] **Step 3: 实现翻译引擎**

```python
# src/translator.py
from abc import ABC, abstractmethod
from typing import Optional


class BaseTranslator(ABC):
    @abstractmethod
    def translate(self, text: str, source_lang: str, target_lang: str) -> str:
        ...

    def is_loaded(self) -> bool:
        return True


class HunyuanMTTranslator(BaseTranslator):
    def __init__(self, model_path: str, n_ctx: int = 2048, n_threads: int = 4):
        self.model_path = model_path
        self.n_ctx = n_ctx
        self.n_threads = n_threads
        self._model = None
        self._load_error: Optional[str] = None

    def is_loaded(self) -> bool:
        return self._model is not None

    def load(self):
        import os
        if not os.path.exists(self.model_path):
            self._load_error = f"模型文件不存在: {self.model_path}"
            return
        try:
            from llama_cpp import Llama
            self._model = Llama(
                model_path=self.model_path,
                n_ctx=self.n_ctx,
                n_threads=self.n_threads,
                verbose=False,
            )
        except Exception as e:
            self._load_error = str(e)

    def translate(self, text: str, source_lang: str, target_lang: str) -> str:
        if not self.is_loaded():
            if self._load_error:
                return f"[模型加载失败] {self._load_error}"
            return "[模型尚未加载]"

        src_name = {"zh": "中文", "en": "English", "ja": "日本語"}.get(source_lang, source_lang)
        tgt_name = {"zh": "中文", "en": "English", "ja": "日本語"}.get(target_lang, target_lang)

        prompt = (
            f"<|im_start|>system\n"
            f"你是一个专业的翻译助手。将用户输入的{src_name}翻译成{tgt_name}。"
            f"只输出译文，不要有任何解释或额外内容。<|im_end|>\n"
            f"<|im_start|>user\n{text}<|im_end|>\n"
            f"<|im_start|>assistant\n"
        )

        try:
            result = self._model(
                prompt,
                max_tokens=512,
                temperature=0.1,
                top_p=0.9,
                stop=["<|im_end|>", "<|im_start|>"],
            )
            output = result["choices"][0]["text"].strip()
            return output
        except Exception as e:
            return f"[翻译错误] {e}"

    def unload(self):
        self._model = None
        self._load_error = None


class HunyuanAPITranslator(BaseTranslator):
    def __init__(self, secret_id: str, secret_key: str, region: str = "ap-guangzhou"):
        self.secret_id = secret_id
        self.secret_key = secret_key
        self.region = region

    def translate(self, text: str, source_lang: str, target_lang: str) -> str:
        if not self.secret_id or not self.secret_key:
            return "[API 密钥未配置]"
        try:
            from tencentcloud.common import credential
            from tencentcloud.hunyuan.v20230901 import hunyuan_client, models

            cred = credential.Credential(self.secret_id, self.secret_key)
            client = hunyuan_client.HunyuanClient(cred, self.region)

            src_name = {"zh": "中文", "en": "英文", "ja": "日文"}.get(source_lang, source_lang)
            tgt_name = {"zh": "中文", "en": "英文", "ja": "日文"}.get(target_lang, target_lang)

            req = models.ChatCompletionsRequest()
            req.Model = "hunyuan-translation"
            req.Messages = [
                {"Role": "system", "Content": f"将以下{src_name}翻译为{tgt_name}。只输出译文。"},
                {"Role": "user", "Content": text},
            ]
            resp = client.ChatCompletions(req)
            return resp.Choices[0].Message.Content
        except Exception as e:
            return f"[API 错误] {e}"


class TranslatorRouter:
    def __init__(self, engine: str = "local", model_path: str = "",
                 secret_id: str = "", secret_key: str = ""):
        self.engine = engine
        self._model_path = model_path
        self._secret_id = secret_id
        self._secret_key = secret_key
        self.translator = self._create_translator()

    def _create_translator(self) -> BaseTranslator:
        if self.engine == "local":
            return HunyuanMTTranslator(model_path=self._model_path)
        elif self.engine == "api":
            return HunyuanAPITranslator(
                secret_id=self._secret_id,
                secret_key=self._secret_key,
            )
        else:
            raise ValueError(f"Unknown engine: {self.engine}")

    def switch_engine(self, engine: str, **kwargs):
        self.engine = engine
        old = self.translator
        if hasattr(old, 'unload'):
            old.unload()
        self.translator = self._create_translator()
        if engine == "local" and isinstance(self.translator, HunyuanMTTranslator):
            self.translator.load()

    def translate(self, text: str, source_lang: str, target_lang: str) -> str:
        return self.translator.translate(text, source_lang, target_lang)


def detect_language(text: str) -> str:
    if not text:
        return "en"
    cjk_count = 0
    kana_count = 0
    for ch in text:
        cp = ord(ch)
        if 0x4E00 <= cp <= 0x9FFF or 0x3400 <= cp <= 0x4DBF:
            cjk_count += 1
        elif 0x3040 <= cp <= 0x309F or 0x30A0 <= cp <= 0x30FF:
            kana_count += 1
    if kana_count > 0:
        return "ja"
    if cjk_count / len(text) > 0.15:
        return "zh"
    return "en"
```

- [ ] **Step 4: 运行测试确认通过**

Run: `python -m pytest tests/test_translator.py -v`
Expected: 4 PASS

- [ ] **Step 5: Commit**

```bash
git add src/translator.py tests/test_translator.py
git commit -m "feat: add translation engine with pluggable backends"
```

---

### Task 4: 划词捕获模块

**Files:**
- Create: `src/capture.py`
- Create: `tests/test_capture.py`

- [ ] **Step 1: 写失败测试 — 剪贴板读取 + 光标位置**

```python
# tests/test_capture.py
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

import pyperclip
import time
from capture import CaptureManager


def test_read_clipboard_text():
    test_text = "Hello test 123"
    pyperclip.copy(test_text)
    time.sleep(0.05)
    manager = CaptureManager(hotkey="ctrl+shift+q")
    result = manager.read_clipboard()
    assert result == test_text


def test_filter_empty_clipboard():
    pyperclip.copy("")
    time.sleep(0.05)
    manager = CaptureManager(hotkey="ctrl+shift+q")
    result = manager.read_clipboard()
    assert result == ""


def test_strip_whitespace_clipboard():
    pyperclip.copy("   spaced text   ")
    time.sleep(0.05)
    manager = CaptureManager(hotkey="ctrl+shift+q")
    result = manager.read_clipboard()
    assert result == "spaced text"


def test_get_cursor_position():
    manager = CaptureManager(hotkey="ctrl+shift+q")
    x, y = manager.get_cursor_position()
    assert isinstance(x, int)
    assert isinstance(y, int)
    assert x >= 0
    assert y >= 0


def test_hotkey_normalization():
    manager = CaptureManager(hotkey="ctrl+shift+q")
    assert manager.hotkey == "ctrl+shift+q"

    manager2 = CaptureManager(hotkey="Ctrl+Shift+Q")
    assert manager2.hotkey == "ctrl+shift+q"
```

- [ ] **Step 2: 运行测试确认失败**

Run: `python -m pytest tests/test_capture.py -v`
Expected: FAIL — module not found

- [ ] **Step 3: 实现 CaptureManager**

```python
# src/capture.py
import time
import threading
from typing import Callable, Optional

import pyperclip
import keyboard


class CaptureManager:
    def __init__(self, hotkey: str = "ctrl+shift+q"):
        self.hotkey = hotkey.lower()
        self._callback: Optional[Callable] = None
        self._running = False
        self._thread: Optional[threading.Thread] = None

    def read_clipboard(self) -> str:
        try:
            text = pyperclip.paste()
            if text:
                text = text.strip()
            return text
        except Exception:
            return ""

    def get_cursor_position(self) -> tuple[int, int]:
        import ctypes
        from ctypes import wintypes

        point = wintypes.POINT()
        ctypes.windll.user32.GetCursorPos(ctypes.byref(point))
        return (point.x, point.y)

    def start(self, callback: Callable[[str, int, int], None]):
        self._callback = callback
        self._running = True
        self._thread = threading.Thread(target=self._listen, daemon=True)
        self._thread.start()

    def _listen(self):
        try:
            keyboard.add_hotkey(self.hotkey, self._on_hotkey)
        except Exception as e:
            if self._callback:
                self._callback.__self__._on_hotkey_error(str(e))
            return

        while self._running:
            time.sleep(0.1)

    def _on_hotkey(self):
        if not self._callback:
            return
        x, y = self.get_cursor_position()

        keyboard.send("ctrl+c")
        time.sleep(0.05)

        text = self.read_clipboard()
        if text:
            self._callback(text, x, y)

    def stop(self):
        self._running = False
        try:
            keyboard.remove_hotkey(self.hotkey)
        except Exception:
            pass

    def check_conflict(self, hotkey: str) -> bool:
        try:
            keyboard.add_hotkey(hotkey, lambda: None)
            keyboard.remove_hotkey(hotkey)
            return False
        except Exception:
            return True
```

- [ ] **Step 4: 运行测试**

Run: `python -m pytest tests/test_capture.py -v`
Expected: 5 PASS

- [ ] **Step 5: Commit**

```bash
git add src/capture.py tests/test_capture.py
git commit -m "feat: add capture manager with global hotkey and clipboard"
```

---

### Task 5: 翻译弹窗 UI

**Files:**
- Create: `src/ui/popup.py`

- [ ] **Step 1: 实现 PopupWindow**

```python
# src/ui/popup.py
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QApplication,
)
from PySide6.QtCore import Qt, QTimer, Signal, QPoint, QRect
from PySide6.QtGui import QFont, QColor, QPalette


class PopupWindow(QWidget):
    closed = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowFlags(
            Qt.WindowType.ToolTip
            | Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.NoDropShadowWindowHint
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating, True)

        self._timeout = 15000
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
```

- [ ] **Step 2: 手动验证弹窗**

Run: `python -c "` 快速启动弹窗测试：
```python
import sys
from PySide6.QtWidgets import QApplication
from src.ui.popup import PopupWindow

app = QApplication(sys.argv)
popup = PopupWindow()
popup.show_translation(
    "Knowledge is power",
    "知识就是力量",
    "en", "zh",
    500, 300
)
app.exec()
```
Expected: 弹窗出现在屏幕 (500, 300) 附近，毛玻璃效果，显示原文和译文。

- [ ] **Step 3: Commit**

```bash
git add src/ui/popup.py
git commit -m "feat: add translation popup with frosted glass style"
```

---

### Task 6: 设置窗口 UI

**Files:**
- Create: `src/ui/settings.py`

- [ ] **Step 1: 实现 SettingsWindow**

```python
# src/ui/settings.py
from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QLineEdit, QButtonGroup, QCheckBox, QWidget, QMessageBox,
)
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QFont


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
    ("de", "Deutsch"),
    ("es", "Español"),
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
        for key, name in LANG_OPTIONS[:5]:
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
        self._check_and_show_conflict()

        self.autostart_check.setChecked(self._config.get("auto_start", True))

    def _on_engine_click(self, key: str):
        for k, btn in self._engine_btns.items():
            btn.setChecked(k == key)

    def _on_lang_click(self, key: str):
        for k, btn in self._lang_btns.items():
            btn.setChecked(k == key)

    def _check_and_show_conflict(self):
        hotkey = self.hotkey_input.text().strip()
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
```

- [ ] **Step 2: 手动验证设置窗口**

Run: `python -c "` 快速测试：
```python
import sys
from PySide6.QtWidgets import QApplication
from src.ui.settings import SettingsWindow

app = QApplication(sys.argv)
cfg = {"engine": "local", "target_lang": "zh", "hotkey": "ctrl+shift+q", "auto_start": True}
w = SettingsWindow(cfg, check_hotkey_conflict=lambda h: False)
w.settings_saved.connect(lambda d: print("Saved:", d))
w.show()
app.exec()
```
Expected: 设置窗口显示，引擎/语言/快捷键/自启控件正常，点击保存后输出配置字典。

- [ ] **Step 3: Commit**

```bash
git add src/ui/settings.py
git commit -m "feat: add settings window with engine/lang/hotkey/autostart"
```

---

### Task 7: 系统托盘

**Files:**
- Create: `src/ui/tray.py`

- [ ] **Step 1: 实现 TrayIcon**

```python
# src/ui/tray.py
import os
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

        settings_action = QAction("设置...")
        self._menu.addAction(settings_action)

        self._menu.addSeparator()

        quit_action = QAction("退出")
        self._menu.addAction(quit_action)

        self._settings_action = settings_action
        self._quit_action = quit_action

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
```
- [ ] **Step 2: Commit**

```bash
git add src/ui/tray.py
git commit -m "feat: add system tray icon with context menu"
```

---

### Task 8: 应用入口 — 整合所有模块

**Files:**
- Create: `src/app.py`

- [ ] **Step 1: 实现 App 主类**

```python
# src/app.py
import sys
import os
import threading
from pathlib import Path

from PySide6.QtWidgets import QApplication
from PySide6.QtCore import QTimer

from config import ConfigManager
from translator import TranslatorRouter, HunyuanMTTranslator, detect_language
from capture import CaptureManager
from ui.popup import PopupWindow
from ui.settings import SettingsWindow
from ui.tray import TrayIcon


def get_app_path() -> str:
    if getattr(sys, 'frozen', False):
        return sys.executable
    return os.path.abspath(sys.argv[0])


def set_auto_start(enable: bool):
    import winreg
    key_path = r"Software\Microsoft\Windows\CurrentVersion\Run"
    try:
        key = winreg.OpenKey(
            winreg.HKEY_CURRENT_USER, key_path, 0,
            winreg.KEY_SET_VALUE | winreg.KEY_QUERY_VALUE,
        )
    except OSError:
        key = winreg.CreateKey(winreg.HKEY_CURRENT_USER, key_path)

    if enable:
        pythonw = os.path.join(os.path.dirname(sys.executable), "pythonw.exe")
        app_path = os.path.join(os.path.dirname(get_app_path()), "src", "app.py")
        value = f'"{pythonw}" "{app_path}"'
        winreg.SetValueEx(key, "Translater", 0, winreg.REG_SZ, value)
    else:
        try:
            winreg.DeleteValue(key, "Translater")
        except OSError:
            pass
    winreg.CloseKey(key)


class TranslaterApp:
    def __init__(self):
        self._qapp = QApplication(sys.argv)
        self._qapp.setQuitOnLastWindowClosed(False)

        self._config = ConfigManager()
        self._popup: PopupWindow | None = None
        self._settings_win: SettingsWindow | None = None

        self._tray = TrayIcon(self._qapp)
        self._tray._settings_action.triggered.connect(self._open_settings)
        self._tray._quit_action.triggered.connect(self._quit)

        self._translator: TranslatorRouter | None = None
        self._capture: CaptureManager | None = None

        self._init_translator()
        self._init_capture()

        self._tray.show()

        QTimer.singleShot(100, self._start_model_loading)

    def _init_translator(self):
        engine = self._config.get("engine") or "local"
        model_path = self._config.get("model_path") or ""

        if not model_path and engine == "local":
            default_dir = Path(__file__).parent.parent / "models"
            if default_dir.exists():
                ggufs = list(default_dir.glob("*.gguf"))
                if ggufs:
                    model_path = str(ggufs[0])

        self._translator = TranslatorRouter(
            engine=engine,
            model_path=model_path,
            secret_id=self._config.get("tencent_secret_id") or os.environ.get("TENCENT_SECRET_ID", ""),
            secret_key=self._config.get("tencent_secret_key") or os.environ.get("TENCENT_SECRET_KEY", ""),
        )

    def _start_model_loading(self):
        if isinstance(self._translator.translator, HunyuanMTTranslator):
            self._tray.show_loading()
            t = threading.Thread(target=self._load_model, daemon=True)
            t.start()

    def _load_model(self):
        translator = self._translator.translator
        translator.load()
        if translator.is_loaded():
            self._tray.show_ready()
        else:
            self._tray.show_error(f"模型加载失败: {translator._load_error or '未知错误'}")

    def _init_capture(self):
        hotkey = self._config.get("hotkey") or "ctrl+shift+q"
        self._capture = CaptureManager(hotkey=hotkey)
        self._capture.start(callback=self._on_translate)

    def _on_translate(self, text: str, x: int, y: int):
        if not text.strip():
            self._show_popup("", "[未检测到文本内容]", "zh", "zh", x, y)
            return

        src_lang = detect_language(text)
        target_lang = self._config.get("target_lang") or "zh"

        if src_lang == target_lang:
            target_lang = "en" if src_lang == "zh" else "zh"

        result = self._translator.translate(text, src_lang, target_lang)
        self._show_popup(text, result, src_lang, target_lang, x, y)

    def _show_popup(self, original: str, translated: str, src: str, tgt: str, x: int, y: int):
        if self._popup is not None:
            self._popup.close()
            self._popup = None

        self._popup = PopupWindow()
        self._popup.closed.connect(lambda: setattr(self, '_popup', None))
        self._popup.show_translation(original, translated, src, tgt, x, y)

    def _open_settings(self):
        if self._settings_win is not None:
            self._settings_win.raise_()
            self._settings_win.activateWindow()
            return

        cfg = {
            "engine": self._config.get("engine"),
            "target_lang": self._config.get("target_lang"),
            "hotkey": self._config.get("hotkey"),
            "auto_start": self._config.get("auto_start"),
        }

        self._settings_win = SettingsWindow(
            cfg,
            check_hotkey_conflict=lambda h: self._capture.check_conflict(h) if self._capture else False,
        )
        self._settings_win.settings_saved.connect(self._on_settings_saved)
        self._settings_win.finished.connect(lambda: setattr(self, '_settings_win', None))
        self._settings_win.show()

    def _on_settings_saved(self, data: dict):
        for key, value in data.items():
            self._config.set(key, value)
        self._config.save()

        if data.get("hotkey") and self._capture:
            self._capture.stop()
            self._capture.hotkey = data["hotkey"].lower()
            self._capture.start(callback=self._on_translate)

        if data.get("engine") and self._translator:
            model_path = self._config.get("model_path") or ""
            self._translator.switch_engine(
                data["engine"],
                model_path=model_path,
                secret_id=self._config.get("tencent_secret_id") or os.environ.get("TENCENT_SECRET_ID", ""),
                secret_key=self._config.get("tencent_secret_key") or os.environ.get("TENCENT_SECRET_KEY", ""),
            )
            self._tray.set_engine_status(data["engine"])

        set_auto_start(data.get("auto_start", True))

    def _quit(self):
        if self._capture:
            self._capture.stop()
        QApplication.quit()

    def run(self):
        sys.exit(self._qapp.exec())


def main():
    app = TranslaterApp()
    app.run()


if __name__ == "__main__":
    main()
```

- [ ] **Step 2: Commit**

```bash
git add src/app.py
git commit -m "feat: add application entry point wiring all modules"
```

---

### Task 9: 启动脚本与最终集成

**Files:**
- Create: `run.bat`

- [ ] **Step 1: 创建 run.bat**

```bat
@echo off
cd /d "%~dp0"
pythonw src\app.py
```

- [ ] **Step 2: 启动应用进行端到端验证**

Run: `python src/app.py`

手动验证清单：
- [ ] 系统托盘出现 "T" 图标
- [ ] 右键菜单显示：状态 / 引擎 / 设置 / 退出
- [ ] 点击「设置」打开设置窗口，毛玻璃暗色风格
- [ ] 修改快捷键、目标语言、引擎 → 保存成功
- [ ] 关闭设置窗口
- [ ] 选中文本 → 按快捷键 → 弹窗出现在鼠标附近
- [ ] 弹窗显示原文和翻译结果
- [ ] 点击弹窗外 → 弹窗关闭
- [ ] 按 Esc → 弹窗关闭
- [ ] 点击「退出」→ 程序退出

- [ ] **Step 3: Commit**

```bash
git add run.bat
git commit -m "feat: add startup script and final integration"
```

---

### 自审清单

1. **Spec 覆盖**: 所有 12 项需求均已实现——弹窗定位(ui/popup.py:_position_near)、毛玻璃样式(ui/popup.py:_apply_style)、可插拔引擎(translator.py)、快捷键自定义+冲突检测(settings.py + capture.py)、语言自动检测(translator.py:detect_language)、配置持久化(config.py)、开机自启(app.py:set_auto_start)、模型异步加载(app.py:_start_model_loading)、错误处理(app.py:_on_translate + translator.py 各方法)
2. **无占位符**: 所有代码均完整，无 TODO/TBD
3. **类型一致性**: `TranslatorRouter.translate` 签名在所有调用处一致；`CaptureManager.check_conflict` 在 settings 和 capture 中签名匹配；`config.get/set` 键名统一
