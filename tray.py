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
        get_hotkey_enabled: Optional[Callable] = None,
        get_focus_enabled: Optional[Callable] = None,
        get_hotkey_text: Optional[Callable] = None,
        get_is_playing: Optional[Callable] = None,
    ):
        self._on_show = on_show
        self._on_quit = on_quit
        self._on_speak_clipboard = on_speak_clipboard
        self._on_play_pause = on_play_pause
        self._on_hotkey_toggle = on_hotkey_toggle
        self._on_focus_toggle = on_focus_toggle
        self._on_change_hotkey = on_change_hotkey
        self._get_hotkey_enabled = get_hotkey_enabled
        self._get_focus_enabled = get_focus_enabled
        self._get_hotkey_text = get_hotkey_text
        self._get_is_playing = get_is_playing
        self._icon: Optional[pystray.Icon] = None
        self._thread: Optional[threading.Thread] = None
        
        # Load or create icon
        if icon_path and os.path.exists(icon_path):
            self._image = Image.open(icon_path)
        else:
            # Create a simple default icon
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
                return f"Change Hotkey ({self._get_hotkey_text()})"
            return "Change Hotkey"
        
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
                "Enable Global Hotkey",
                self._handle_hotkey_toggle,
                checked=lambda item: self._get_hotkey_enabled() if self._get_hotkey_enabled else False
            ),
            pystray.MenuItem(
                get_hotkey_text,
                self._handle_change_hotkey
            ),
            pystray.MenuItem(
                "Focus Window on Hotkey",
                self._handle_focus_toggle,
                checked=lambda item: self._get_focus_enabled() if self._get_focus_enabled else False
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
    
    def _handle_change_hotkey(self, icon, item):
        """Handle change hotkey menu item."""
        if self._on_change_hotkey:
            self._on_change_hotkey()
    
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
