"""
Platform-specific window styling module.
Provides abstraction layer for different OS styling capabilities.
On Windows: Uses pywinstyles for acrylic/mica/glassmorphism effects.
On other platforms: Falls back to standard styling.
"""
import sys
import platform

# Detect platform
def is_windows() -> bool:
    """Check if running on Windows."""
    return sys.platform == 'win32' or platform.system() == 'Windows'

def is_windows_11() -> bool:
    """Check if running on Windows 11 (build 22000+)."""
    if not is_windows():
        return False
    try:
        version = platform.version()
        build = int(version.split('.')[-1])
        return build >= 22000
    except (ValueError, IndexError):
        return False

def get_available_styles() -> list:
    """
    Get list of available window styles for the current platform.
    Returns style names that can be passed to apply_window_style().
    """
    if is_windows():
        styles = ['acrylic', 'aero', 'transparent', 'dark', 'normal']
        if is_windows_11():
            styles.insert(0, 'mica')  # Mica is best on Win11
        return styles
    else:
        return ['normal']  # Other platforms only support normal

def apply_window_style(window, style: str = 'acrylic', theme: str = 'dark') -> bool:
    """
    Apply a visual style to a window.
    
    Args:
        window: The window object (CTk, Tk, or similar with winfo_id() method)
        style: Style name - 'mica', 'acrylic', 'aero', 'transparent', 'dark', 'normal'
        theme: 'dark' or 'light' for theme-aware styling
    
    Returns:
        True if style was applied successfully, False otherwise.
    """
    if not is_windows():
        return False
    
    try:
        import pywinstyles
        
        # Apply the requested style
        if style == 'mica' and is_windows_11():
            pywinstyles.apply_style(window, 'mica')
        elif style == 'acrylic':
            pywinstyles.apply_style(window, 'acrylic')
        elif style == 'aero':
            pywinstyles.apply_style(window, 'aero')
        elif style == 'transparent':
            pywinstyles.apply_style(window, 'transparent')
        elif style == 'dark':
            pywinstyles.apply_style(window, 'dark')
        else:
            pywinstyles.apply_style(window, 'normal')
        
        # Apply dark/light theme to title bar if available
        if hasattr(pywinstyles, 'change_header_color'):
            if theme == 'dark':
                try:
                    pywinstyles.change_header_color(window, '#1a1a1a')
                except Exception:
                    pass
        
        return True
        
    except ImportError:
        print("[Styling] pywinstyles not installed - using default styling")
        return False
    except Exception as e:
        print(f"[Styling] Failed to apply style '{style}': {e}")
        return False

def set_window_opacity(window, opacity: float = 0.95) -> bool:
    """
    Set window opacity/transparency level.
    
    Args:
        window: The window object
        opacity: Value from 0.0 (invisible) to 1.0 (fully opaque)
    
    Returns:
        True if successful, False otherwise.
    """
    try:
        window.attributes('-alpha', opacity)
        return True
    except Exception as e:
        print(f"[Styling] Failed to set opacity: {e}")
        return False

def apply_widget_blur(widget, blur_radius: int = 10) -> bool:
    """
    Apply blur effect to a specific widget (Windows only).
    
    Args:
        widget: The widget to apply blur to
        blur_radius: Blur intensity
    
    Returns:
        True if successful, False otherwise.
    """
    if not is_windows():
        return False
    
    try:
        import pywinstyles
        if hasattr(pywinstyles, 'set_opacity'):
            pywinstyles.set_opacity(widget, value=0.8)
            return True
    except Exception as e:
        print(f"[Styling] Failed to apply widget blur: {e}")
    
    return False

def make_window_draggable(window, drag_widget=None):
    """
    Make a borderless window draggable by clicking and dragging.
    
    Args:
        window: The window to make draggable
        drag_widget: Optional specific widget to use as drag handle (defaults to window)
    """
    target = drag_widget or window
    
    def start_drag(event):
        window._drag_start_x = event.x
        window._drag_start_y = event.y
    
    def do_drag(event):
        x = window.winfo_x() + (event.x - window._drag_start_x)
        y = window.winfo_y() + (event.y - window._drag_start_y)
        window.geometry(f"+{x}+{y}")
    
    target.bind('<Button-1>', start_drag)
    target.bind('<B1-Motion>', do_drag)
