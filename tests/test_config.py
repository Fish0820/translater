import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

import tempfile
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


def test_corrupt_config_falls_back_to_defaults():
    with tempfile.TemporaryDirectory() as tmpdir:
        config_path = Path(tmpdir) / "config.yaml"
        config_path.write_text("{{{ invalid yaml!!!", encoding="utf-8")
        cfg = ConfigManager(config_dir=tmpdir)
        assert cfg.get("hotkey") == "ctrl+shift+q"
