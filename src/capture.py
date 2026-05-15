import sys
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
            print(f"Failed to register hotkey {self.hotkey}: {e}", file=sys.stderr)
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
        registered = False
        try:
            keyboard.add_hotkey(hotkey, lambda: None)
            registered = True
            return False
        except Exception:
            return True
        finally:
            if registered:
                try:
                    keyboard.remove_hotkey(hotkey)
                except Exception:
                    pass
