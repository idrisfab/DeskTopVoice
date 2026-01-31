"""
Settings manager for Sileti application.
Handles persistent storage of user preferences.
"""
import json
import os
from typing import Any, Dict, Optional
from pathlib import Path


DEFAULT_SETTINGS = {
    "voice": "Aria (US Female)",
    "speed": "1.0x",
    "volume": 0.8,
    "window_width": 700,
    "window_height": 550,
    "hotkey": "ctrl+alt+s",
    "hotkey_enabled": True,
    "stop_hotkey": "ctrl+alt+x",
    "stop_hotkey_enabled": True,
    "focus_on_hotkey": False,  # If False, plays in background without stealing focus
    "auto_detect_language": False,  # Auto-detect language and select matching voice
    "compact_view_enabled": False,  # Use compact glassmorphism view instead of main window
    "window_style": "acrylic",  # Window style: 'acrylic', 'mica', 'aero', 'normal'
    "synchronized_highlighting_enabled": True,  # Enable word-by-word highlighting during playback
}


class SettingsManager:
    def __init__(self, config_dir: Optional[str] = None):
        if config_dir is None:
            # Use AppData/Local on Windows
            app_data = os.environ.get("LOCALAPPDATA", os.path.expanduser("~"))
            config_dir = os.path.join(app_data, "Sileti")
        
        self._config_dir = Path(config_dir)
        self._config_file = self._config_dir / "settings.json"
        self._settings: Dict[str, Any] = {}
        
        self._ensure_config_dir()
        self._load()
    
    def _ensure_config_dir(self) -> None:
        """Create config directory if it doesn't exist."""
        self._config_dir.mkdir(parents=True, exist_ok=True)
    
    def _load(self) -> None:
        """Load settings from disk."""
        if self._config_file.exists():
            try:
                with open(self._config_file, "r", encoding="utf-8") as f:
                    self._settings = json.load(f)
            except (json.JSONDecodeError, IOError):
                self._settings = {}
        
        # Merge with defaults for any missing keys
        for key, default_value in DEFAULT_SETTINGS.items():
            if key not in self._settings:
                self._settings[key] = default_value
    
    def save(self) -> None:
        """Save settings to disk."""
        try:
            with open(self._config_file, "w", encoding="utf-8") as f:
                json.dump(self._settings, f, indent=2)
        except IOError as e:
            print(f"Warning: Could not save settings: {e}")
    
    def get(self, key: str, default: Any = None) -> Any:
        """Get a setting value."""
        return self._settings.get(key, default)
    
    def set(self, key: str, value: Any, auto_save: bool = True) -> None:
        """Set a setting value."""
        self._settings[key] = value
        if auto_save:
            self.save()
    
    def update(self, settings: Dict[str, Any], auto_save: bool = True) -> None:
        """Update multiple settings at once."""
        self._settings.update(settings)
        if auto_save:
            self.save()
    
    @property
    def voice(self) -> str:
        return self.get("voice", DEFAULT_SETTINGS["voice"])
    
    @voice.setter
    def voice(self, value: str) -> None:
        self.set("voice", value)
    
    @property
    def speed(self) -> str:
        return self.get("speed", DEFAULT_SETTINGS["speed"])
    
    @speed.setter
    def speed(self, value: str) -> None:
        self.set("speed", value)
    
    @property
    def volume(self) -> float:
        return self.get("volume", DEFAULT_SETTINGS["volume"])
    
    @volume.setter
    def volume(self, value: float) -> None:
        self.set("volume", value)
    
    @property
    def window_size(self) -> tuple:
        return (
            self.get("window_width", DEFAULT_SETTINGS["window_width"]),
            self.get("window_height", DEFAULT_SETTINGS["window_height"])
        )
    
    @window_size.setter
    def window_size(self, value: tuple) -> None:
        self.update({
            "window_width": value[0],
            "window_height": value[1]
        })
    
    @property
    def hotkey(self) -> str:
        return self.get("hotkey", DEFAULT_SETTINGS["hotkey"])
    
    @hotkey.setter
    def hotkey(self, value: str) -> None:
        self.set("hotkey", value)
    
    @property
    def hotkey_enabled(self) -> bool:
        return self.get("hotkey_enabled", DEFAULT_SETTINGS["hotkey_enabled"])
    
    @hotkey_enabled.setter
    def hotkey_enabled(self, value: bool) -> None:
        self.set("hotkey_enabled", value)
    
    @property
    def focus_on_hotkey(self) -> bool:
        return self.get("focus_on_hotkey", DEFAULT_SETTINGS["focus_on_hotkey"])
    
    @focus_on_hotkey.setter
    def focus_on_hotkey(self, value: bool) -> None:
        self.set("focus_on_hotkey", value)
    
    @property
    def stop_hotkey(self) -> str:
        return self.get("stop_hotkey", DEFAULT_SETTINGS["stop_hotkey"])
    
    @stop_hotkey.setter
    def stop_hotkey(self, value: str) -> None:
        self.set("stop_hotkey", value)
    
    @property
    def stop_hotkey_enabled(self) -> bool:
        return self.get("stop_hotkey_enabled", DEFAULT_SETTINGS["stop_hotkey_enabled"])
    
    @stop_hotkey_enabled.setter
    def stop_hotkey_enabled(self, value: bool) -> None:
        self.set("stop_hotkey_enabled", value)
    
    @property
    def auto_detect_language(self) -> bool:
        return self.get("auto_detect_language", DEFAULT_SETTINGS["auto_detect_language"])
    
    @auto_detect_language.setter
    def auto_detect_language(self, value: bool) -> None:
        self.set("auto_detect_language", value)
    
    @property
    def compact_view_enabled(self) -> bool:
        return self.get("compact_view_enabled", DEFAULT_SETTINGS["compact_view_enabled"])
    
    @compact_view_enabled.setter
    def compact_view_enabled(self, value: bool) -> None:
        self.set("compact_view_enabled", value)
    
    @property
    def window_style(self) -> str:
        return self.get("window_style", DEFAULT_SETTINGS["window_style"])
    
    @window_style.setter
    def window_style(self, value: str) -> None:
        self.set("window_style", value)
    
    @property
    def synchronized_highlighting_enabled(self) -> bool:
        return self.get("synchronized_highlighting_enabled", DEFAULT_SETTINGS["synchronized_highlighting_enabled"])
    
    @synchronized_highlighting_enabled.setter
    def synchronized_highlighting_enabled(self, value: bool) -> None:
        self.set("synchronized_highlighting_enabled", value)
