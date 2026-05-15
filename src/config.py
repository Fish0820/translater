import os
import sys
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
            except Exception as e:
                print(f"Warning: failed to load config from {self.config_path}: {e}",
                      file=sys.stderr)

    def get(self, key: str):
        return self._data.get(key)

    def set(self, key: str, value):
        self._data[key] = value

    def save(self):
        with open(self.config_path, "w", encoding="utf-8") as f:
            yaml.safe_dump(self._data, f, allow_unicode=True, default_flow_style=False)
