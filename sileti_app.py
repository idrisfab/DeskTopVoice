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
from typing import Optional
import asyncio
import edge_tts
import keyboard
import pyperclip

from winvoice import TTSManager
from audio_player import AudioPlayer, PlaybackState
from settings import SettingsManager
from tray import SystemTray

# App info
APP_NAME = "Sileti"
APP_VERSION = "2.0.0"

# Premium Color Palette
COLORS = {
    "bg_dark": "#121212",           # Deep matte charcoal
    "bg_card": "#1E1E1E",           # Card background
    "bg_card_glass": "#252525",     # Glassmorphism card
    "accent_purple": "#BF5AF2",     # Electric Purple
    "accent_cyan": "#32D74B",       # Cyan/Green accent
    "accent_gradient_start": "#BF5AF2",
    "accent_gradient_end": "#32D74B",
    "text_primary": "#FFFFFF",
    "text_secondary": "#8E8E93",
    "text_muted": "#636366",
    "border_subtle": "#2C2C2E",
    "border_glow": "#BF5AF2",
}

def get_asset_path(filename: str) -> str:
    """Get the path to an asset file, works for dev and PyInstaller."""
    if getattr(sys, 'frozen', False):
        base_path = sys._MEIPASS
    else:
        base_path = os.path.dirname(os.path.abspath(__file__))
    return os.path.join(base_path, 'assets', filename)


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
        
        # Set window icon
        icon_path = get_asset_path('app.ico')
        if os.path.exists(icon_path):
            self.iconbitmap(icon_path)
        
        # Force dark mode
        ctk.set_appearance_mode("dark")
        
        # State
        self._tts_manager: Optional[TTSManager] = None
        self._audio_player: Optional[AudioPlayer] = None
        self._current_audio_file: Optional[str] = None
        self._is_generating = False
        self._last_generated_hash: Optional[str] = None
        self._hotkey_registered = False
        self._system_tray: Optional[SystemTray] = None
        self._minimized_to_tray = False
        self._toast_window: Optional[ctk.CTkToplevel] = None
        self._status_text = "Clipboard Ready"
        self._is_playing = False
        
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
        self._init_system_tray()
    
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
        
        # Main glass card
        self._hero_card = ctk.CTkFrame(
            card_container,
            fg_color=COLORS["bg_card_glass"],
            corner_radius=24,
            border_width=1,
            border_color=COLORS["border_subtle"]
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
        
        # Character count
        self._char_count = ctk.CTkLabel(
            input_frame,
            text="0 characters",
            font=ctk.CTkFont(size=11),
            text_color=COLORS["text_muted"]
        )
        self._char_count.grid(row=1, column=0, sticky="e", pady=(4, 0))
        
        # Wave decoration (visual indicator)
        self._create_wave_indicator(self._hero_card)
    
    def _create_wave_indicator(self, parent) -> None:
        """Create subtle wave/sound indicator."""
        wave_frame = ctk.CTkFrame(parent, fg_color="transparent", height=24)
        wave_frame.grid(row=2, column=0, sticky="ew", padx=20, pady=(0, 12))
        wave_frame.grid_columnconfigure(0, weight=1)
        
        # Sound wave bars container
        self._wave_container = ctk.CTkFrame(wave_frame, fg_color="transparent")
        self._wave_container.grid(row=0, column=0)
        
        # Create wave bars
        self._wave_bars = []
        for i in range(7):
            bar = ctk.CTkFrame(
                self._wave_container,
                width=4,
                height=8,
                corner_radius=2,
                fg_color=COLORS["text_muted"]
            )
            bar.grid(row=0, column=i, padx=3)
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
        
        # Right side: Voice dropdown
        voice_frame = ctk.CTkFrame(self._control_pill, fg_color="transparent")
        voice_frame.grid(row=0, column=2, padx=(8, 14), pady=8)
        
        self._voice_var = ctk.StringVar(value="Aria")
        self._voice_dropdown = ctk.CTkComboBox(
            voice_frame,
            values=list(VOICE_OPTIONS.keys()),
            variable=self._voice_var,
            width=100,
            height=40,
            corner_radius=12,
            fg_color=COLORS["bg_card_glass"],
            border_color=COLORS["border_subtle"],
            button_color=COLORS["bg_card_glass"],
            button_hover_color=COLORS["border_subtle"],
            dropdown_fg_color=COLORS["bg_card"],
            dropdown_hover_color=COLORS["bg_card_glass"],
            font=ctk.CTkFont(size=13),
            state="readonly"
        )
        self._voice_dropdown.grid(row=0, column=0)
        
        # Volume slider (compact)
        self._volume_slider = ctk.CTkSlider(
            voice_frame,
            from_=0,
            to=1,
            width=80,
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
        if subtitle:
            self._subtitle_label.configure(text=subtitle)
    
    def _animate_wave(self, playing: bool = False) -> None:
        """Animate wave bars based on playback state."""
        for i, bar in enumerate(self._wave_bars):
            if playing:
                bar.configure(fg_color=COLORS["accent_purple"])
            else:
                bar.configure(fg_color=COLORS["text_muted"])
    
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
    
    def _on_voice_change(self, *args) -> None:
        self._settings.voice = self._voice_var.get()
    
    def _on_speed_change(self, *args) -> None:
        self._settings.speed = self._speed_var.get()
    
    def _on_volume_change(self, value: float) -> None:
        if self._audio_player:
            self._audio_player.set_volume(value)
        self._settings.volume = value
    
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
            get_hotkey_enabled=lambda: self._settings.hotkey_enabled,
            get_focus_enabled=lambda: self._settings.focus_on_hotkey,
            get_hotkey_text=lambda: self._settings.hotkey.upper(),
            get_is_playing=lambda: self._audio_player.is_playing if self._audio_player else False,
        )
        self._system_tray.start()
    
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
        if self._hotkey_registered:
            self._unregister_hotkey()
        if not self._settings.hotkey_enabled:
            return
        try:
            hotkey = self._settings.hotkey
            keyboard.add_hotkey(hotkey, self._on_hotkey_pressed, suppress=True)
            self._hotkey_registered = True
        except Exception as e:
            print(f"Hotkey error: {e}")
    
    def _unregister_hotkey(self) -> None:
        if self._hotkey_registered:
            try:
                keyboard.unhook_all_hotkeys()
                self._hotkey_registered = False
            except:
                pass
    
    def _on_hotkey_pressed(self) -> None:
        self.after(0, self._speak_clipboard)
    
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
            
            if self._audio_player and self._audio_player.is_playing:
                self._audio_player.stop()
            
            self._text_input.delete("1.0", "end")
            self._text_input.insert("1.0", clipboard_text)
            self._update_char_count()
            
            if self._settings.focus_on_hotkey:
                self.deiconify()
                self.lift()
                self.focus_force()
            else:
                self._show_toast("🎙 Reading clipboard...")
            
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
    
    # --- Backend Init ---
    
    def _initialize_backends(self) -> None:
        self._tts_manager = TTSManager()
        # AudioPlayer uses already-initialized pygame mixer
        self._audio_player = AudioPlayer(on_playback_end=self._on_playback_end, skip_mixer_init=True)
        self.after(0, self._on_backends_ready)
    
    def _on_backends_ready(self) -> None:
        self._update_status("Sileti Ready", "Paste text or use hotkey")
        self._play_btn.configure(state="normal")
        if self._audio_player:
            self._audio_player.set_volume(self._settings.volume)
    
    def _on_playback_end(self) -> None:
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
    
    def _on_play(self) -> None:
        if self._is_generating:
            return
        
        text = self._text_input.get("1.0", "end-1c").strip()
        if not text or text == "Paste or type your text here...":
            self._update_status("No Text", "Enter or paste text first")
            if self._minimized_to_tray:
                self._show_toast("⚠ No text to play", duration=2000)
            return
        
        try:
            if self._audio_player and self._audio_player.is_playing:
                self._audio_player.pause()
                self._play_btn.configure(text="▶")
                self._update_status("Paused", "")
                self._animate_wave(False)
                if self._system_tray:
                    self._system_tray.update_menu()
                if self._minimized_to_tray:
                    self._show_toast("⏸ Paused", duration=2000)
                return
            
            if self._audio_player and self._audio_player.is_paused and not self._needs_regeneration():
                self._audio_player.resume()
                self._play_btn.configure(text="⏸")
                self._update_status("Playing", "")
                self._animate_wave(True)
                if self._system_tray:
                    self._system_tray.update_menu()
                if self._minimized_to_tray:
                    self._show_toast("▶ Resumed", duration=2000)
                return
            
            if not self._needs_regeneration() and self._current_audio_file:
                self._audio_player.play(self._current_audio_file)
                self._play_btn.configure(text="⏸")
                self._update_status("Playing", "")
                self._animate_wave(True)
                if self._system_tray:
                    self._system_tray.update_menu()
                if self._minimized_to_tray:
                    self._show_toast("▶ Playing...", duration=2000)
                return
            
            self._start_generation()
        except Exception as e:
            self._update_status("Error", str(e))
    
    def _start_generation(self) -> None:
        self._is_generating = True
        self._play_btn.configure(state="disabled", text="...")
        self._update_status("Generating", "Creating audio...")
        if self._minimized_to_tray:
            self._show_toast("⏳ Generating audio...", duration=2000)
        
        # Show progress
        self._progress.grid(row=1, column=0, pady=(10, 0))
        self._progress.configure(mode="indeterminate")
        self._progress.start()
        
        text = self._text_input.get("1.0", "end-1c").strip()
        voice_name = self._voice_var.get()
        voice_id = VOICE_OPTIONS.get(voice_name, "en-US-AriaNeural")
        speed = SPEED_OPTIONS.get(self._speed_var.get(), "+0%")
        
        self._pending_hash = self._get_content_hash()
        
        thread = threading.Thread(
            target=self._generate_speech,
            args=(text, voice_id, speed),
            daemon=True
        )
        thread.start()
    
    def _generate_speech(self, text: str, voice: str, speed: str) -> None:
        print(f"[DEBUG] _generate_speech called: voice={voice}, speed={speed}, text_len={len(text)}")
        max_retries = 3
        retry_delay = 1.0
        
        for attempt in range(max_retries):
            try:
                temp_dir = tempfile.gettempdir()
                output_file = os.path.join(temp_dir, f"sileti_{uuid.uuid4().hex}.mp3")
                print(f"[DEBUG] Attempt {attempt+1}: generating to {output_file}")
                
                loop = asyncio.new_event_loop()
                asyncio.set_event_loop(loop)
                try:
                    communicate = edge_tts.Communicate(text, voice, rate=speed)
                    loop.run_until_complete(communicate.save(output_file))
                finally:
                    loop.close()
                
                # Verify file was created and has content
                if os.path.exists(output_file) and os.path.getsize(output_file) > 0:
                    print(f"[DEBUG] Audio generated successfully: {os.path.getsize(output_file)} bytes")
                    self._current_audio_file = output_file
                    self._last_generated_hash = self._pending_hash
                    # Fix lambda closure issue
                    file_to_play = output_file
                    self.after(0, lambda f=file_to_play: self._on_speech_ready(f))
                    return
                else:
                    raise Exception("No audio data received")
                
            except Exception as e:
                print(f"[DEBUG] Attempt {attempt+1} failed: {e}")
                if attempt < max_retries - 1:
                    time.sleep(retry_delay)
                    retry_delay *= 2  # Exponential backoff
                else:
                    error_msg = str(e)
                    if "No audio" in error_msg or "verify" in error_msg.lower():
                        error_msg = "Network error. Please check connection and try again."
                    self.after(0, lambda msg=error_msg: self._on_speech_error(msg))
    
    def _on_speech_ready(self, filepath: str) -> None:
        print(f"[DEBUG] _on_speech_ready called with: {filepath}")
        self._is_generating = False
        self._progress.stop()
        self._progress.grid_remove()
        
        self._play_btn.configure(state="normal")
        self._skip_back_btn.configure(state="normal")
        self._skip_fwd_btn.configure(state="normal")
        
        print(f"[DEBUG] audio_player exists: {self._audio_player is not None}")
        if self._audio_player:
            vol = self._volume_slider.get()
            print(f"[DEBUG] Setting volume to: {vol}")
            self._audio_player.set_volume(vol)
            print(f"[DEBUG] Calling play with filepath: {filepath}")
            self._audio_player.play(filepath)
            print(f"[DEBUG] Play called successfully")
            self._play_btn.configure(text="⏸")
            self._update_status("Playing", "")
            self._animate_wave(True)
            if self._system_tray:
                self._system_tray.update_menu()
            
            if self._minimized_to_tray or not self._settings.focus_on_hotkey:
                self._show_toast("▶ Playing...", duration=2000)
        else:
            print("[DEBUG] ERROR: audio_player is None!")
    
    def _on_speech_error(self, error: str) -> None:
        self._is_generating = False
        self._progress.stop()
        self._progress.grid_remove()
        self._play_btn.configure(state="normal", text="▶")
        self._update_status("Error", error)
    
    def _on_skip_back(self) -> None:
        if self._audio_player and self._current_audio_file:
            self._audio_player.skip_backward(5.0)
    
    def _on_skip_forward(self) -> None:
        if self._audio_player and self._current_audio_file:
            self._audio_player.skip_forward(5.0)
    
    # --- Cleanup ---
    
    def _on_close(self) -> None:
        self._unregister_hotkey()
        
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
