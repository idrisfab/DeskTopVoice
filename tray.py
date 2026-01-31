"""
System tray functionality for Sileti application.
Handles minimize-to-tray and tray context menu.
"""
import threading
from typing import Callable, Optional
import pystray
from PIL import Image
import os


class SystemTray:
    def __init__(
        self,
        icon_path: Optional[str] = None,
        on_show: Optional[Callable] = None,
        on_quit: Optional[Callable] = None,
        on_speak_clipboard: Optional[Callable] = None,
        on_play_pause: Optional[Callable] = None,
        on_hotkey_toggle: Optional[Callable] = None,
        on_focus_toggle: Optional[Callable] = None,
        on_change_hotkey: Optional[Callable] = None,
        on_auto_detect_toggle: Optional[Callable] = None,
        on_stop_hotkey_toggle: Optional[Callable] = None,
        on_change_stop_hotkey: Optional[Callable] = None,
        on_compact_view_toggle: Optional[Callable] = None,
        on_sync_highlight_toggle: Optional[Callable] = None,
        get_hotkey_enabled: Optional[Callable] = None,
        get_stop_hotkey_enabled: Optional[Callable] = None,
        get_stop_hotkey_text: Optional[Callable] = None,
        get_focus_enabled: Optional[Callable] = None,
        get_hotkey_text: Optional[Callable] = None,
        get_is_playing: Optional[Callable] = None,
        get_auto_detect_enabled: Optional[Callable] = None,
        is_auto_detect_available: Optional[Callable] = None,
        get_compact_view_enabled: Optional[Callable] = None,
        get_sync_highlight_enabled: Optional[Callable] = None,
    ):
        self._on_show = on_show
        self._on_quit = on_quit
        self._on_speak_clipboard = on_speak_clipboard
        self._on_play_pause = on_play_pause
        self._on_hotkey_toggle = on_hotkey_toggle
        self._on_focus_toggle = on_focus_toggle
        self._on_change_hotkey = on_change_hotkey
        self._on_auto_detect_toggle = on_auto_detect_toggle
        self._on_stop_hotkey_toggle = on_stop_hotkey_toggle
        self._on_change_stop_hotkey = on_change_stop_hotkey
        self._on_compact_view_toggle = on_compact_view_toggle
        self._on_sync_highlight_toggle = on_sync_highlight_toggle
        self._get_hotkey_enabled = get_hotkey_enabled
        self._get_stop_hotkey_enabled = get_stop_hotkey_enabled
        self._get_stop_hotkey_text = get_stop_hotkey_text
        self._get_auto_detect_enabled = get_auto_detect_enabled
        self._is_auto_detect_available = is_auto_detect_available
        self._get_compact_view_enabled = get_compact_view_enabled
        self._get_sync_highlight_enabled = get_sync_highlight_enabled
        self._get_focus_enabled = get_focus_enabled
        self._get_hotkey_text = get_hotkey_text
        self._get_is_playing = get_is_playing
        self._icon: Optional[pystray.Icon] = None
        self._thread: Optional[threading.Thread] = None
        
        # Load or create icon
        self._image = None
        print(f"[Tray] Attempting to load icon from: {icon_path}")
        if icon_path:
            if os.path.exists(icon_path):
                try:
                    self._image = Image.open(icon_path)
                    print(f"[Tray] Loaded icon successfully: {self._image.size}, mode={self._image.mode}")
                    # Ensure proper size for tray icon (Windows prefers 16x16, 32x32, or 64x64)
                    if self._image.size != (64, 64):
                        self._image = self._image.resize((64, 64), Image.Resampling.LANCZOS)
                        print(f"[Tray] Resized icon to 64x64")
                except Exception as e:
                    print(f"[Tray] Failed to load icon from {icon_path}: {e}")
            else:
                print(f"[Tray] Icon file does NOT exist at: {icon_path}")
        
        if self._image is None:
            # Create a simple default icon
            print("[Tray] Using default fallback icon")
            self._image = self._create_default_icon()
    
    def _create_default_icon(self) -> Image.Image:
        """Create a simple default icon if no icon file exists."""
        size = 64
        img = Image.new('RGBA', (size, size), (0, 0, 0, 0))
        from PIL import ImageDraw
        draw = ImageDraw.Draw(img)
        # Blue circle with white center
        draw.ellipse([4, 4, size-4, size-4], fill=(31, 106, 165, 255))
        draw.ellipse([size//3, size//3, 2*size//3, 2*size//3], fill=(255, 255, 255, 255))
        return img
    
    def _create_menu(self) -> pystray.Menu:
        """Create the system tray context menu."""
        # Dynamic text for hotkey menu item
        def get_hotkey_text(item):
            if self._get_hotkey_text:
                return f"Change Speak Hotkey ({self._get_hotkey_text()})"
            return "Change Speak Hotkey"
        
        # Dynamic text for stop hotkey menu item
        def get_stop_hotkey_text(item):
            if self._get_stop_hotkey_text:
                return f"Change Stop Hotkey ({self._get_stop_hotkey_text()})"
            return "Change Stop Hotkey"
        
        # Dynamic text for Play/Pause
        def get_play_pause_text(item):
            if self._get_is_playing and self._get_is_playing():
                return "Pause"
            return "Play"
        
        return pystray.Menu(
            pystray.MenuItem(
                "Show Sileti",
                self._handle_show,
                default=True
            ),
            pystray.MenuItem(
                get_play_pause_text,
                self._handle_play_pause
            ),
            pystray.MenuItem(
                "Speak Clipboard",
                self._handle_speak_clipboard
            ),
            pystray.Menu.SEPARATOR,
            pystray.MenuItem(
                "Enable Speak Hotkey",
                self._handle_hotkey_toggle,
                checked=lambda item: self._get_hotkey_enabled() if self._get_hotkey_enabled else False
            ),
            pystray.MenuItem(
                get_hotkey_text,
                self._handle_change_hotkey
            ),
            pystray.MenuItem(
                "Enable Stop Hotkey",
                self._handle_stop_hotkey_toggle,
                checked=lambda item: self._get_stop_hotkey_enabled() if self._get_stop_hotkey_enabled else False
            ),
            pystray.MenuItem(
                get_stop_hotkey_text,
                self._handle_change_stop_hotkey
            ),
            pystray.Menu.SEPARATOR,
            pystray.MenuItem(
                "Focus Window on Hotkey",
                self._handle_focus_toggle,
                checked=lambda item: self._get_focus_enabled() if self._get_focus_enabled else False
            ),
            pystray.MenuItem(
                "Auto-Detect Language",
                self._handle_auto_detect_toggle,
                checked=lambda item: self._get_auto_detect_enabled() if self._get_auto_detect_enabled else False,
                enabled=lambda item: self._is_auto_detect_available() if self._is_auto_detect_available else False
            ),
            pystray.Menu.SEPARATOR,
            pystray.MenuItem(
                "✨ Compact View (Glass)",
                self._handle_compact_view_toggle,
                checked=lambda item: self._get_compact_view_enabled() if self._get_compact_view_enabled else False
            ),
            pystray.MenuItem(
                "📝 Synchronized Highlighting",
                self._handle_sync_highlight_toggle,
                checked=lambda item: self._get_sync_highlight_enabled() if self._get_sync_highlight_enabled else False
            ),
            pystray.Menu.SEPARATOR,
            pystray.MenuItem(
                "Quit",
                self._handle_quit
            )
        )
    
    def _handle_show(self, icon, item):
        """Handle show menu item click."""
        if self._on_show:
            self._on_show()
    
    def _handle_play_pause(self, icon, item):
        """Handle play/pause menu item click."""
        if self._on_play_pause:
            self._on_play_pause()
    
    def _handle_quit(self, icon, item):
        """Handle quit menu item click."""
        self.stop()
        if self._on_quit:
            self._on_quit()
    
    def _handle_speak_clipboard(self, icon, item):
        """Handle speak clipboard menu item click."""
        if self._on_speak_clipboard:
            self._on_speak_clipboard()
    
    def _handle_hotkey_toggle(self, icon, item):
        """Handle hotkey enable/disable toggle."""
        if self._on_hotkey_toggle:
            self._on_hotkey_toggle()
    
    def _handle_focus_toggle(self, icon, item):
        """Handle focus window toggle."""
        if self._on_focus_toggle:
            self._on_focus_toggle()
    
    def _handle_auto_detect_toggle(self, icon, item):
        """Handle auto-detect language toggle."""
        if self._on_auto_detect_toggle:
            self._on_auto_detect_toggle()
    
    def _handle_stop_hotkey_toggle(self, icon, item):
        """Handle stop hotkey enable/disable toggle."""
        if self._on_stop_hotkey_toggle:
            self._on_stop_hotkey_toggle()
    
    def _handle_change_stop_hotkey(self, icon, item):
        """Handle change stop hotkey menu item."""
        if self._on_change_stop_hotkey:
            self._on_change_stop_hotkey()
    
    def _handle_change_hotkey(self, icon, item):
        """Handle change hotkey menu item."""
        if self._on_change_hotkey:
            self._on_change_hotkey()
    
    def _handle_compact_view_toggle(self, icon, item):
        """Handle compact view toggle."""
        if self._on_compact_view_toggle:
            self._on_compact_view_toggle()
    
    def _handle_sync_highlight_toggle(self, icon, item):
        """Handle synchronized highlighting toggle."""
        if self._on_sync_highlight_toggle:
            self._on_sync_highlight_toggle()
    
    def start(self) -> None:
        """Start the system tray icon in a background thread."""
        if self._icon is not None:
            return
        
        self._icon = pystray.Icon(
            name="Sileti",
            icon=self._image,
            title="Sileti - Voice Synthesis",
            menu=self._create_menu()
        )
        
        self._thread = threading.Thread(target=self._icon.run, daemon=True)
        self._thread.start()
    
    def stop(self) -> None:
        """Stop the system tray icon."""
        if self._icon:
            self._icon.stop()
            self._icon = None
    
    def update_tooltip(self, text: str) -> None:
        """Update the tray icon tooltip."""
        if self._icon:
            self._icon.title = text
    
    def notify(self, title: str, message: str) -> None:
        """Show a notification from the tray."""
        if self._icon:
            self._icon.notify(message, title)
    
    def update_menu(self) -> None:
        """Force menu to refresh (updates dynamic text like Play/Pause)."""
        if self._icon:
            self._icon.update_menu()
