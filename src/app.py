# src/app.py
import sys
import os
import threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from PySide6.QtWidgets import QApplication
from PySide6.QtCore import QTimer, QObject, Signal, Slot

from config import ConfigManager
from translator import TranslatorRouter, HunyuanMTTranslator, detect_language
from capture import CaptureManager
from ui.popup import PopupWindow
from ui.settings import SettingsWindow
from ui.tray import TrayIcon

MODEL_DOWNLOAD_URL = "https://huggingface.co/tencent/Hy-MT1.5-1.8B-2bit-GGUF"


class _Bridge(QObject):
    requested = Signal(str, int, int)
    show_popup = Signal(str, str, str, str, int, int)
    translation_done = Signal(str, str, str, str, int, int)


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
        self._translator_lock = threading.Lock()
        self._executor = ThreadPoolExecutor(max_workers=1)

        self._tray = TrayIcon(self._qapp)
        self._tray._settings_action.triggered.connect(self._open_settings)
        self._tray._quit_action.triggered.connect(self._quit)

        self._translator: TranslatorRouter | None = None
        self._capture: CaptureManager | None = None

        self._bridge = _Bridge()
        self._bridge.requested.connect(self._on_translate)
        self._bridge.show_popup.connect(self._show_popup)
        self._bridge.translation_done.connect(self._show_popup)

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
            err = translator._load_error or "未知错误"
            self._tray.show_error(f"模型加载失败: {err}")
            if "不存在" in str(err):
                self._bridge.show_popup.emit(
                    "", f"模型文件未找到\n\n请从 HuggingFace 下载 GGUF 模型：\n{MODEL_DOWNLOAD_URL}\n\n下载后放入 models/ 目录并重启应用",
                    "zh", "zh", 0, 0,
                )

    def _init_capture(self):
        hotkey = self._config.get("hotkey") or "ctrl+shift+q"
        self._capture = CaptureManager(hotkey=hotkey)

        def on_hotkey(text: str, x: int, y: int):
            self._bridge.requested.emit(text, x, y)

        self._capture.start(callback=on_hotkey)

    @Slot(str, int, int)
    def _on_translate(self, text: str, x: int, y: int):
        if not text.strip():
            self._show_popup("", "[未检测到文本内容]", "zh", "zh", x, y)
            return

        src_lang = detect_language(text)
        target_lang = self._config.get("target_lang") or "zh"

        if src_lang == target_lang:
            target_lang = "en" if src_lang == "zh" else "zh"

        bridge = self._bridge
        executor = self._executor
        lock = self._translator_lock
        translator = self._translator

        def run_translation():
            with lock:
                result = translator.translate(text, src_lang, target_lang)
            bridge.translation_done.emit(text, result, src_lang, target_lang, x, y)

        future = executor.submit(run_translation)

        def check_timeout():
            if not future.done():
                bridge.translation_done.emit(
                    text, "[翻译超时，请重试]", src_lang, target_lang, x, y,
                )
            else:
                try:
                    future.result(timeout=0)
                except Exception:
                    pass

        QTimer.singleShot(15000, check_timeout)

    @Slot(str, str, str, str, int, int)
    def _show_popup(self, original: str, translated: str, src: str, tgt: str, x: int, y: int):
        if self._popup is not None:
            self._popup.close()
            self._popup = None

        timeout_sec = self._config.get("popup_timeout") or 15
        popup = PopupWindow(timeout_ms=timeout_sec * 1000)
        popup.closed.connect(lambda: setattr(self, '_popup', None))
        popup.show_translation(original, translated, src, tgt, x, y)
        self._popup = popup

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

            def on_hotkey(text: str, x: int, y: int):
                self._bridge.requested.emit(text, x, y)

            self._capture.start(callback=on_hotkey)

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
