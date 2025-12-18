"""
System tray functionality for Desktop Voice application.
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
    ):
        self._on_show = on_show
        self._on_quit = on_quit
        self._on_speak_clipboard = on_speak_clipboard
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
        return pystray.Menu(
            pystray.MenuItem(
                "Show Desktop Voice",
                self._handle_show,
                default=True
            ),
            pystray.MenuItem(
                "Speak Clipboard",
                self._handle_speak_clipboard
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
    
    def _handle_quit(self, icon, item):
        """Handle quit menu item click."""
        self.stop()
        if self._on_quit:
            self._on_quit()
    
    def _handle_speak_clipboard(self, icon, item):
        """Handle speak clipboard menu item click."""
        if self._on_speak_clipboard:
            self._on_speak_clipboard()
    
    def start(self) -> None:
        """Start the system tray icon in a background thread."""
        if self._icon is not None:
            return
        
        self._icon = pystray.Icon(
            name="Desktop Voice",
            icon=self._image,
            title="Desktop Voice - Text to Speech",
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
