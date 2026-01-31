"""
Compact View - A glassmorphism floating player for Sileti.
Features real Windows acrylic/mica blur effects for a stunning visual experience.
"""
import customtkinter as ctk
import tkinter as tk
from typing import Optional, Callable
import sys
import os
from PIL import Image

# Import platform styling
from .platform_styling import apply_window_style, make_window_draggable, is_windows


class ToolTip:
    """Simple tooltip for widgets."""
    
    def __init__(self, widget, text: str):
        self.widget = widget
        self.text = text
        self.tooltip_window = None
        widget.bind("<Enter>", self._show)
        widget.bind("<Leave>", self._hide)
    
    def _show(self, event=None):
        if self.tooltip_window:
            return
        x = self.widget.winfo_rootx() + self.widget.winfo_width() // 2
        y = self.widget.winfo_rooty() + self.widget.winfo_height() + 5
        
        self.tooltip_window = tw = tk.Toplevel(self.widget)
        tw.wm_overrideredirect(True)
        tw.wm_geometry(f"+{x}+{y}")
        tw.attributes('-topmost', True)
        
        label = tk.Label(
            tw,
            text=self.text,
            background="#2a2a2a",
            foreground="#ffffff",
            relief="flat",
            borderwidth=1,
            font=("Segoe UI", 9),
            padx=8,
            pady=4
        )
        label.pack()
    
    def _hide(self, event=None):
        if self.tooltip_window:
            self.tooltip_window.destroy()
            self.tooltip_window = None


def get_asset_path(filename: str) -> str:
    """Get the path to an asset file."""
    if getattr(sys, 'frozen', False):
        base = sys._MEIPASS
    else:
        base = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base, 'assets', filename)

# Premium Color Palette (matching main app)
COLORS = {
    "bg_dark": "#121212",
    "bg_card": "#1E1E1E",
    "bg_card_glass": "#252525",
    "bg_glass_overlay": "#1a1a1a",
    "accent_purple": "#BF5AF2",
    "accent_cyan": "#32D74B",
    "accent_blue": "#0A84FF",
    "text_primary": "#FFFFFF",
    "text_secondary": "#A0A0A0",
    "text_muted": "#636366",
    "border_subtle": "#2C2C2E",
    "border_glow": "#BF5AF2",
    "glass_bg": "#000000",  # Black background for transparency key
    "glass_border": "#505050",
    "glass_content": "#1e1e1e",
    "transparent_key": "#010101",  # Color to make transparent for acrylic
}


class CompactView(tk.Toplevel):
    """
    A compact, floating glassmorphism player window.
    Uses standard Tk Toplevel for proper transparency support.
    CustomTkinter widgets are placed inside for modern styling.
    """
    
    def __init__(
        self,
        parent,
        on_play_pause: Optional[Callable] = None,
        on_stop: Optional[Callable] = None,
        on_speak_clipboard: Optional[Callable] = None,
        on_skip_back: Optional[Callable] = None,
        on_skip_forward: Optional[Callable] = None,
        on_close: Optional[Callable] = None,
        on_expand: Optional[Callable] = None,
        get_is_playing: Optional[Callable] = None,
        get_status_text: Optional[Callable] = None,
    ):
        super().__init__(parent)
        
        # Store callbacks
        self._on_play_pause = on_play_pause
        self._on_stop = on_stop
        self._on_speak_clipboard = on_speak_clipboard
        self._on_skip_back = on_skip_back
        self._on_skip_forward = on_skip_forward
        self._on_close = on_close
        self._on_expand = on_expand
        self._get_is_playing = get_is_playing
        self._get_status_text = get_status_text
        
        # Store parent reference
        self._parent = parent
        
        # Animation state
        self._wave_animation_id = None
        self._wave_frame = 0
        
        # Configure window
        self._setup_window()
        
        # Build UI
        self._create_ui()
        
        # Apply glassmorphism effect
        self._apply_glass_effect()
        
        # Position window
        self._position_window()
        
        # Make window draggable
        make_window_draggable(self, self._drag_area)
        
        # Start status updates
        self._start_status_updates()
    
    def _setup_window(self):
        """Configure the compact window properties."""
        self.title("Sileti")
        self.geometry("340x140")
        self.resizable(False, False)
        self.attributes('-topmost', True)
        
        # Set background to transparent key color
        self.configure(bg=COLORS["transparent_key"])
        
        # Handle close
        self.protocol("WM_DELETE_WINDOW", self._handle_close)
    
    def _apply_glass_effect(self):
        """Apply the glassmorphism/acrylic effect."""
        self._acrylic_applied = False
        
        if not is_windows():
            self.attributes('-alpha', 0.92)
            return
        
        try:
            import pywinstyles
            
            # Make borderless first
            self.overrideredirect(True)
            self.update_idletasks()
            
            # Use Windows native transparent color to hide the background
            # This makes the transparent_key color completely invisible
            self.wm_attributes("-transparentcolor", COLORS["transparent_key"])
            
            # Apply acrylic blur effect to the window
            pywinstyles.apply_style(self, "acrylic")
            
            print("[CompactView] Acrylic glassmorphism effect applied!")
            self._acrylic_applied = True
            
        except ImportError:
            print("[CompactView] pywinstyles not installed - using fallback")
            self.overrideredirect(True)
            self.attributes('-alpha', 0.92)
        except Exception as e:
            print(f"[CompactView] Acrylic failed: {e} - using fallback")
            self.overrideredirect(True)
            self.attributes('-alpha', 0.92)
    
    def _position_window(self):
        """Position the window in the bottom-right corner of the screen."""
        self.update_idletasks()
        
        screen_width = self.winfo_screenwidth()
        screen_height = self.winfo_screenheight()
        
        window_width = 340
        window_height = 140
        
        # Position in bottom-right, above taskbar
        x = screen_width - window_width - 20
        y = screen_height - window_height - 80
        
        self.geometry(f"{window_width}x{window_height}+{x}+{y}")
    
    def _create_ui(self):
        """Create the compact glassmorphism UI."""
        # Glass panel with rounded corners and border
        self._glass_panel = ctk.CTkFrame(
            self,
            fg_color=COLORS["glass_content"],
            corner_radius=16,
            border_width=2,
            border_color=COLORS["border_glow"]
        )
        self._glass_panel.pack(fill="both", expand=True, padx=0, pady=0)
        self._glass_panel.grid_columnconfigure(0, weight=1)
        self._glass_panel.grid_rowconfigure(1, weight=1)
        
        # Drag area (header)
        self._drag_area = ctk.CTkFrame(
            self._glass_panel,
            fg_color="transparent",
            height=28
        )
        self._drag_area.grid(row=0, column=0, sticky="ew", padx=10, pady=(6, 0))
        self._drag_area.grid_columnconfigure(1, weight=1)
        
        # App branding (left) - logo + text
        brand_frame = ctk.CTkFrame(self._drag_area, fg_color="transparent")
        brand_frame.grid(row=0, column=0, sticky="w")
        
        # Load and display logo
        try:
            logo_path = get_asset_path('icon_16.png')
            if os.path.exists(logo_path):
                logo_image = ctk.CTkImage(
                    light_image=Image.open(logo_path),
                    dark_image=Image.open(logo_path),
                    size=(16, 16)
                )
                logo_label = ctk.CTkLabel(
                    brand_frame,
                    image=logo_image,
                    text=""
                )
                logo_label.grid(row=0, column=0, padx=(0, 4))
        except Exception as e:
            print(f"[CompactView] Could not load logo: {e}")
        
        # Brand text
        brand_label = ctk.CTkLabel(
            brand_frame,
            text="Sileti",
            font=ctk.CTkFont(family="Segoe UI", size=12, weight="bold"),
            text_color=COLORS["accent_purple"]
        )
        brand_label.grid(row=0, column=1, sticky="w")
        
        # Status text (center)
        self._status_label = ctk.CTkLabel(
            self._drag_area,
            text="Ready",
            font=ctk.CTkFont(size=11),
            text_color=COLORS["text_secondary"]
        )
        self._status_label.grid(row=0, column=1)
        
        # Window controls (right)
        controls_frame = ctk.CTkFrame(self._drag_area, fg_color="transparent")
        controls_frame.grid(row=0, column=2, sticky="e")
        
        # Expand button
        expand_btn = ctk.CTkButton(
            controls_frame,
            text="⬜",
            font=ctk.CTkFont(size=10),
            fg_color="transparent",
            hover_color=COLORS["bg_card_glass"],
            text_color=COLORS["text_muted"],
            width=24,
            height=24,
            corner_radius=4,
            command=self._handle_expand
        )
        expand_btn.grid(row=0, column=0, padx=2)
        ToolTip(expand_btn, "Expand to Main Window")
        
        # Close button
        close_btn = ctk.CTkButton(
            controls_frame,
            text="✕",
            font=ctk.CTkFont(size=10),
            fg_color="transparent",
            hover_color="#ff4444",
            text_color=COLORS["text_muted"],
            width=24,
            height=24,
            corner_radius=4,
            command=self._handle_close
        )
        close_btn.grid(row=0, column=1, padx=2)
        ToolTip(close_btn, "Close")
        
        # Playback controls area
        self._create_playback_controls()
        
        # Wave visualization
        self._create_wave_visualization()
    
    def _create_playback_controls(self):
        """Create the playback control buttons."""
        controls_container = ctk.CTkFrame(
            self._glass_panel,
            fg_color="transparent",
            height=50
        )
        controls_container.grid(row=1, column=0, sticky="ew", padx=8, pady=(2, 2))
        controls_container.grid_columnconfigure(0, weight=1)
        
        # Center the controls
        btn_frame = ctk.CTkFrame(controls_container, fg_color="transparent")
        btn_frame.grid(row=0, column=0)
        
        # Speak Clipboard button
        self._speak_btn = ctk.CTkButton(
            btn_frame,
            text="📋",
            font=ctk.CTkFont(size=16),
            fg_color=COLORS["bg_card"],
            hover_color=COLORS["bg_card_glass"],
            text_color=COLORS["text_primary"],
            width=36,
            height=36,
            corner_radius=18,
            command=self._handle_speak_clipboard
        )
        self._speak_btn.grid(row=0, column=0, padx=4)
        ToolTip(self._speak_btn, "Speak Clipboard")
        
        # Skip back
        self._skip_back_btn = ctk.CTkButton(
            btn_frame,
            text="−5",
            font=ctk.CTkFont(size=11, weight="bold"),
            fg_color="transparent",
            hover_color=COLORS["bg_card_glass"],
            text_color=COLORS["text_secondary"],
            width=32,
            height=32,
            corner_radius=16,
            command=self._handle_skip_back
        )
        self._skip_back_btn.grid(row=0, column=1, padx=2)
        ToolTip(self._skip_back_btn, "Skip Back 5s")
        
        # Play/Pause button (main action)
        self._play_btn = ctk.CTkButton(
            btn_frame,
            text="▶",
            font=ctk.CTkFont(size=20),
            fg_color=COLORS["accent_purple"],
            hover_color="#9945C7",
            text_color=COLORS["text_primary"],
            width=48,
            height=48,
            corner_radius=24,
            command=self._handle_play_pause
        )
        self._play_btn.grid(row=0, column=2, padx=6)
        ToolTip(self._play_btn, "Play / Pause")
        
        # Skip forward
        self._skip_fwd_btn = ctk.CTkButton(
            btn_frame,
            text="+5",
            font=ctk.CTkFont(size=11, weight="bold"),
            fg_color="transparent",
            hover_color=COLORS["bg_card_glass"],
            text_color=COLORS["text_secondary"],
            width=32,
            height=32,
            corner_radius=16,
            command=self._handle_skip_forward
        )
        self._skip_fwd_btn.grid(row=0, column=3, padx=2)
        ToolTip(self._skip_fwd_btn, "Skip Forward 5s")
        
        # Stop button
        self._stop_btn = ctk.CTkButton(
            btn_frame,
            text="⏹",
            font=ctk.CTkFont(size=14),
            fg_color=COLORS["bg_card"],
            hover_color=COLORS["bg_card_glass"],
            text_color=COLORS["text_primary"],
            width=36,
            height=36,
            corner_radius=18,
            command=self._handle_stop
        )
        self._stop_btn.grid(row=0, column=4, padx=4)
        ToolTip(self._stop_btn, "Stop")
    
    def _create_wave_visualization(self):
        """Create the audio wave visualization bars with fixed height container."""
        # Fixed height container to prevent layout jumping
        self._wave_container = ctk.CTkFrame(
            self._glass_panel,
            fg_color="transparent",
            height=12
        )
        self._wave_container.grid(row=2, column=0, sticky="ew", padx=10, pady=(0, 4))
        self._wave_container.grid_columnconfigure(0, weight=1)
        self._wave_container.grid_propagate(False)  # Prevent children from changing size
        
        # Wave bars container (centered)
        self._wave_bar_frame = ctk.CTkFrame(self._wave_container, fg_color="transparent")
        self._wave_bar_frame.place(relx=0.5, rely=0.5, anchor="center")
        
        # Create wave bars with fixed-height cells
        self._wave_bars = []
        self._compact_wave_heights = [3, 5, 7, 9, 10, 9, 7, 5, 3]  # Default heights
        max_height = 10
        
        for i in range(9):
            # Fixed-height cell for each bar
            cell = ctk.CTkFrame(self._wave_bar_frame, fg_color="transparent", width=5, height=max_height)
            cell.grid(row=0, column=i, padx=1)
            cell.grid_propagate(False)
            
            bar = ctk.CTkFrame(
                cell,
                width=3,
                height=self._compact_wave_heights[i],
                corner_radius=1,
                fg_color=COLORS["text_muted"]
            )
            bar.place(relx=0.5, rely=1.0, anchor="s")  # Anchor to bottom
            self._wave_bars.append(bar)
        
        # RSVP container with fixed height to prevent wobbling
        self._rsvp_container = ctk.CTkFrame(
            self._glass_panel,
            fg_color="transparent",
            height=50
        )
        self._rsvp_container.grid_propagate(False)  # Prevent children from changing size
        
        # RSVP label (centered in fixed container)
        self._rsvp_label = ctk.CTkLabel(
            self._rsvp_container,
            text="",
            font=ctk.CTkFont(family="Segoe UI", size=26, weight="bold"),
            text_color=COLORS["text_primary"],
            fg_color="transparent"
        )
        self._rsvp_label.place(relx=0.5, rely=0.5, anchor="center")
        # Don't grid container yet - will be toggled with wave visualization
    
    def _start_status_updates(self):
        """Start periodic status updates."""
        self._update_status()
    
    def _update_status(self):
        """Update status display and play button state."""
        try:
            # Update play/pause button
            if self._get_is_playing and self._get_is_playing():
                self._play_btn.configure(text="⏸")
                self._animate_wave(True)
            else:
                self._play_btn.configure(text="▶")
                self._animate_wave(False)
            
            # Update status text
            if self._get_status_text:
                status = self._get_status_text()
                if status:
                    self._status_label.configure(text=status)
        except Exception:
            pass
        
        # Schedule next update
        if self.winfo_exists():
            self.after(200, self._update_status)
    
    def _animate_wave(self, playing: bool):
        """Animate wave bars based on playback state."""
        import random
        
        for i, bar in enumerate(self._wave_bars):
            if playing:
                # Random heights within fixed cell bounds
                base = self._compact_wave_heights[i]
                height = base + random.randint(-2, 2)
                height = max(2, min(10, height))  # Clamp to max cell height
                bar.configure(height=height, fg_color=COLORS["accent_purple"])
            else:
                # Reset to default heights when not playing
                bar.configure(height=self._compact_wave_heights[i], fg_color=COLORS["text_muted"])
    
    def _handle_play_pause(self):
        """Handle play/pause button click."""
        if self._on_play_pause:
            self._on_play_pause()
    
    def _handle_stop(self):
        """Handle stop button click."""
        if self._on_stop:
            self._on_stop()
    
    def _handle_speak_clipboard(self):
        """Handle speak clipboard button click."""
        if self._on_speak_clipboard:
            self._on_speak_clipboard()
    
    def _handle_skip_back(self):
        """Handle skip back button click."""
        if self._on_skip_back:
            self._on_skip_back()
    
    def _handle_skip_forward(self):
        """Handle skip forward button click."""
        if self._on_skip_forward:
            self._on_skip_forward()
    
    def _handle_expand(self):
        """Handle expand button - show main window."""
        self.hide()  # Hide compact view first
        if self._on_expand:
            self._on_expand()
    
    def _handle_close(self):
        """Handle close button click."""
        self.hide()  # Hide first
        if self._on_close:
            self._on_close()
    
    def show(self):
        """Show the compact view."""
        self.deiconify()
        self.update_idletasks()
        self.lift()
        self.attributes('-topmost', True)
        self._position_window()
    
    def hide(self):
        """Hide the compact view."""
        self.withdraw()
        self.update_idletasks()
    
    def update_status(self, text: str):
        """Update the status label text."""
        try:
            self._status_label.configure(text=text)
        except Exception:
            pass
    
    def set_playing(self, is_playing: bool):
        """Update the play/pause button state."""
        try:
            if is_playing:
                self._play_btn.configure(text="⏸")
                self._animate_wave(True)
            else:
                self._play_btn.configure(text="▶")
                self._animate_wave(False)
        except Exception:
            pass
    
    def update_rsvp_word(self, word_text: str) -> None:
        """Update RSVP display with flash animation."""
        if not word_text:
            self._rsvp_label.configure(text="")
            return
        
        try:
            # Show RSVP container, hide wave container
            self._wave_container.grid_remove()
            self._rsvp_container.grid(row=2, column=0, sticky="ew", padx=10, pady=(4, 8))
            
            # Set word
            self._rsvp_label.configure(text=word_text)
            
            # Animate: scale up + purple
            self._rsvp_label.configure(
                font=ctk.CTkFont(family="Segoe UI", size=30, weight="bold"),
                text_color="#BF5AF2"
            )
            
            # After 100ms: scale down + white
            self.after(100, lambda: self._rsvp_label.configure(
                font=ctk.CTkFont(family="Segoe UI", size=26, weight="bold"),
                text_color="#FFFFFF"
            ))
        except Exception as e:
            print(f"[RSVP] Animation error: {e}")
    
    def hide_rsvp(self) -> None:
        """Hide RSVP and show wave visualization."""
        try:
            self._rsvp_container.grid_remove()
            self._wave_container.grid(row=2, column=0, sticky="ew", padx=10, pady=(0, 4))
        except Exception:
            pass
