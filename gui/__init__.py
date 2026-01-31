"""
GUI module for Sileti application.
Platform-specific styling and views are organized here for future cross-platform support.
"""
from .compact_view import CompactView
from .platform_styling import apply_window_style, is_windows, get_available_styles

__all__ = ['CompactView', 'apply_window_style', 'is_windows', 'get_available_styles']
