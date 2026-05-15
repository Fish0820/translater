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
