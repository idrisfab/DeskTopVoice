"""
Sileti - Premium Text-to-Speech Application
A sleek, modern Windows TTS application with glassmorphism UI.
"""
import customtkinter as ctk
import threading
import os
import sys
import tempfile
import hashlib
import uuid
import math
import time
from collections import deque
from typing import Optional, List, Dict
import asyncio
import edge_tts
import keyboard
import pyperclip
import ctypes

# Set Windows AppUserModelID so taskbar shows our icon instead of Python's
# Must be called before any window is created
try:
    myappid = "OnyxDev.Sileti.TTS.2.0"
    ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(myappid)
except Exception:
    pass

from winvoice import TTSManager
from audio_player import AudioPlayer, PlaybackState
from settings import SettingsManager
from tray import SystemTray
from language_detector import get_detector, LANGUAGE_VOICES
from gui import CompactView, apply_window_style, is_windows
from word_highlighter import WordHighlighter

# App info
APP_NAME = "Sileti"
APP_VERSION = "2.0.0"

# Premium Color Palette
COLORS = {
    "bg_dark": "#0a0a0a",           # Darker for mica/acrylic effect
    "bg_card": "#161616",           # Slightly lighter card background
    "bg_card_glass": "#1a1a1a",     # Glassmorphism card - darker for contrast
    "accent_purple": "#BF5AF2",     # Electric Purple
    "accent_cyan": "#32D74B",       # Cyan/Green accent
    "accent_gradient_start": "#BF5AF2",
    "accent_gradient_end": "#32D74B",
    "text_primary": "#FFFFFF",
    "text_secondary": "#8E8E93",
    "text_muted": "#636366",
    "border_subtle": "#3a3a3c",     # Slightly brighter border
    "border_glow": "#BF5AF2",
}

def get_asset_path(filename: str) -> str:
    """Get the path to an asset file, works for dev, PyInstaller, and MSIX."""
    # List of possible asset locations to check
    possible_paths = []
    
    if getattr(sys, 'frozen', False):
        # PyInstaller bundle - check _MEIPASS first
        possible_paths.append(os.path.join(sys._MEIPASS, 'assets', filename))
        # Also check next to the executable (for MSIX)
        exe_dir = os.path.dirname(sys.executable)
        possible_paths.append(os.path.join(exe_dir, 'assets', filename))
        possible_paths.append(os.path.join(exe_dir, filename))
        # Check parent directory (MSIX VFS structure)
        possible_paths.append(os.path.join(os.path.dirname(exe_dir), 'assets', filename))
    else:
        # Development mode
        base_path = os.path.dirname(os.path.abspath(__file__))
        possible_paths.append(os.path.join(base_path, 'assets', filename))
    
    # Return the first path that exists
    for path in possible_paths:
        if os.path.exists(path):
            return path
    
    # Fallback to the first path (may not exist)
    return possible_paths[0] if possible_paths else filename


# Available voices (verified working with edge-tts)
VOICE_OPTIONS = {
    "Aria": "en-US-AriaNeural",          # US Female - conversational
    "Guy": "en-US-GuyNeural",            # US Male - newscast
    "Jenny": "en-US-JennyNeural",        # US Female - assistant
    "Christopher": "en-US-ChristopherNeural",  # US Male - reliable
    "Eric": "en-US-EricNeural",          # US Male - natural
    "Michelle": "en-US-MichelleNeural",  # US Female - friendly
    "Roger": "en-US-RogerNeural",        # US Male - senior
    "Steffan": "en-US-SteffanNeural",    # US Male - casual
    "Ryan": "en-GB-RyanNeural",          # UK Male
    "Sonia": "en-GB-SoniaNeural",        # UK Female
}

# Playback speed options
SPEED_OPTIONS = {
    "0.5x": "-50%",
    "0.75x": "-25%",
    "1.0x": "+0%",
    "1.25x": "+25%",
    "1.5x": "+50%",
    "2.0x": "+100%",
}


class SiletiApp(ctk.CTk):
    def __init__(self):
        super().__init__()
        
        # Load settings
        self._settings = SettingsManager()
        
        # Configure window
        self.title(APP_NAME)
        self.geometry("520x580")
        self.minsize(480, 520)
        self.configure(fg_color=COLORS["bg_dark"])
        
        # Set window icon using multiple methods for best compatibility
        icon_path = get_asset_path('app.ico')
        if os.path.exists(icon_path):
            self.iconbitmap(icon_path)
            self.after(100, lambda: self.iconbitmap(icon_path))
            # Also set taskbar icon via Windows API
            self._set_taskbar_icon(icon_path)
            print(f"[Icon] Loaded: {icon_path}")
        
        # Force dark mode
        ctk.set_appearance_mode("dark")
        
        # State
        self._tts_manager: Optional[TTSManager] = None
        self._audio_player: Optional[AudioPlayer] = None
        self._current_audio_file: Optional[str] = None
        self._is_generating = False
        self._last_generated_hash: Optional[str] = None
        self._hotkey_registered = False
        self._stop_hotkey_registered = False
        self._hotkey_check_id: Optional[str] = None  # For periodic health check
        self._last_hotkey_string: Optional[str] = None  # Track current hotkey for removal
        self._last_stop_hotkey_string: Optional[str] = None
        self._hotkey_handle = None
        self._stop_hotkey_handle = None
        self._system_tray: Optional[SystemTray] = None
        self._minimized_to_tray = False
        self._toast_window: Optional[ctk.CTkToplevel] = None
        self._status_text = "Clipboard Ready"
        self._is_playing = False
        self._compact_view: Optional[CompactView] = None
        self._current_word_timings: List[Dict] = []
        self._word_highlighter: Optional[WordHighlighter] = None
        self._last_highlighted_range: Optional[tuple] = None

        self._generation_started_at: Optional[float] = None
        self._generation_feedback_id: Optional[str] = None
        self._generation_durations = deque(maxlen=10)
        
        # Build UI
        self._create_ui()
        
        # Apply saved settings
        self._apply_saved_settings()
        
        # Initialize pygame mixer on main thread (required for Windows)
        import pygame
        pygame.mixer.init(frequency=44100, size=-16, channels=2, buffer=512)
        
        # Initialize other backends in background
        self._init_thread = threading.Thread(target=self._initialize_backends, daemon=True)
        self._init_thread.start()
        
        # Bindings
        self.protocol("WM_DELETE_WINDOW", self._on_minimize_to_tray)
        self._voice_var.trace_add("write", self._on_voice_change)
        self._speed_var.trace_add("write", self._on_speed_change)
        
        # Hotkey & tray
        self._register_hotkey()
        self._register_stop_hotkey()
        self._init_system_tray()
        
        # Apply window styling (glassmorphism on Windows)
        self._apply_window_styling()
        
        # Initialize compact view (hidden by default)
        self._init_compact_view()
        
        # Start hotkey health check (re-registers periodically to prevent Windows unhooking)
        self._start_hotkey_watchdog()
    
    def _create_ui(self) -> None:
        """Create the premium Sileti UI."""
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(0, weight=1)
        
        # Hero card (center)
        self._create_hero_card()
        
        # Floating control pill (bottom)
        self._create_control_pill()
    
    def _create_hero_card(self) -> None:
        """Create the glassmorphism hero card."""
        # Container for the card
        card_container = ctk.CTkFrame(self, fg_color="transparent")
        card_container.grid(row=0, column=0, sticky="nsew", padx=16, pady=(12, 8))
        card_container.grid_columnconfigure(0, weight=1)
        card_container.grid_rowconfigure(0, weight=1)
        
        # Main glass card with glowing border
        self._hero_card = ctk.CTkFrame(
            card_container,
            fg_color=COLORS["bg_card_glass"],
            corner_radius=20,
            border_width=2,
            border_color=COLORS["border_glow"]
        )
        self._hero_card.grid(row=0, column=0, sticky="nsew")
        self._hero_card.grid_columnconfigure(0, weight=1)
        self._hero_card.grid_rowconfigure(1, weight=1)
        
        # Status area (top of card) - compact single row
        status_frame = ctk.CTkFrame(self._hero_card, fg_color="transparent")
        status_frame.grid(row=0, column=0, sticky="ew", padx=16, pady=(12, 6))
        status_frame.grid_columnconfigure(1, weight=1)
        
        # Main status text (smaller, sleeker)
        self._status_label = ctk.CTkLabel(
            status_frame,
            text="Sileti Ready",
            font=ctk.CTkFont(family="Segoe UI", size=18, weight="bold"),
            text_color=COLORS["text_primary"]
        )
        self._status_label.grid(row=0, column=0, sticky="w")
        
        # Subtitle (inline)
        self._subtitle_label = ctk.CTkLabel(
            status_frame,
            text="Paste text or use hotkey",
            font=ctk.CTkFont(size=12),
            text_color=COLORS["text_muted"]
        )
        self._subtitle_label.grid(row=0, column=1, sticky="w", padx=(10, 0))
        
        # Hotkey indicator (right side of status bar)
        self._hotkey_indicator = ctk.CTkLabel(
            status_frame,
            text=f"⌨ {self._settings.hotkey.upper()}",
            font=ctk.CTkFont(size=11),
            text_color=COLORS["text_muted"]
        )
        self._hotkey_indicator.grid(row=0, column=2, sticky="e")
        
        # Text input area
        input_frame = ctk.CTkFrame(self._hero_card, fg_color="transparent")
        input_frame.grid(row=1, column=0, sticky="nsew", padx=16, pady=(0, 10))
        input_frame.grid_columnconfigure(0, weight=1)
        input_frame.grid_rowconfigure(0, weight=1)
        
        # Text box with custom styling
        self._text_input = ctk.CTkTextbox(
            input_frame,
            font=ctk.CTkFont(family="Segoe UI", size=14),
            fg_color=COLORS["bg_card"],
            text_color=COLORS["text_primary"],
            border_width=1,
            border_color=COLORS["border_subtle"],
            corner_radius=16,
            wrap="word"
        )
        self._text_input.grid(row=0, column=0, sticky="nsew")
        self._text_input.insert("1.0", "Paste or type your text here...")
        self._text_input.bind("<FocusIn>", self._on_text_focus)
        self._text_input.bind("<KeyRelease>", self._update_char_count)
        
        # Configure selection colors for word highlighting (alternative to tags)
        # CTkTextbox doesn't support visible tag styling, so we use selection instead
        if hasattr(self._text_input, '_textbox'):
            self._text_input._textbox.configure(
                selectbackground="#BF5AF2",  # Purple highlight
                selectforeground="#FFFFFF",   # White text
                inactiveselectbackground="#BF5AF2"  # Keep highlight when not focused
            )
        
        # Bottom row: character count + Speak button
        bottom_row = ctk.CTkFrame(input_frame, fg_color="transparent")
        bottom_row.grid(row=1, column=0, sticky="ew", pady=(8, 0))
        bottom_row.grid_columnconfigure(0, weight=1)
        
        # Character count (left side)
        self._char_count = ctk.CTkLabel(
            bottom_row,
            text="0 characters",
            font=ctk.CTkFont(size=11),
            text_color=COLORS["text_muted"]
        )
        self._char_count.grid(row=0, column=0, sticky="w")
        
        # Speak button (right side) - auto-loads clipboard and speaks
        self._speak_btn = ctk.CTkButton(
            bottom_row,
            text="🔊 Speak",
            font=ctk.CTkFont(size=14, weight="bold"),
            fg_color=COLORS["accent_purple"],
            hover_color="#9945C7",
            text_color=COLORS["text_primary"],
            corner_radius=12,
            width=100,
            height=36,
            command=self._on_speak,
            state="disabled"
        )
        self._speak_btn.grid(row=0, column=1, sticky="e")
        
        # Wave decoration (visual indicator)
        self._create_wave_indicator(self._hero_card)
    
    def _create_wave_indicator(self, parent) -> None:
        """Create animated wave/sound indicator with fixed height container."""
        # Fixed height container to prevent layout jumping - compact height
        wave_frame = ctk.CTkFrame(parent, fg_color="transparent", height=16)
        wave_frame.grid(row=2, column=0, sticky="ew", padx=20, pady=(0, 8))
        wave_frame.grid_columnconfigure(0, weight=1)
        wave_frame.grid_propagate(False)  # Prevent children from changing frame size
        
        # Sound wave bars container - centered
        self._wave_container = ctk.CTkFrame(wave_frame, fg_color="transparent")
        self._wave_container.place(relx=0.5, rely=0.5, anchor="center")
        
        # Animation state
        self._wave_animating = False
        self._wave_frame = 0
        
        # Create wave bars with varying heights - compact
        self._wave_bars = []
        self._wave_heights = [4, 6, 8, 10, 8, 6, 4]  # Smaller default heights
        max_height = 14  # Smaller maximum bar height
        
        for i in range(7):
            # Create a fixed-height cell for each bar
            cell = ctk.CTkFrame(self._wave_container, fg_color="transparent", width=6, height=max_height)
            cell.grid(row=0, column=i, padx=1)
            cell.grid_propagate(False)
            
            bar = ctk.CTkFrame(
                cell,
                width=3,
                height=self._wave_heights[i],
                corner_radius=1,
                fg_color=COLORS["text_muted"]
            )
            # Place bar at bottom of cell
            bar.place(relx=0.5, rely=1.0, anchor="s")
            self._wave_bars.append(bar)
    
    def _create_control_pill(self) -> None:
        """Create the floating control pill at bottom."""
        # Pill container
        pill_container = ctk.CTkFrame(self, fg_color="transparent")
        pill_container.grid(row=1, column=0, sticky="ew", padx=16, pady=(0, 14))
        pill_container.grid_columnconfigure(0, weight=1)
        
        # The pill itself
        self._control_pill = ctk.CTkFrame(
            pill_container,
            fg_color=COLORS["bg_card"],
            corner_radius=25,
            border_width=1,
            border_color=COLORS["border_subtle"],
            height=60
        )
        self._control_pill.grid(row=0, column=0, sticky="ew")
        self._control_pill.grid_columnconfigure(1, weight=1)
        
        # Left side: Speed toggle
        speed_frame = ctk.CTkFrame(self._control_pill, fg_color="transparent")
        speed_frame.grid(row=0, column=0, padx=(14, 8), pady=10)
        
        self._speed_var = ctk.StringVar(value="1.0x")
        self._speed_btn = ctk.CTkButton(
            speed_frame,
            textvariable=self._speed_var,
            font=ctk.CTkFont(size=13, weight="bold"),
            fg_color=COLORS["bg_card_glass"],
            hover_color=COLORS["border_subtle"],
            text_color=COLORS["text_primary"],
            corner_radius=12,
            width=65,
            height=40,
            command=self._cycle_speed
        )
        self._speed_btn.grid(row=0, column=0)
        
        # Center: Play controls
        center_frame = ctk.CTkFrame(self._control_pill, fg_color="transparent")
        center_frame.grid(row=0, column=1, pady=6)
        
        # Skip back
        self._skip_back_btn = ctk.CTkButton(
            center_frame,
            text="−5",
            font=ctk.CTkFont(size=14, weight="bold"),
            fg_color="transparent",
            hover_color=COLORS["bg_card_glass"],
            text_color=COLORS["text_secondary"],
            width=40,
            height=40,
            corner_radius=20,
            command=self._on_skip_back,
            state="disabled"
        )
        self._skip_back_btn.grid(row=0, column=0, padx=5)
        
        # Main play button (gradient effect via fg_color)
        self._play_btn = ctk.CTkButton(
            center_frame,
            text="▶",
            font=ctk.CTkFont(size=22),
            fg_color=COLORS["accent_purple"],
            hover_color="#9945C7",
            text_color=COLORS["text_primary"],
            width=56,
            height=56,
            corner_radius=28,
            command=self._on_play,
            state="disabled"
        )
        self._play_btn.grid(row=0, column=1, padx=8)
        
        # Skip forward
        self._skip_fwd_btn = ctk.CTkButton(
            center_frame,
            text="+5",
            font=ctk.CTkFont(size=14, weight="bold"),
            fg_color="transparent",
            hover_color=COLORS["bg_card_glass"],
            text_color=COLORS["text_secondary"],
            width=40,
            height=40,
            corner_radius=20,
            command=self._on_skip_forward,
            state="disabled"
        )
        self._skip_fwd_btn.grid(row=0, column=2, padx=5)
        
        # Right side: Voice controls
        voice_frame = ctk.CTkFrame(self._control_pill, fg_color="transparent")
        voice_frame.grid(row=0, column=2, padx=(8, 14), pady=8)
        
        # Auto-detect state (controlled via system tray menu)
        self._auto_detect_var = ctk.BooleanVar(value=True)
        
        self._voice_var = ctk.StringVar(value="Aria")
        self._voice_dropdown = ctk.CTkComboBox(
            voice_frame,
            values=list(VOICE_OPTIONS.keys()),
            variable=self._voice_var,
            width=160,
            height=40,
            corner_radius=12,
            fg_color=COLORS["bg_card_glass"],
            border_color=COLORS["border_subtle"],
            button_color=COLORS["bg_card_glass"],
            button_hover_color=COLORS["border_subtle"],
            dropdown_fg_color=COLORS["bg_card"],
            dropdown_hover_color=COLORS["bg_card_glass"],
            font=ctk.CTkFont(size=13),
            state="disabled"  # Disabled when auto-detect is on
        )
        self._voice_dropdown.grid(row=0, column=0)
        
        # Tooltip for disabled voice dropdown
        self._voice_tooltip = None
        self._voice_dropdown.bind("<Enter>", self._show_voice_tooltip)
        self._voice_dropdown.bind("<Leave>", self._hide_voice_tooltip)
        
        # Volume slider (compact)
        self._volume_slider = ctk.CTkSlider(
            voice_frame,
            from_=0,
            to=1,
            width=130,
            height=16,
            button_color=COLORS["accent_purple"],
            button_hover_color=COLORS["accent_cyan"],
            progress_color=COLORS["accent_purple"],
            fg_color=COLORS["border_subtle"],
            command=self._on_volume_change
        )
        self._volume_slider.set(0.8)
        self._volume_slider.grid(row=1, column=0, pady=(4, 0))
        
        # Progress indicator (hidden by default)
        self._progress = ctk.CTkProgressBar(
            pill_container,
            width=200,
            height=4,
            corner_radius=2,
            fg_color=COLORS["border_subtle"],
            progress_color=COLORS["accent_purple"]
        )
        self._progress.set(0)
    
    def _cycle_speed(self) -> None:
        """Cycle through speed options."""
        speeds = list(SPEED_OPTIONS.keys())
        current = self._speed_var.get()
        try:
            idx = speeds.index(current)
            next_idx = (idx + 1) % len(speeds)
            self._speed_var.set(speeds[next_idx])
        except ValueError:
            self._speed_var.set("1.0x")
    
    def _update_status(self, main_text: str, subtitle: str = "") -> None:
        """Update the hero card status display."""
        self._status_label.configure(text=main_text)
        self._status_text = main_text  # Store for compact view
        self._subtitle_label.configure(text=subtitle)

    def _estimate_generation_seconds(self, char_count: int) -> float:
        if not self._generation_durations:
            return min(30.0, 0.8 + (char_count * 0.015))
        avg = sum(self._generation_durations) / len(self._generation_durations)
        per_char = max(0.003, avg / max(1, char_count))
        return min(60.0, 0.6 + (char_count * per_char))

    def _start_generation_feedback(self, char_count: int) -> None:
        if self._generation_feedback_id:
            try:
                self.after_cancel(self._generation_feedback_id)
            except Exception:
                pass
            self._generation_feedback_id = None

        self._generation_started_at = time.time()
        expected = self._estimate_generation_seconds(char_count)

        def tick() -> None:
            if not self._is_generating or not self._generation_started_at:
                return

            elapsed = time.time() - self._generation_started_at
            remaining = max(0.0, expected - elapsed)
            if elapsed < expected:
                self._subtitle_label.configure(text=f"Generating audio… {elapsed:.1f}s (ETA {remaining:.1f}s)")
            else:
                self._subtitle_label.configure(text=f"Generating audio… {elapsed:.1f}s")

            self._generation_feedback_id = self.after(200, tick)

        tick()

    def _stop_generation_feedback(self) -> None:
        if self._generation_feedback_id:
            try:
                self.after_cancel(self._generation_feedback_id)
            except Exception:
                pass
            self._generation_feedback_id = None

        if self._generation_started_at:
            duration = time.time() - self._generation_started_at
            self._generation_durations.append(duration)
        self._generation_started_at = None
    
    def _animate_wave(self, playing: bool = False) -> None:
        """Start or stop wave animation based on playback state."""
        if playing:
            self._wave_animating = True
            for bar in self._wave_bars:
                bar.configure(fg_color=COLORS["accent_purple"])
            self._run_wave_animation()
        else:
            self._wave_animating = False
            # Reset to default state
            for i, bar in enumerate(self._wave_bars):
                bar.configure(
                    fg_color=COLORS["text_muted"],
                    height=self._wave_heights[i]
                )
    
    def _run_wave_animation(self) -> None:
        """Run one frame of wave animation."""
        if not self._wave_animating:
            return
        
        import random
        
        # Animate each bar with slightly random heights
        for i, bar in enumerate(self._wave_bars):
            base_height = self._wave_heights[i]
            # Add randomness for organic feel - smaller range for compact bars
            new_height = base_height + random.randint(-3, 4)
            new_height = max(2, min(14, new_height))  # Clamp to max height
            bar.configure(height=new_height)
        
        self._wave_frame += 1
        # Schedule next frame (roughly 10 fps)
        self.after(100, self._run_wave_animation)
    
    # --- Settings & State ---
    
    def _apply_saved_settings(self) -> None:
        """Apply saved settings to UI."""
        # Map old voice format to new
        saved_voice = self._settings.voice
        if " (" in saved_voice:
            saved_voice = saved_voice.split(" (")[0]
        if saved_voice in VOICE_OPTIONS:
            self._voice_var.set(saved_voice)
        self._speed_var.set(self._settings.speed)
        self._volume_slider.set(self._settings.volume)
        
        # Auto-detect language setting
        auto_detect = self._settings.auto_detect_language
        self._auto_detect_var.set(auto_detect)
        self._voice_dropdown.configure(state="disabled" if auto_detect else "readonly")
    
    def _on_voice_change(self, *args) -> None:
        self._settings.voice = self._voice_var.get()
    
    def _on_speed_change(self, *args) -> None:
        self._settings.speed = self._speed_var.get()
    
    def _on_volume_change(self, value: float) -> None:
        if self._audio_player:
            self._audio_player.set_volume(value)
        self._settings.volume = value
    
    def _show_voice_tooltip(self, event) -> None:
        """Show tooltip when hovering over disabled voice dropdown."""
        if self._auto_detect_var.get() and self._voice_tooltip is None:
            # Get position relative to the dropdown
            x = self._voice_dropdown.winfo_rootx()
            y = self._voice_dropdown.winfo_rooty() - 35
            
            # Create tooltip window
            self._voice_tooltip = ctk.CTkToplevel(self)
            self._voice_tooltip.wm_overrideredirect(True)
            self._voice_tooltip.wm_geometry(f"+{x}+{y}")
            self._voice_tooltip.configure(fg_color=COLORS["bg_card"])
            
            # Tooltip label
            label = ctk.CTkLabel(
                self._voice_tooltip,
                text="Disable Auto-Detect in tray menu",
                font=ctk.CTkFont(size=11),
                text_color=COLORS["text_secondary"],
                fg_color=COLORS["bg_card"],
                corner_radius=6,
                padx=8,
                pady=4
            )
            label.pack()
    
    def _hide_voice_tooltip(self, event) -> None:
        """Hide voice dropdown tooltip."""
        if self._voice_tooltip:
            self._voice_tooltip.destroy()
            self._voice_tooltip = None
    
    def _on_text_focus(self, event) -> None:
        current = self._text_input.get("1.0", "end-1c")
        if current == "Paste or type your text here...":
            self._text_input.delete("1.0", "end")
    
    def _update_char_count(self, event=None) -> None:
        text = self._text_input.get("1.0", "end-1c")
        if text == "Paste or type your text here...":
            count = 0
        else:
            count = len(text)
        self._char_count.configure(text=f"{count} characters")
    
    # --- System Tray ---
    
    def _init_system_tray(self) -> None:
        icon_path = get_asset_path('icon_64.png')
        self._system_tray = SystemTray(
            icon_path=icon_path if os.path.exists(icon_path) else None,
            on_show=self._show_window,
            on_quit=self._on_quit,
            on_speak_clipboard=lambda: self.after(0, self._speak_clipboard),
            on_play_pause=lambda: self.after(0, self._on_play),
            on_hotkey_toggle=lambda: self.after(0, self._toggle_hotkey_from_tray),
            on_focus_toggle=lambda: self.after(0, self._toggle_focus_from_tray),
            on_change_hotkey=lambda: self.after(0, self._on_change_hotkey),
            on_auto_detect_toggle=lambda: self.after(0, self._toggle_auto_detect_from_tray),
            on_stop_hotkey_toggle=lambda: self.after(0, self._toggle_stop_hotkey_from_tray),
            on_change_stop_hotkey=lambda: self.after(0, self._on_change_stop_hotkey),
            on_compact_view_toggle=lambda: self.after(0, self._toggle_compact_view_from_tray),
            on_sync_highlight_toggle=lambda: self.after(0, self._toggle_sync_highlight_from_tray),
            get_hotkey_enabled=lambda: self._settings.hotkey_enabled,
            get_stop_hotkey_enabled=lambda: self._settings.stop_hotkey_enabled,
            get_stop_hotkey_text=lambda: self._settings.stop_hotkey.upper(),
            get_focus_enabled=lambda: self._settings.focus_on_hotkey,
            get_hotkey_text=lambda: self._settings.hotkey.upper(),
            get_is_playing=lambda: self._audio_player.is_playing if self._audio_player else False,
            get_auto_detect_enabled=lambda: self._settings.auto_detect_language,
            is_auto_detect_available=lambda: get_detector().is_available,
            get_compact_view_enabled=lambda: self._settings.compact_view_enabled,
            get_sync_highlight_enabled=lambda: self._settings.synchronized_highlighting_enabled,
        )
        self._system_tray.start()
    
    def _apply_window_styling(self) -> None:
        """Apply glassmorphism styling to the main window."""
        if is_windows():
            # Schedule styling after window is fully rendered
            self.after(100, self._apply_pywinstyles)
    
    def _apply_pywinstyles(self) -> None:
        """Apply pywinstyles effects after window is ready."""
        try:
            import pywinstyles
            
            # Ensure window is updated
            self.update_idletasks()
            
            # Apply mica effect on Windows 11, acrylic on Windows 10
            try:
                # Try mica first (Windows 11)
                pywinstyles.apply_style(self, "mica")
                print("[Styling] Applied mica style to main window")
            except Exception:
                # Fall back to acrylic
                pywinstyles.apply_style(self, "acrylic")
                print("[Styling] Applied acrylic style to main window")
            
            # Set dark title bar
            try:
                pywinstyles.change_header_color(self, "#0d0d0d")
            except Exception:
                pass
            
            # Set glowing purple border
            try:
                pywinstyles.change_border_color(self, "#BF5AF2")
            except Exception:
                pass
            
            # Re-apply icon after styling (pywinstyles can reset it)
            self.after(50, self._reapply_icon)
            
        except ImportError:
            print("[Styling] pywinstyles not installed")
        except Exception as e:
            print(f"[Styling] Could not apply window style: {e}")
    
    def _reapply_icon(self) -> None:
        """Re-apply the window icon after styling changes."""
        try:
            icon_path = get_asset_path('app.ico')
            if os.path.exists(icon_path):
                self.iconbitmap(icon_path)
                self._set_taskbar_icon(icon_path)
        except Exception:
            pass
    
    def _set_taskbar_icon(self, icon_path: str) -> None:
        """Set the taskbar icon using Windows API for proper display."""
        try:
            # Get the window handle
            hwnd = ctypes.windll.user32.GetParent(self.winfo_id())
            
            # Load the icon
            # Use LoadImage with LR_LOADFROMFILE flag
            LR_LOADFROMFILE = 0x00000010
            IMAGE_ICON = 1
            
            # Load large icon (32x32)
            hicon_large = ctypes.windll.user32.LoadImageW(
                0, icon_path, IMAGE_ICON, 32, 32, LR_LOADFROMFILE
            )
            
            # Load small icon (16x16)
            hicon_small = ctypes.windll.user32.LoadImageW(
                0, icon_path, IMAGE_ICON, 16, 16, LR_LOADFROMFILE
            )
            
            # Set icons using SendMessage
            WM_SETICON = 0x0080
            ICON_SMALL = 0
            ICON_BIG = 1
            
            if hicon_large:
                ctypes.windll.user32.SendMessageW(hwnd, WM_SETICON, ICON_BIG, hicon_large)
            if hicon_small:
                ctypes.windll.user32.SendMessageW(hwnd, WM_SETICON, ICON_SMALL, hicon_small)
                
        except Exception as e:
            print(f"[Icon] Could not set taskbar icon: {e}")
    
    def _init_compact_view(self) -> None:
        """Initialize the compact glassmorphism view (hidden by default)."""
        # Reset compact view setting on startup - always start with main window
        self._settings.compact_view_enabled = False
        
        try:
            self._compact_view = CompactView(
                parent=self,
                on_play_pause=self._on_play,
                on_stop=self._stop_playback,
                on_speak_clipboard=self._speak_clipboard,
                on_skip_back=self._on_skip_back,
                on_skip_forward=self._on_skip_forward,
                on_close=self._on_compact_view_close,
                on_expand=self._show_main_window,
                get_is_playing=lambda: self._audio_player.is_playing if self._audio_player else False,
                get_status_text=lambda: self._status_text,
            )
            self._compact_view.withdraw()  # Start hidden
            print("[CompactView] Initialized successfully")
        except Exception as e:
            print(f"[CompactView] Failed to initialize: {e}")
            self._compact_view = None
    
    def _toggle_compact_view_from_tray(self) -> None:
        """Toggle compact view mode from system tray."""
        new_state = not self._settings.compact_view_enabled
        self._settings.compact_view_enabled = new_state
        
        if new_state:
            # Enable compact view - hide main window, show compact
            self.withdraw()
            if self._compact_view:
                self._compact_view.show()
            self._show_toast("✨ Compact View enabled", duration=2000)
        else:
            # Disable compact view - show main window, hide compact
            if self._compact_view:
                self._compact_view.hide()
            self.deiconify()
            self.lift()
            self._show_toast("Main window restored", duration=2000)
        
        if self._system_tray:
            self._system_tray.update_menu()
    
    def _on_compact_view_close(self) -> None:
        """Handle compact view close button - disable compact mode and show main."""
        self._settings.compact_view_enabled = False
        # Show main window when compact view is closed
        self.deiconify()
        self.lift()
        if self._system_tray:
            self._system_tray.update_menu()
    
    def _show_main_window(self) -> None:
        """Show the main window and disable compact view."""
        self._settings.compact_view_enabled = False
        if self._compact_view:
            self._compact_view.hide()
        self.deiconify()
        self.lift()
        self.focus_force()
        if self._system_tray:
            self._system_tray.update_menu()
    
    def _on_minimize_to_tray(self) -> None:
        self.withdraw()
        self._minimized_to_tray = True
        self._show_toast("Minimized to tray", duration=2000)
    
    def _show_window(self) -> None:
        self.after(0, self._restore_window)
    
    def _restore_window(self) -> None:
        self.deiconify()
        self.lift()
        self.focus_force()
        self._minimized_to_tray = False
    
    def _on_quit(self) -> None:
        self.after(0, self._on_close)
    
    # --- Toast Notifications ---
    
    def _show_toast(self, message: str, duration: int = 3000) -> None:
        if self._toast_window:
            try:
                self._toast_window.destroy()
            except:
                pass
            self._toast_window = None
        
        toast = ctk.CTkToplevel()
        toast.withdraw()
        toast.overrideredirect(True)
        toast.attributes('-topmost', True)
        toast.attributes('-alpha', 0.95)
        toast.configure(fg_color=COLORS["bg_dark"])
        
        frame = ctk.CTkFrame(
            toast,
            corner_radius=16,
            fg_color=COLORS["bg_card"],
            border_width=1,
            border_color=COLORS["accent_purple"]
        )
        frame.pack(padx=2, pady=2)
        
        label = ctk.CTkLabel(
            frame,
            text=message,
            font=ctk.CTkFont(size=13),
            text_color=COLORS["text_primary"],
            padx=20,
            pady=12
        )
        label.pack()
        
        toast.update_idletasks()
        screen_width = toast.winfo_screenwidth()
        screen_height = toast.winfo_screenheight()
        toast_width = frame.winfo_reqwidth() + 4
        toast_height = frame.winfo_reqheight() + 4
        x = screen_width - toast_width - 20
        y = screen_height - toast_height - 60
        toast.geometry(f"+{x}+{y}")
        
        toast.deiconify()
        self._toast_window = toast
        toast.after(duration, lambda: self._hide_toast(toast))
    
    def _hide_toast(self, toast) -> None:
        try:
            if toast and toast.winfo_exists():
                toast.destroy()
            if self._toast_window == toast:
                self._toast_window = None
        except:
            pass
    
    # --- Hotkey ---
    
    def _register_hotkey(self) -> None:
        """Register the speak hotkey with robust error handling."""
        self._unregister_hotkey()  # Always clean up first
        if not self._settings.hotkey_enabled:
            return
        try:
            hotkey = self._settings.hotkey
            self._hotkey_handle = keyboard.add_hotkey(hotkey, self._on_hotkey_pressed, suppress=True)
            self._hotkey_registered = True
            self._last_hotkey_string = hotkey  # Track for proper removal
            print(f"[Hotkey] Registered speak hotkey: {hotkey}")
        except Exception as e:
            print(f"[Hotkey] Error registering speak hotkey: {e}")
            self._hotkey_registered = False
            self._hotkey_handle = None
    
    def _unregister_hotkey(self) -> None:
        """Unregister the speak hotkey safely."""
        if self._hotkey_handle is not None:
            try:
                keyboard.remove_hotkey(self._hotkey_handle)
                if self._last_hotkey_string:
                    print(f"[Hotkey] Unregistered speak hotkey: {self._last_hotkey_string}")
            except Exception as e:
                print(f"[Hotkey] Error unregistering: {e}")
        self._hotkey_registered = False
        self._last_hotkey_string = None
        self._hotkey_handle = None
    
    def _on_hotkey_pressed(self) -> None:
        """Handle speak hotkey press with error protection."""
        try:
            self.after(0, self._speak_clipboard)
        except Exception as e:
            print(f"[Hotkey] Error in speak callback: {e}")
    
    def _register_stop_hotkey(self) -> None:
        """Register the stop hotkey with robust error handling."""
        self._unregister_stop_hotkey()  # Always clean up first
        if not self._settings.stop_hotkey_enabled:
            return
        try:
            hotkey = self._settings.stop_hotkey
            self._stop_hotkey_handle = keyboard.add_hotkey(hotkey, self._on_stop_hotkey_pressed, suppress=True)
            self._stop_hotkey_registered = True
            self._last_stop_hotkey_string = hotkey  # Track for proper removal
            print(f"[Hotkey] Registered stop hotkey: {hotkey}")
        except Exception as e:
            print(f"[Hotkey] Error registering stop hotkey: {e}")
            self._stop_hotkey_registered = False
            self._stop_hotkey_handle = None
    
    def _unregister_stop_hotkey(self) -> None:
        """Unregister the stop hotkey safely."""
        if self._stop_hotkey_handle is not None:
            try:
                keyboard.remove_hotkey(self._stop_hotkey_handle)
                if self._last_stop_hotkey_string:
                    print(f"[Hotkey] Unregistered stop hotkey: {self._last_stop_hotkey_string}")
            except Exception as e:
                print(f"[Hotkey] Error unregistering stop: {e}")
        self._stop_hotkey_registered = False
        self._last_stop_hotkey_string = None
        self._stop_hotkey_handle = None
    
    def _on_stop_hotkey_pressed(self) -> None:
        """Handle stop hotkey press with error protection."""
        try:
            self.after(0, self._stop_playback)
        except Exception as e:
            print(f"[Hotkey] Error in stop callback: {e}")
    
    def _start_hotkey_watchdog(self) -> None:
        """Start a periodic check that re-registers hotkeys to prevent Windows from unhooking them."""
        self._hotkey_watchdog_check()
    
    def _hotkey_watchdog_check(self) -> None:
        """
        Periodic hotkey health check.
        Windows can silently unhook keyboard hooks due to:
        - Hook timeout (if callback takes too long)
        - System events (sleep/wake, lock screen, UAC)
        - Hook chain issues
        
        This watchdog re-registers hotkeys every 60 seconds to ensure they stay active.
        """
        try:
            # Re-register hotkeys to ensure they're still active
            if self._settings.hotkey_enabled:
                self._register_hotkey()
            if self._settings.stop_hotkey_enabled:
                self._register_stop_hotkey()
        except Exception as e:
            print(f"[Hotkey Watchdog] Error during re-registration: {e}")
        
        # Schedule next check in 60 seconds
        self._hotkey_check_id = self.after(60000, self._hotkey_watchdog_check)
    
    def _stop_playback(self) -> None:
        """Stop all audio playback immediately."""
        if self._audio_player and (self._audio_player.is_playing or self._audio_player.is_paused):
            self._audio_player.stop()
            
            # Stop highlighter
            if self._word_highlighter:
                self._word_highlighter.stop()
            self._clear_highlight()
            
            # Hide RSVP in compact view
            if self._compact_view:
                self._compact_view.hide_rsvp()
            
            self._play_btn.configure(text="▶")
            self._update_status("Stopped", "")
            self._animate_wave(False)
            if self._system_tray:
                self._system_tray.update_menu()
            if self._minimized_to_tray:
                self._show_toast("⏹ Stopped", duration=1500)
    
    def _speak_clipboard(self) -> None:
        try:
            clipboard_text = pyperclip.paste()
            if not clipboard_text or not clipboard_text.strip():
                if self._settings.focus_on_hotkey:
                    self._update_status("Clipboard Empty", "Copy some text first")
                else:
                    self._show_toast("Clipboard is empty")
                return
            
            clipboard_text = clipboard_text.strip()

            current_text = self._text_input.get("1.0", "end-1c").strip()
            if current_text == "Paste or type your text here...":
                current_text = ""
            
            if self._audio_player and self._audio_player.is_playing:
                self._audio_player.stop()
            
            self._text_input.delete("1.0", "end")
            self._text_input.insert("1.0", clipboard_text)
            self._update_char_count()
            
            # Only show main window if not in compact view mode
            if self._settings.focus_on_hotkey and not self._settings.compact_view_enabled:
                self.deiconify()
                self.lift()
                self.focus_force()
            else:
                self._show_toast("🎙 Reading clipboard...")
            
            # Only force regeneration if clipboard text is new compared to current text.
            if clipboard_text != current_text:
                self._last_generated_hash = None
            self._on_play()
            
        except Exception as e:
            self._show_toast(f"Error: {e}")
    
    def _toggle_hotkey_from_tray(self) -> None:
        new_state = not self._settings.hotkey_enabled
        self._settings.hotkey_enabled = new_state
        if new_state:
            self._register_hotkey()
            self._show_toast(f"✓ Hotkey: {self._settings.hotkey.upper()}", duration=2000)
        else:
            self._unregister_hotkey()
            self._show_toast("✗ Hotkey disabled", duration=2000)
    
    def _toggle_focus_from_tray(self) -> None:
        new_state = not self._settings.focus_on_hotkey
        self._settings.focus_on_hotkey = new_state
        if new_state:
            self._show_toast("Window focuses on hotkey", duration=2000)
        else:
            self._show_toast("Plays in background", duration=2000)
    
    def _toggle_auto_detect_from_tray(self) -> None:
        new_state = not self._settings.auto_detect_language
        self._settings.auto_detect_language = new_state
        self._auto_detect_var.set(new_state)
        if new_state:
            self._show_toast("🌐 Auto-detect enabled", duration=2000)
            self._voice_dropdown.configure(state="disabled")
        else:
            self._show_toast("Manual voice selection", duration=2000)
            self._voice_dropdown.configure(state="readonly")
        if self._system_tray:
            self._system_tray.update_menu()
    
    def _toggle_sync_highlight_from_tray(self) -> None:
        """Toggle synchronized highlighting from tray menu."""
        new_state = not self._settings.synchronized_highlighting_enabled
        self._settings.synchronized_highlighting_enabled = new_state
        
        if new_state:
            self._show_toast("✨ Synchronized highlighting enabled", duration=2000)
            # Start highlighter if currently playing
            if self._audio_player and self._audio_player.is_playing and self._current_word_timings:
                if self._word_highlighter:
                    self._word_highlighter.stop()
                self._word_highlighter = WordHighlighter(
                    self._current_word_timings,
                    self._audio_player,
                    self._on_highlight_change
                )
                self._word_highlighter.start()
        else:
            self._show_toast("Synchronized highlighting disabled", duration=2000)
            # Stop and clear highlighting
            if self._word_highlighter:
                self._word_highlighter.stop()
            self._clear_highlight()
            if self._compact_view:
                self._compact_view.hide_rsvp()
        
        if self._system_tray:
            self._system_tray.update_menu()
    
    def _toggle_stop_hotkey_from_tray(self) -> None:
        new_state = not self._settings.stop_hotkey_enabled
        self._settings.stop_hotkey_enabled = new_state
        if new_state:
            self._register_stop_hotkey()
            self._show_toast(f"✓ Stop Hotkey: {self._settings.stop_hotkey.upper()}", duration=2000)
        else:
            self._unregister_stop_hotkey()
            self._show_toast("✗ Stop hotkey disabled", duration=2000)
    
    def _on_change_hotkey(self) -> None:
        self._unregister_hotkey()
        
        dialog = ctk.CTkToplevel(self)
        dialog.title("Set Hotkey")
        dialog.geometry("350x160")
        dialog.resizable(False, False)
        dialog.transient(self)
        dialog.grab_set()
        dialog.configure(fg_color=COLORS["bg_dark"])
        
        dialog.update_idletasks()
        x = self.winfo_x() + (self.winfo_width() - 350) // 2
        y = self.winfo_y() + (self.winfo_height() - 160) // 2
        dialog.geometry(f"+{x}+{y}")
        
        label = ctk.CTkLabel(
            dialog,
            text="Press your hotkey combination",
            font=ctk.CTkFont(size=14),
            text_color=COLORS["text_primary"]
        )
        label.pack(pady=(25, 15))
        
        hotkey_var = ctk.StringVar(value="Waiting...")
        hotkey_display = ctk.CTkLabel(
            dialog,
            textvariable=hotkey_var,
            font=ctk.CTkFont(size=18, weight="bold"),
            text_color=COLORS["accent_purple"]
        )
        hotkey_display.pack(pady=10)
        
        captured = {"value": None}
        
        def on_key(event):
            parts = []
            if event.state & 0x4:
                parts.append("ctrl")
            if event.state & 0x20000 or event.state & 0x8:
                parts.append("alt")
            if event.state & 0x1:
                parts.append("shift")
            key = event.keysym.lower()
            if key not in ("control_l", "control_r", "alt_l", "alt_r", "shift_l", "shift_r"):
                if parts:
                    parts.append(key)
                    hotkey_str = "+".join(parts)
                    captured["value"] = hotkey_str
                    hotkey_var.set(hotkey_str.upper())
        
        dialog.bind("<KeyPress>", on_key)
        
        def save():
            if captured["value"]:
                self._settings.hotkey = captured["value"]
                self._hotkey_indicator.configure(text=f"⌨ {captured['value'].upper()}")
                self._show_toast(f"✓ Hotkey: {captured['value'].upper()}", duration=2000)
            dialog.destroy()
            if self._settings.hotkey_enabled:
                self._register_hotkey()
        
        def cancel():
            dialog.destroy()
            if self._settings.hotkey_enabled:
                self._register_hotkey()
        
        btn_frame = ctk.CTkFrame(dialog, fg_color="transparent")
        btn_frame.pack(pady=15)
        
        ctk.CTkButton(
            btn_frame, text="Save", command=save, width=80,
            fg_color=COLORS["accent_purple"], hover_color="#9945C7"
        ).grid(row=0, column=0, padx=5)
        
        ctk.CTkButton(
            btn_frame, text="Cancel", command=cancel, width=80,
            fg_color=COLORS["bg_card_glass"], hover_color=COLORS["border_subtle"]
        ).grid(row=0, column=1, padx=5)
        
        dialog.protocol("WM_DELETE_WINDOW", cancel)
    
    def _on_change_stop_hotkey(self) -> None:
        self._unregister_stop_hotkey()
        
        dialog = ctk.CTkToplevel(self)
        dialog.title("Set Stop Hotkey")
        dialog.geometry("350x160")
        dialog.resizable(False, False)
        dialog.transient(self)
        dialog.grab_set()
        dialog.configure(fg_color=COLORS["bg_dark"])
        
        dialog.update_idletasks()
        x = self.winfo_x() + (self.winfo_width() - 350) // 2
        y = self.winfo_y() + (self.winfo_height() - 160) // 2
        dialog.geometry(f"+{x}+{y}")
        
        ctk.CTkLabel(
            dialog, text="Press your desired stop hotkey:",
            font=ctk.CTkFont(size=14), text_color=COLORS["text_primary"]
        ).pack(pady=(20, 10))
        
        hotkey_var = ctk.StringVar(value=self._settings.stop_hotkey.upper())
        ctk.CTkLabel(
            dialog, textvariable=hotkey_var,
            font=ctk.CTkFont(size=18, weight="bold"),
            text_color=COLORS["accent_purple"]
        ).pack(pady=10)
        
        captured = {"value": ""}
        
        def on_key(event):
            parts = []
            if event.state & 0x4:
                parts.append("ctrl")
            if event.state & 0x20000 or event.state & 0x8:
                parts.append("alt")
            if event.state & 0x1:
                parts.append("shift")
            key = event.keysym.lower()
            if key not in ("control_l", "control_r", "alt_l", "alt_r", "shift_l", "shift_r"):
                if parts:
                    parts.append(key)
                    hotkey_str = "+".join(parts)
                    captured["value"] = hotkey_str
                    hotkey_var.set(hotkey_str.upper())
        
        dialog.bind("<KeyPress>", on_key)
        
        def save():
            if captured["value"]:
                self._settings.stop_hotkey = captured["value"]
                self._show_toast(f"✓ Stop Hotkey: {captured['value'].upper()}", duration=2000)
            dialog.destroy()
            if self._settings.stop_hotkey_enabled:
                self._register_stop_hotkey()
        
        def cancel():
            dialog.destroy()
            if self._settings.stop_hotkey_enabled:
                self._register_stop_hotkey()
        
        btn_frame = ctk.CTkFrame(dialog, fg_color="transparent")
        btn_frame.pack(pady=15)
        
        ctk.CTkButton(
            btn_frame, text="Save", command=save, width=80,
            fg_color=COLORS["accent_purple"], hover_color="#9945C7"
        ).grid(row=0, column=0, padx=5)
        
        ctk.CTkButton(
            btn_frame, text="Cancel", command=cancel, width=80,
            fg_color=COLORS["bg_card_glass"], hover_color=COLORS["border_subtle"]
        ).grid(row=0, column=1, padx=5)
        
        dialog.protocol("WM_DELETE_WINDOW", cancel)
    
    # --- Backend Init ---
    
    def _initialize_backends(self) -> None:
        self._tts_manager = TTSManager()
        # AudioPlayer uses already-initialized pygame mixer
        self._audio_player = AudioPlayer(on_playback_end=self._on_playback_end, skip_mixer_init=True)
        self.after(0, self._on_backends_ready)
    
    def _on_backends_ready(self) -> None:
        # Check if language detection is available
        detector = get_detector()
        if detector.is_available:
            print("[Startup] Language detection: AVAILABLE")
            if self._auto_detect_var.get():
                self._update_status("Sileti Ready", "🌐 Auto-detect enabled")
            else:
                self._update_status("Sileti Ready", "Paste text or use hotkey")
        else:
            print("[Startup] Language detection: NOT AVAILABLE - lingua-py not installed")
            self._update_status("Sileti Ready", "⚠ Install lingua for auto-detect")
            # Auto-detect unavailable - force manual mode
            self._auto_detect_var.set(False)
            self._voice_dropdown.configure(state="readonly")
        
        self._play_btn.configure(state="normal")
        self._speak_btn.configure(state="normal")
        if self._audio_player:
            self._audio_player.set_volume(self._settings.volume)
    
    def _on_playback_end(self) -> None:
        # Stop highlighter when playback ends
        if self._word_highlighter:
            self._word_highlighter.stop()
        self._clear_highlight()
        if self._compact_view:
            self._compact_view.hide_rsvp()
        
        self.after(0, self._update_playback_ui)
    
    def _update_playback_ui(self) -> None:
        if self._audio_player:
            state = self._audio_player.state
            if state == PlaybackState.PLAYING:
                self._play_btn.configure(text="⏸")
                self._is_playing = True
            else:
                self._play_btn.configure(text="▶")
                self._is_playing = False
                self._update_status("Sileti Ready", "")
                self._animate_wave(False)
                if self._minimized_to_tray:
                    self._show_toast("✓ Complete", duration=2000)
        # Refresh tray menu to update Play/Pause text
        if self._system_tray:
            self._system_tray.update_menu()
    
    # --- Playback ---
    
    def _get_content_hash(self) -> str:
        text = self._text_input.get("1.0", "end-1c").strip()
        voice = self._voice_var.get()
        speed = self._speed_var.get()
        return hashlib.md5(f"{text}|{voice}|{speed}".encode()).hexdigest()
    
    def _needs_regeneration(self) -> bool:
        if not self._current_audio_file or not os.path.exists(self._current_audio_file):
            return True
        return self._get_content_hash() != self._last_generated_hash
    
    def _get_text_for_speech(self, load_clipboard_if_empty: bool = False) -> Optional[str]:
        """
        Get text ready for speech generation.
        Returns the text string, or None if no text is available.
        This is pure logic - no UI side effects.
        """
        text = self._text_input.get("1.0", "end-1c").strip()
        
        # Check if text area is empty or has placeholder
        is_empty = not text or text == "Paste or type your text here..."
        
        if is_empty and load_clipboard_if_empty:
            try:
                clipboard_text = pyperclip.paste()
                if clipboard_text and clipboard_text.strip():
                    return clipboard_text.strip()
            except Exception:
                pass
            return None
        
        if is_empty:
            return None
        
        return text
    
    def _on_speak(self) -> None:
        """
        Speak button: Acts like the hotkey - always checks clipboard.
        - Always reads clipboard
        - If clipboard has NEW content, paste it and generate
        - If clipboard same as text area, just play existing audio (no regeneration)
        - If clipboard empty, use existing text area content
        """
        if self._is_generating:
            return
        
        # Step 1: Stop any current playback
        if self._audio_player and (self._audio_player.is_playing or self._audio_player.is_paused):
            self._audio_player.stop()
            self._animate_wave(False)
        
        # Step 2: Always check clipboard (like hotkey does)
        try:
            clipboard_text = pyperclip.paste()
            clipboard_text = clipboard_text.strip() if clipboard_text else ""
        except Exception:
            clipboard_text = ""
        
        current_text = self._text_input.get("1.0", "end-1c").strip()
        if current_text == "Paste or type your text here...":
            current_text = ""
        
        # Step 3: Determine what to do
        if clipboard_text and clipboard_text != current_text:
            # NEW clipboard content - paste it and force regeneration
            self._text_input.delete("1.0", "end")
            self._text_input.insert("1.0", clipboard_text)
            self._update_char_count()
            self._last_generated_hash = None  # Force regeneration
            self._start_generation()
            return
        
        # Step 4: No new clipboard content - use existing text area
        if not current_text:
            # Nothing in text area and nothing new in clipboard
            self._update_status("No Text", "Copy text to clipboard first")
            return
        
        # Step 5: Text area has content, check if we can reuse audio
        if not self._needs_regeneration() and self._current_audio_file:
            # Reuse existing audio - just play it
            
            # Restart word highlighter if enabled and timings available
            if self._settings.synchronized_highlighting_enabled and self._current_word_timings:
                if self._word_highlighter:
                    self._word_highlighter.stop()
                self._word_highlighter = WordHighlighter(
                    self._current_word_timings,
                    self._audio_player,
                    self._on_highlight_change
                )
                self._word_highlighter.start()
            
            self._audio_player.play(self._current_audio_file)
            self._play_btn.configure(text="⏸")
            self._update_status("Playing", "")
            self._animate_wave(True)
            if self._system_tray:
                self._system_tray.update_menu()
            return
        
        # Step 6: Need to generate new audio
        self._start_generation()
    
    def _on_play(self) -> None:
        """
        Play button: Controls playback state.
        - If playing: pause
        - If paused: resume
        - If stopped with existing audio: replay
        - If no audio: generate new
        Does NOT load from clipboard - requires text in text area.
        """
        if self._is_generating:
            return
        
        # Check for text (no clipboard loading for play button)
        text = self._get_text_for_speech(load_clipboard_if_empty=False)
        if not text:
            self._update_status("No Text", "Enter or paste text first")
            return
        
        try:
            # Currently playing -> pause
            if self._audio_player and self._audio_player.is_playing:
                self._audio_player.pause()
                self._play_btn.configure(text="▶")
                self._update_status("Paused", "")
                self._animate_wave(False)
                if self._system_tray:
                    self._system_tray.update_menu()
                return
            
            # Paused and same content -> resume
            if self._audio_player and self._audio_player.is_paused and not self._needs_regeneration():
                # Restart word highlighter if enabled and timings available
                if self._settings.synchronized_highlighting_enabled and self._current_word_timings:
                    if self._word_highlighter:
                        self._word_highlighter.stop()
                    self._word_highlighter = WordHighlighter(
                        self._current_word_timings,
                        self._audio_player,
                        self._on_highlight_change
                    )
                    self._word_highlighter.start()
                
                self._audio_player.resume()
                self._play_btn.configure(text="⏸")
                self._update_status("Playing", "")
                self._animate_wave(True)
                if self._system_tray:
                    self._system_tray.update_menu()
                return
            
            # Stopped but audio exists for current content -> replay
            if not self._needs_regeneration() and self._current_audio_file:
                # Restart word highlighter if enabled and timings available
                if self._settings.synchronized_highlighting_enabled and self._current_word_timings:
                    if self._word_highlighter:
                        self._word_highlighter.stop()
                    self._word_highlighter = WordHighlighter(
                        self._current_word_timings,
                        self._audio_player,
                        self._on_highlight_change
                    )
                    self._word_highlighter.start()
                
                self._audio_player.play(self._current_audio_file)
                self._play_btn.configure(text="⏸")
                self._update_status("Playing", "")
                self._animate_wave(True)
                if self._system_tray:
                    self._system_tray.update_menu()
                return
            
            # Need new audio -> generate
            self._start_generation()
        except Exception as e:
            self._update_status("Error", str(e))
    
    def _start_generation(self) -> None:
        self._is_generating = True
        self._play_btn.configure(state="disabled", text="...")
        self._speak_btn.configure(state="disabled", text="⏳ Generating...")
        
        text = self._text_input.get("1.0", "end-1c").strip()
        self._start_generation_feedback(len(text))
        speed = SPEED_OPTIONS.get(self._speed_var.get(), "+0%")
        
        # Determine voice - auto-detect or manual selection
        if self._auto_detect_var.get():
            detector = get_detector()
            if detector.is_available:
                lang_code, lang_name, voice_id = detector.detect(text)
                print(f"[Language Detection] Detected: {lang_name} ({lang_code}) -> {voice_id}")
                self._update_status(f"🌐 {lang_name} Detected", f"Using {voice_id.split('-')[0]}-{voice_id.split('-')[1]} voice")
                if self._minimized_to_tray:
                    self._show_toast(f"🌐 {lang_name} Detected", duration=2000)
            else:
                print("[Language Detection] lingua-py NOT available, defaulting to English")
                voice_id = "en-US-AriaNeural"
                self._update_status("Generating", "Auto-detect unavailable, using English")
        else:
            voice_name = self._voice_var.get()
            voice_id = VOICE_OPTIONS.get(voice_name, "en-US-AriaNeural")
            self._update_status("Generating", f"Using {voice_name}")
            if self._minimized_to_tray:
                self._show_toast("⏳ Generating audio...", duration=2000)
        
        # Show progress
        self._progress.grid(row=1, column=0, pady=(10, 0))
        self._progress.configure(mode="indeterminate")
        self._progress.start()
        
        self._pending_hash = self._get_content_hash()
        
        thread = threading.Thread(
            target=self._generate_speech,
            args=(text, voice_id, speed),
            daemon=True
        )
        thread.start()
    
    def _generate_speech(self, text: str, voice: str, speed: str) -> None:
        max_retries = 3
        retry_delay = 1.0
        
        for attempt in range(max_retries):
            try:
                temp_dir = tempfile.gettempdir()
                output_file = os.path.join(temp_dir, f"sileti_{uuid.uuid4().hex}.mp3")
                
                communicate = edge_tts.Communicate(text, voice, rate=speed, boundary="WordBoundary")
                
                # Capture word timings during generation
                word_timings = []
                
                # Use async stream to capture word boundaries
                async def generate_with_timings():
                    with open(output_file, "wb") as audio_file:
                        async for chunk in communicate.stream():
                            if chunk["type"] == "audio":
                                audio_file.write(chunk["data"])
                            elif chunk["type"] == "WordBoundary":
                                # edge-tts WordBoundary provides offset/duration/text, but NOT character offsets.
                                # We'll map text -> char_start/char_len after generation.
                                word_timings.append({
                                    "offset_ms": chunk.get("offset", 0) / 10000,  # Convert to ms
                                    "duration_ms": chunk.get("duration", 0) / 10000,
                                    "text": chunk.get("text", "")
                                })
                
                loop = asyncio.new_event_loop()
                asyncio.set_event_loop(loop)
                try:
                    loop.run_until_complete(generate_with_timings())
                finally:
                    loop.close()
                
                # Verify file was created and has content
                if os.path.exists(output_file) and os.path.getsize(output_file) > 0:
                    # Map WordBoundary text back to character ranges within the original input text.
                    mapped_word_timings: List[Dict] = []
                    search_pos = 0
                    for w in word_timings:
                        token = (w.get("text") or "").strip()
                        if not token:
                            continue

                        idx = text.find(token, search_pos)
                        if idx < 0:
                            # Fallback: case-insensitive search
                            idx = text.lower().find(token.lower(), search_pos)
                        if idx < 0:
                            # If we cannot map, skip this boundary (prevents selecting 0-length ranges)
                            continue

                        mapped_word_timings.append({
                            "offset_ms": w.get("offset_ms", 0),
                            "duration_ms": w.get("duration_ms", 0),
                            "text": w.get("text", ""),
                            "char_start": idx,
                            "char_len": len(token)
                        })
                        search_pos = idx + len(token)

                    old_file = self._current_audio_file
                    if old_file and old_file != output_file and os.path.exists(old_file):
                        if not (self._audio_player and (self._audio_player.is_playing or self._audio_player.is_paused)):
                            try:
                                os.remove(old_file)
                            except Exception:
                                pass
                    self._current_audio_file = output_file
                    self._current_word_timings = mapped_word_timings  # Store mapped timings
                    self._last_generated_hash = self._pending_hash
                    file_to_play = output_file
                    self.after(0, lambda f=file_to_play: self._on_speech_ready(f))
                    return
                else:
                    raise Exception("No audio data received")
                
            except Exception as e:
                if attempt < max_retries - 1:
                    time.sleep(retry_delay)
                    retry_delay *= 2  # Exponential backoff
                else:
                    error_msg = str(e)
                    if "No audio" in error_msg or "verify" in error_msg.lower():
                        error_msg = "Network error. Please check connection and try again."
                    self.after(0, lambda msg=error_msg: self._on_speech_error(msg))
    
    def _on_speech_ready(self, filepath: str) -> None:
        self._is_generating = False
        self._stop_generation_feedback()
        self._progress.stop()
        self._progress.grid_remove()
        
        self._play_btn.configure(state="normal")
        self._speak_btn.configure(state="normal", text="🔊 Speak")
        self._skip_back_btn.configure(state="normal")
        self._skip_fwd_btn.configure(state="normal")
        
        if self._audio_player:
            self._audio_player.set_volume(self._volume_slider.get())
            
            # Start word highlighter if enabled and timings available
            if self._settings.synchronized_highlighting_enabled and self._current_word_timings:
                if self._word_highlighter:
                    self._word_highlighter.stop()
                self._word_highlighter = WordHighlighter(
                    self._current_word_timings,
                    self._audio_player,
                    self._on_highlight_change
                )
                self._word_highlighter.start()
            
            self._audio_player.play(filepath)
            self._play_btn.configure(text="⏸")
            self._update_status("Playing", "")
            self._animate_wave(True)
            if self._system_tray:
                self._system_tray.update_menu()
            
            if self._minimized_to_tray or not self._settings.focus_on_hotkey:
                self._show_toast("▶ Playing...", duration=2000)
    
    def _on_speech_error(self, error: str) -> None:
        self._is_generating = False
        self._stop_generation_feedback()
        self._progress.stop()
        self._progress.grid_remove()
        self._play_btn.configure(state="normal", text="▶")
        self._speak_btn.configure(state="normal", text="🔊 Speak")
        self._update_status("Error", error)
    
    def _on_skip_back(self) -> None:
        if self._audio_player and self._current_audio_file:
            self._audio_player.skip_backward(5.0)
    
    def _on_skip_forward(self) -> None:
        if self._audio_player and self._current_audio_file:
            self._audio_player.skip_forward(5.0)
    
    # --- Word Highlighting ---
    
    def _on_highlight_change(self, word_data: Dict) -> None:
        """Callback from WordHighlighter - marshals to main thread."""
        self.after(0, lambda: self._apply_highlight(word_data))
    
    def _apply_highlight(self, word_data: Dict) -> None:
        """Apply highlight in main window + update RSVP in compact view."""
        if not self._settings.synchronized_highlighting_enabled:
            return
        
        # Main window: use selection for highlighting (tags don't work with CTkTextbox)
        if not self._settings.compact_view_enabled:
            try:
                start_idx = f"1.0 + {word_data['char_start']}c"
                end_idx = f"1.0 + {word_data['char_start'] + word_data['char_len']}c"
                
                # Access internal tkinter Text widget
                text_widget = self._text_input._textbox if hasattr(self._text_input, '_textbox') else self._text_input
                
                # Clear previous selection
                text_widget.tag_remove("sel", "1.0", "end")
                
                # Set new selection (this will be highlighted in purple)
                text_widget.tag_add("sel", start_idx, end_idx)
                
                # Smart scroll (only if not visible)
                if not self._is_word_visible(start_idx):
                    self._text_input.see(start_idx)
                
                self._last_highlighted_range = (start_idx, end_idx)
            except Exception as e:
                print(f"[Highlighting] Error applying highlight: {e}")
        
        # Compact view: RSVP flash
        if self._settings.compact_view_enabled and self._compact_view:
            try:
                self._compact_view.update_rsvp_word(word_data.get('text', ''))
            except Exception as e:
                print(f"[RSVP] Error updating RSVP: {e}")
    
    def _is_word_visible(self, index: str) -> bool:
        """Check if text at index is visible in text widget."""
        try:
            # Access internal tkinter Text widget for bbox check
            text_widget = self._text_input._textbox if hasattr(self._text_input, '_textbox') else self._text_input
            bbox = text_widget.bbox(index)
            return bbox is not None
        except Exception:
            return False
    
    def _clear_highlight(self) -> None:
        """Clear all highlighting."""
        try:
            # Access internal tkinter Text widget and clear selection
            text_widget = self._text_input._textbox if hasattr(self._text_input, '_textbox') else self._text_input
            text_widget.tag_remove("sel", "1.0", "end")
            self._last_highlighted_range = None
        except Exception:
            pass
    
    # --- Cleanup ---
    
    def _on_close(self) -> None:
        # Cancel hotkey watchdog
        if self._hotkey_check_id:
            self.after_cancel(self._hotkey_check_id)
            self._hotkey_check_id = None
        
        # Unregister all hotkeys
        self._unregister_hotkey()
        self._unregister_stop_hotkey()
        
        # Destroy compact view
        if self._compact_view:
            try:
                self._compact_view.destroy()
            except Exception:
                pass
            self._compact_view = None
        
        if self._system_tray:
            self._system_tray.stop()
        
        self._settings.save()
        
        if self._audio_player:
            self._audio_player.shutdown()
        if self._tts_manager:
            self._tts_manager.shutdown()
        
        if self._current_audio_file and os.path.exists(self._current_audio_file):
            try:
                os.remove(self._current_audio_file)
            except:
                pass
        
        self.destroy()


def main():
    app = SiletiApp()
    app.mainloop()


if __name__ == "__main__":
    main()
