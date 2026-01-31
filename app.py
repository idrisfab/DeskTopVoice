"""
Desktop Voice - Text-to-Speech Application
A modern Windows TTS application using Edge TTS with playback controls.
"""
import customtkinter as ctk
import threading
import os
import sys
import tempfile
import hashlib
import uuid
from typing import Optional
import asyncio
import edge_tts
import keyboard
import pyperclip

from winvoice import TTSManager
from audio_player import AudioPlayer, PlaybackState
from settings import SettingsManager
from tray import SystemTray

# App version
APP_VERSION = "1.0.0"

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


# Available voices (subset of popular Edge TTS voices)
VOICE_OPTIONS = {
    "Aria (US Female)": "en-US-AriaNeural",
    "Guy (US Male)": "en-US-GuyNeural",
    "Jenny (US Female)": "en-US-JennyNeural",
    "Davis (US Male)": "en-US-DavisNeural",
    "Sara (US Female)": "en-US-SaraNeural",
    "Tony (US Male)": "en-US-TonyNeural",
    "Nancy (US Female)": "en-US-NancyNeural",
    "Ryan (UK Male)": "en-GB-RyanNeural",
    "Sonia (UK Female)": "en-GB-SoniaNeural",
    "Natasha (AU Female)": "en-AU-NatashaNeural",
    "William (AU Male)": "en-AU-WilliamNeural",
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


class TTSApp(ctk.CTk):
    def __init__(self):
        super().__init__()
        
        # Load settings first
        self._settings = SettingsManager()
        
        # Configure window
        self.title("Desktop Voice")
        width, height = self._settings.window_size
        self.geometry(f"{width}x{height}")
        self.minsize(600, 450)
        
        # Set window icon
        icon_path = get_asset_path('app.ico')
        if os.path.exists(icon_path):
            self.iconbitmap(icon_path)
        
        # Set appearance
        ctk.set_appearance_mode("dark")
        ctk.set_default_color_theme("blue")
        
        # Initialize managers
        self._tts_manager: Optional[TTSManager] = None
        self._audio_player: Optional[AudioPlayer] = None
        self._current_audio_file: Optional[str] = None
        self._is_generating = False
        self._last_generated_hash: Optional[str] = None  # Track text+voice+speed combo
        self._hotkey_registered = False
        self._hotkey_handle = None
        self._system_tray: Optional[SystemTray] = None
        self._minimized_to_tray = False
        self._toast_window: Optional[ctk.CTkToplevel] = None
        
        # Create UI
        self._create_ui()
        
        # Apply saved settings to UI
        self._apply_saved_settings()
        
        # Initialize TTS and audio in background
        self._init_thread = threading.Thread(target=self._initialize_backends, daemon=True)
        self._init_thread.start()
        
        # Bind cleanup and settings persistence
        self.protocol("WM_DELETE_WINDOW", self._on_minimize_to_tray)
        self._voice_var.trace_add("write", self._on_voice_change)
        self._speed_var.trace_add("write", self._on_speed_change)
        self.bind("<Configure>", self._on_window_configure)
        
        # Register global hotkey
        self._register_hotkey()
        
        # Initialize system tray
        self._init_system_tray()
    
    def _apply_saved_settings(self) -> None:
        """Apply saved settings to UI elements."""
        self._voice_var.set(self._settings.voice)
        self._speed_var.set(self._settings.speed)
        self._volume_slider.set(self._settings.volume)
    
    def _on_voice_change(self, *args) -> None:
        """Save voice setting when changed."""
        self._settings.voice = self._voice_var.get()
    
    def _on_speed_change(self, *args) -> None:
        """Save speed setting when changed."""
        self._settings.speed = self._speed_var.get()
    
    def _on_window_configure(self, event) -> None:
        """Save window size when resized."""
        if event.widget == self:
            self._settings.window_size = (self.winfo_width(), self.winfo_height())
    
    def _init_system_tray(self) -> None:
        """Initialize the system tray icon."""
        icon_path = get_asset_path('icon_64.png')
        self._system_tray = SystemTray(
            icon_path=icon_path if os.path.exists(icon_path) else None,
            on_show=self._show_window,
            on_quit=self._on_quit,
            on_speak_clipboard=lambda: self.after(0, self._speak_clipboard),
            on_hotkey_toggle=lambda: self.after(0, self._toggle_hotkey_from_tray),
            on_focus_toggle=lambda: self.after(0, self._toggle_focus_from_tray),
            on_change_hotkey=lambda: self.after(0, self._on_change_hotkey),
            get_hotkey_enabled=lambda: self._settings.hotkey_enabled,
            get_focus_enabled=lambda: self._settings.focus_on_hotkey,
            get_hotkey_text=lambda: self._settings.hotkey.upper(),
        )
        self._system_tray.start()
    
    def _on_minimize_to_tray(self) -> None:
        """Minimize the window to system tray instead of closing."""
        self.withdraw()
        self._minimized_to_tray = True
        if self._system_tray:
            self._system_tray.notify("Desktop Voice", "App minimized to tray. Use hotkey or tray icon to restore.")
    
    def _show_window(self) -> None:
        """Show the window from system tray."""
        self.after(0, self._restore_window)
    
    def _restore_window(self) -> None:
        """Restore the window to foreground."""
        self.deiconify()
        self.lift()
        self.focus_force()
        self._minimized_to_tray = False
    
    def _on_quit(self) -> None:
        """Quit the application completely."""
        self.after(0, self._on_close)
    
    def _show_toast(self, message: str, duration: int = 3000) -> None:
        """Show a floating toast notification in the bottom-right corner of the screen."""
        # Close existing toast if any
        if self._toast_window:
            try:
                self._toast_window.destroy()
            except:
                pass
            self._toast_window = None
        
        # Create toast window
        toast = ctk.CTkToplevel()
        toast.withdraw()  # Hide while configuring
        toast.overrideredirect(True)  # No window decorations
        toast.attributes('-topmost', True)  # Always on top
        toast.attributes('-alpha', 0.95)  # Slightly transparent
        
        # Toast frame with rounded appearance
        frame = ctk.CTkFrame(
            toast,
            corner_radius=12,
            fg_color=("#2b2b2b", "#2b2b2b"),
            border_width=1,
            border_color=("#1f6aa5", "#1f6aa5")
        )
        frame.pack(padx=2, pady=2)
        
        # Icon and message
        label = ctk.CTkLabel(
            frame,
            text=message,
            font=ctk.CTkFont(size=13),
            text_color=("#ffffff", "#ffffff"),
            padx=15,
            pady=10
        )
        label.pack()
        
        # Position in bottom-right corner of screen
        toast.update_idletasks()
        screen_width = toast.winfo_screenwidth()
        screen_height = toast.winfo_screenheight()
        toast_width = frame.winfo_reqwidth() + 4
        toast_height = frame.winfo_reqheight() + 4
        x = screen_width - toast_width - 20
        y = screen_height - toast_height - 60  # Above taskbar
        toast.geometry(f"+{x}+{y}")
        
        toast.deiconify()  # Show the toast
        self._toast_window = toast
        
        # Auto-hide after duration
        toast.after(duration, lambda: self._hide_toast(toast))
    
    def _hide_toast(self, toast) -> None:
        """Hide and destroy the toast window."""
        try:
            if toast and toast.winfo_exists():
                toast.destroy()
            if self._toast_window == toast:
                self._toast_window = None
        except:
            pass
    
    def _update_toast(self, message: str) -> None:
        """Update the toast message if visible, or show a new one."""
        if self._toast_window and self._toast_window.winfo_exists():
            # Find and update the label
            for widget in self._toast_window.winfo_children():
                for child in widget.winfo_children():
                    if isinstance(child, ctk.CTkLabel):
                        child.configure(text=message)
                        return
        # Show new toast if not visible
        self._show_toast(message)
    
    def _register_hotkey(self) -> None:
        """Register the global hotkey for clipboard reading."""
        if self._hotkey_registered:
            self._unregister_hotkey()
        
        if not self._settings.hotkey_enabled:
            return
        
        try:
            hotkey = self._settings.hotkey
            self._hotkey_handle = keyboard.add_hotkey(hotkey, self._on_hotkey_pressed, suppress=True)
            self._hotkey_registered = True
            print(f"Global hotkey registered: {hotkey}")
        except Exception as e:
            print(f"Failed to register hotkey: {e}")
            self._hotkey_handle = None
    
    def _unregister_hotkey(self) -> None:
        """Unregister the global hotkey."""
        if self._hotkey_handle is not None:
            try:
                keyboard.remove_hotkey(self._hotkey_handle)
                self._hotkey_registered = False
            except Exception as e:
                print(f"Failed to unregister hotkey: {e}")
        self._hotkey_handle = None
    
    def _on_hotkey_pressed(self) -> None:
        """Called when the global hotkey is pressed."""
        # Run in main thread via after()
        self.after(0, self._speak_clipboard)
    
    def _speak_clipboard(self) -> None:
        """Read and speak the clipboard contents."""
        try:
            clipboard_text = pyperclip.paste()
            if not clipboard_text or not clipboard_text.strip():
                if self._settings.focus_on_hotkey:
                    self._status_label.configure(text="Clipboard is empty")
                else:
                    self._show_toast("Clipboard is empty")
                return
            
            clipboard_text = clipboard_text.strip()
            
            # Stop any current playback
            if self._audio_player and self._audio_player.is_playing:
                self._audio_player.stop()
            
            # Update text input with clipboard contents
            self._text_input.delete("1.0", "end")
            self._text_input.insert("1.0", clipboard_text)
            self._update_char_count()
            
            # Only bring window to front if focus_on_hotkey is enabled
            if self._settings.focus_on_hotkey:
                self.deiconify()
                self.lift()
                self.focus_force()
            else:
                # Show floating indicator for background playback
                self._show_toast("🎙 Reading clipboard...")
            
            # Start generation
            self._last_generated_hash = None  # Force regeneration
            self._on_play()
            
        except Exception as e:
            print(f"Clipboard error: {e}")
            self._show_toast(f"Error: {e}")
    
    def _toggle_hotkey_from_tray(self) -> None:
        """Toggle hotkey enabled/disabled from system tray."""
        new_state = not self._settings.hotkey_enabled
        self._settings.hotkey_enabled = new_state
        if new_state:
            self._register_hotkey()
            self._status_label.configure(text=f"Hotkey enabled: {self._settings.hotkey.upper()}")
            self._show_toast(f"✓ Hotkey enabled: {self._settings.hotkey.upper()}", duration=2000)
        else:
            self._unregister_hotkey()
            self._status_label.configure(text="Hotkey disabled")
            self._show_toast("✗ Hotkey disabled", duration=2000)
    
    def _toggle_focus_from_tray(self) -> None:
        """Toggle focus on hotkey setting from system tray."""
        new_state = not self._settings.focus_on_hotkey
        self._settings.focus_on_hotkey = new_state
        if new_state:
            self._status_label.configure(text="Window will focus when hotkey pressed")
            self._show_toast("Window will focus on hotkey", duration=2000)
        else:
            self._status_label.configure(text="Audio will play in background")
            self._show_toast("Audio plays in background", duration=2000)
    
    def _on_change_hotkey(self) -> None:
        """Open dialog to change the global hotkey."""
        # Temporarily disable current hotkey while capturing
        self._unregister_hotkey()
        
        # Create dialog
        dialog = ctk.CTkToplevel(self)
        dialog.title("Set Hotkey")
        dialog.geometry("350x150")
        dialog.resizable(False, False)
        dialog.transient(self)
        dialog.grab_set()
        
        # Center on parent
        dialog.update_idletasks()
        x = self.winfo_x() + (self.winfo_width() - 350) // 2
        y = self.winfo_y() + (self.winfo_height() - 150) // 2
        dialog.geometry(f"+{x}+{y}")
        
        # Instructions
        label = ctk.CTkLabel(
            dialog,
            text="Press your desired hotkey combination\n(e.g., Ctrl+Alt+S, Ctrl+Shift+R)",
            font=ctk.CTkFont(size=13)
        )
        label.pack(pady=(20, 10))
        
        # Display captured hotkey
        hotkey_var = ctk.StringVar(value="Waiting for input...")
        hotkey_display = ctk.CTkLabel(
            dialog,
            textvariable=hotkey_var,
            font=ctk.CTkFont(size=16, weight="bold"),
            text_color=("#1f6aa5", "#5fa8d3")
        )
        hotkey_display.pack(pady=10)
        
        captured_hotkey = {"value": None}
        
        def on_key_event(event):
            # Build hotkey string from event
            parts = []
            if event.state & 0x4:  # Control
                parts.append("ctrl")
            if event.state & 0x20000 or event.state & 0x8:  # Alt
                parts.append("alt")
            if event.state & 0x1:  # Shift
                parts.append("shift")
            
            # Get the key name
            key = event.keysym.lower()
            if key not in ("control_l", "control_r", "alt_l", "alt_r", "shift_l", "shift_r"):
                if parts:  # Only accept if modifier is pressed
                    parts.append(key)
                    hotkey_str = "+".join(parts)
                    captured_hotkey["value"] = hotkey_str
                    hotkey_var.set(hotkey_str.upper())
        
        dialog.bind("<KeyPress>", on_key_event)
        
        def save_hotkey():
            if captured_hotkey["value"]:
                self._settings.hotkey = captured_hotkey["value"]
                self._show_toast(f"✓ Hotkey set: {captured_hotkey['value'].upper()}", duration=2000)
            dialog.destroy()
            # Re-register hotkey if enabled
            if self._settings.hotkey_enabled:
                self._register_hotkey()
        
        def cancel():
            dialog.destroy()
            # Re-register original hotkey if enabled
            if self._settings.hotkey_enabled:
                self._register_hotkey()
        
        # Buttons
        btn_frame = ctk.CTkFrame(dialog, fg_color="transparent")
        btn_frame.pack(pady=10)
        
        save_btn = ctk.CTkButton(btn_frame, text="Save", command=save_hotkey, width=80)
        save_btn.grid(row=0, column=0, padx=5)
        
        cancel_btn = ctk.CTkButton(btn_frame, text="Cancel", command=cancel, width=80, fg_color="gray40")
        cancel_btn.grid(row=0, column=1, padx=5)
        
        dialog.protocol("WM_DELETE_WINDOW", cancel)
    
    def _initialize_backends(self) -> None:
        """Initialize TTS and audio player in background thread."""
        self._tts_manager = TTSManager()
        self._audio_player = AudioPlayer(on_playback_end=self._on_playback_end)
        self.after(0, self._on_backends_ready)
    
    def _on_backends_ready(self) -> None:
        """Called when backends are initialized."""
        self._status_label.configure(text="Ready - Enter text and press Play")
        self._play_btn.configure(state="normal")
        if self._audio_player:
            self._audio_player.set_volume(self._settings.volume)
    
    def _on_playback_end(self) -> None:
        """Called when audio playback ends."""
        self.after(0, self._update_playback_ui)
    
    def _update_playback_ui(self) -> None:
        """Update UI based on playback state."""
        if self._audio_player:
            state = self._audio_player.state
            if state == PlaybackState.PLAYING:
                self._play_btn.configure(text="⏸ Pause")
            else:
                self._play_btn.configure(text="▶ Play")
                self._status_label.configure(text="Ready")
                # Show toast when playback ends in background
                if self._minimized_to_tray:
                    self._show_toast("✓ Playback complete", duration=2000)
    
    def _create_ui(self) -> None:
        """Create the main UI layout."""
        # Configure grid
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)
        
        # Header frame
        self._create_header()
        
        # Text input frame
        self._create_text_input()
        
        # Controls frame
        self._create_controls()
        
        # Status bar
        self._create_status_bar()
    
    def _create_header(self) -> None:
        """Create header with title and voice selection."""
        header_frame = ctk.CTkFrame(self, fg_color="transparent")
        header_frame.grid(row=0, column=0, padx=20, pady=(20, 10), sticky="ew")
        header_frame.grid_columnconfigure(1, weight=1)
        
        # Title
        title_label = ctk.CTkLabel(
            header_frame,
            text="🎙 Desktop Voice",
            font=ctk.CTkFont(size=28, weight="bold")
        )
        title_label.grid(row=0, column=0, sticky="w")
        
        # Voice selection frame
        voice_frame = ctk.CTkFrame(header_frame, fg_color="transparent")
        voice_frame.grid(row=0, column=1, sticky="e")
        
        voice_label = ctk.CTkLabel(voice_frame, text="Voice:", font=ctk.CTkFont(size=14))
        voice_label.grid(row=0, column=0, padx=(0, 10))
        
        self._voice_var = ctk.StringVar(value="Aria (US Female)")
        self._voice_dropdown = ctk.CTkComboBox(
            voice_frame,
            values=list(VOICE_OPTIONS.keys()),
            variable=self._voice_var,
            width=200,
            state="readonly"
        )
        self._voice_dropdown.grid(row=0, column=1)
    
    def _create_text_input(self) -> None:
        """Create text input area."""
        input_frame = ctk.CTkFrame(self)
        input_frame.grid(row=1, column=0, padx=20, pady=10, sticky="nsew")
        input_frame.grid_columnconfigure(0, weight=1)
        input_frame.grid_rowconfigure(0, weight=1)
        
        # Text area
        self._text_input = ctk.CTkTextbox(
            input_frame,
            font=ctk.CTkFont(size=14),
            wrap="word"
        )
        self._text_input.grid(row=0, column=0, padx=10, pady=10, sticky="nsew")
        self._text_input.insert("1.0", "Enter your text here...")
        self._text_input.bind("<FocusIn>", self._on_text_focus)
        
        # Character count
        self._char_count = ctk.CTkLabel(
            input_frame,
            text="0 characters",
            font=ctk.CTkFont(size=11),
            text_color="gray"
        )
        self._char_count.grid(row=1, column=0, padx=10, pady=(0, 5), sticky="e")
        self._text_input.bind("<KeyRelease>", self._update_char_count)
    
    def _on_text_focus(self, event) -> None:
        """Clear placeholder text on focus."""
        current = self._text_input.get("1.0", "end-1c")
        if current == "Enter your text here...":
            self._text_input.delete("1.0", "end")
    
    def _update_char_count(self, event=None) -> None:
        """Update character count label."""
        text = self._text_input.get("1.0", "end-1c")
        count = len(text)
        self._char_count.configure(text=f"{count} characters")
    
    def _create_controls(self) -> None:
        """Create playback controls."""
        controls_frame = ctk.CTkFrame(self)
        controls_frame.grid(row=2, column=0, padx=20, pady=10, sticky="ew")
        controls_frame.grid_columnconfigure(0, weight=1)
        
        # Center controls container
        center_frame = ctk.CTkFrame(controls_frame, fg_color="transparent")
        center_frame.grid(row=0, column=0, padx=10, pady=10)
        
        # Speed selection (left of play controls)
        speed_label = ctk.CTkLabel(center_frame, text="Speed:", font=ctk.CTkFont(size=12))
        speed_label.grid(row=0, column=0, padx=(0, 5))
        
        self._speed_var = ctk.StringVar(value="1.0x")
        self._speed_dropdown = ctk.CTkComboBox(
            center_frame,
            values=list(SPEED_OPTIONS.keys()),
            variable=self._speed_var,
            width=80,
            state="readonly"
        )
        self._speed_dropdown.grid(row=0, column=1, padx=(0, 20))
        
        # Rewind to start button
        self._rewind_btn = ctk.CTkButton(
            center_frame,
            text="⏮",
            command=self._on_rewind,
            width=40,
            height=50,
            font=ctk.CTkFont(size=16),
            state="disabled"
        )
        self._rewind_btn.grid(row=0, column=2, padx=2)
        
        # Skip back 5 seconds button
        self._skip_back_btn = ctk.CTkButton(
            center_frame,
            text="-5s",
            command=self._on_skip_back,
            width=45,
            height=50,
            font=ctk.CTkFont(size=13, weight="bold"),
            state="disabled"
        )
        self._skip_back_btn.grid(row=0, column=3, padx=2)
        
        # Main Play button (generates if needed, then plays)
        self._play_btn = ctk.CTkButton(
            center_frame,
            text="▶  Play",
            command=self._on_play,
            width=100,
            height=50,
            font=ctk.CTkFont(size=16, weight="bold"),
            fg_color="#1f6aa5",
            hover_color="#174a73",
            state="disabled"
        )
        self._play_btn.grid(row=0, column=4, padx=2)
        
        # Skip forward 5 seconds button
        self._skip_fwd_btn = ctk.CTkButton(
            center_frame,
            text="+5s",
            command=self._on_skip_forward,
            width=45,
            height=50,
            font=ctk.CTkFont(size=13, weight="bold"),
            state="disabled"
        )
        self._skip_fwd_btn.grid(row=0, column=5, padx=2)
        
        # Stop button
        self._stop_btn = ctk.CTkButton(
            center_frame,
            text="⏹",
            command=self._on_stop,
            width=40,
            height=50,
            font=ctk.CTkFont(size=16),
            state="disabled"
        )
        self._stop_btn.grid(row=0, column=6, padx=2)
        
        # Volume controls (right of play controls)
        vol_label = ctk.CTkLabel(center_frame, text="🔈", font=ctk.CTkFont(size=14))
        vol_label.grid(row=0, column=7, padx=(20, 5))
        
        self._volume_slider = ctk.CTkSlider(
            center_frame,
            from_=0,
            to=1,
            number_of_steps=20,
            command=self._on_volume_change,
            width=100
        )
        self._volume_slider.set(0.8)
        self._volume_slider.grid(row=0, column=8, padx=(0, 5))
        
        vol_label_max = ctk.CTkLabel(center_frame, text="🔊", font=ctk.CTkFont(size=14))
        vol_label_max.grid(row=0, column=9)
    
    def _create_status_bar(self) -> None:
        """Create status bar at bottom."""
        status_frame = ctk.CTkFrame(self, height=30, fg_color=("gray85", "gray20"))
        status_frame.grid(row=3, column=0, sticky="ew")
        status_frame.grid_columnconfigure(0, weight=1)
        
        self._status_label = ctk.CTkLabel(
            status_frame,
            text="Initializing...",
            font=ctk.CTkFont(size=12),
            anchor="w"
        )
        self._status_label.grid(row=0, column=0, padx=15, pady=5, sticky="w")
        
        # Hotkey hint (read-only display)
        hotkey_hint = ctk.CTkLabel(
            status_frame,
            text=f"🌐 {self._settings.hotkey.upper()}",
            font=ctk.CTkFont(size=11),
            text_color=("gray40", "gray60")
        )
        hotkey_hint.grid(row=0, column=1, padx=10, pady=5)
        
        # Progress bar (hidden initially)
        self._progress = ctk.CTkProgressBar(status_frame, width=150)
        self._progress.grid(row=0, column=2, padx=15, pady=5, sticky="e")
        self._progress.set(0)
        self._progress.grid_remove()
    
    def _get_content_hash(self) -> str:
        """Generate hash of current text + voice + speed settings."""
        text = self._text_input.get("1.0", "end-1c").strip()
        voice = self._voice_var.get()
        speed = self._speed_var.get()
        content = f"{text}|{voice}|{speed}"
        return hashlib.md5(content.encode()).hexdigest()
    
    def _needs_regeneration(self) -> bool:
        """Check if we need to regenerate audio (text/settings changed)."""
        if not self._current_audio_file or not os.path.exists(self._current_audio_file):
            return True
        current_hash = self._get_content_hash()
        return current_hash != self._last_generated_hash
    
    def _on_play(self) -> None:
        """Smart play button - generates if needed, then plays/pauses."""
        if self._is_generating:
            return
        
        text = self._text_input.get("1.0", "end-1c").strip()
        if not text or text == "Enter your text here...":
            self._status_label.configure(text="Please enter some text first")
            return
        
        try:
            # If currently playing, pause
            if self._audio_player and self._audio_player.is_playing:
                self._audio_player.pause()
                self._play_btn.configure(text="▶  Play")
                self._status_label.configure(text="Paused")
                return
            
            # If paused and no regeneration needed, resume
            if self._audio_player and self._audio_player.is_paused and not self._needs_regeneration():
                self._audio_player.resume()
                self._play_btn.configure(text="⏸ Pause")
                self._status_label.configure(text="Playing...")
                return
            
            # If stopped but audio exists and no changes, replay
            if not self._needs_regeneration() and self._current_audio_file:
                self._audio_player.play(self._current_audio_file)
                self._play_btn.configure(text="⏸ Pause")
                self._status_label.configure(text="Playing...")
                return
            
            # Need to generate new audio
            self._start_generation()
        except Exception as e:
            print(f"Playback Error: {e}")
            self._status_label.configure(text=f"Error: {e}")
    
    def _start_generation(self) -> None:
        """Start the speech generation process."""
        self._is_generating = True
        self._play_btn.configure(state="disabled", text="⏳ Loading...")
        self._status_label.configure(text="Generating speech...")
        self._progress.grid()
        self._progress.configure(mode="indeterminate")
        self._progress.start()
        
        # Get selected voice and speed
        text = self._text_input.get("1.0", "end-1c").strip()
        voice_name = self._voice_var.get()
        voice_id = VOICE_OPTIONS.get(voice_name, "en-US-AriaNeural")
        speed = SPEED_OPTIONS.get(self._speed_var.get(), "+0%")
        
        # Store hash before generation
        self._pending_hash = self._get_content_hash()
        
        # Generate in background
        thread = threading.Thread(
            target=self._generate_speech,
            args=(text, voice_id, speed),
            daemon=True
        )
        thread.start()
    
    def _generate_speech(self, text: str, voice: str, speed: str) -> None:
        """Generate speech in background thread."""
        try:
            # Create unique temp file for audio (avoids file lock issues)
            temp_dir = tempfile.gettempdir()
            output_file = os.path.join(temp_dir, f"desktop_voice_{uuid.uuid4().hex}.mp3")
            
            # Generate with edge-tts (with rate adjustment)
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            try:
                communicate = edge_tts.Communicate(text, voice, rate=speed)
                loop.run_until_complete(communicate.save(output_file))
            finally:
                loop.close()

            old_file = self._current_audio_file
            if old_file and old_file != output_file and os.path.exists(old_file):
                if not (self._audio_player and (self._audio_player.is_playing or self._audio_player.is_paused)):
                    try:
                        os.remove(old_file)
                    except Exception:
                        pass

            self._current_audio_file = output_file
            self._last_generated_hash = self._pending_hash
            self.after(0, lambda: self._on_speech_ready(output_file))
            
        except Exception as e:
            error_msg = str(e)
            print(f"TTS Generation Error: {error_msg}")  # Debug logging
            self.after(0, lambda msg=error_msg: self._on_speech_error(msg))
    
    def _on_speech_ready(self, filepath: str) -> None:
        """Called when speech generation is complete."""
        self._is_generating = False
        self._progress.stop()
        self._progress.grid_remove()
        
        # Enable playback controls
        self._play_btn.configure(state="normal")
        self._stop_btn.configure(state="normal")
        self._rewind_btn.configure(state="normal")
        self._skip_back_btn.configure(state="normal")
        self._skip_fwd_btn.configure(state="normal")
        
        # Auto-play immediately
        if self._audio_player:
            self._audio_player.set_volume(self._volume_slider.get())
            self._audio_player.play(filepath)
            self._play_btn.configure(text="⏸ Pause")
            self._status_label.configure(text="Playing...")
            
            # Show toast if window is minimized/in background
            if self._minimized_to_tray or not self._settings.focus_on_hotkey:
                self._show_toast("▶ Playing audio...", duration=2000)
    
    def _on_speech_error(self, error: str) -> None:
        """Called when speech generation fails."""
        self._is_generating = False
        self._progress.stop()
        self._progress.grid_remove()
        self._play_btn.configure(state="normal", text="▶  Play")
        self._status_label.configure(text=f"Error: {error}")
    
    def _on_stop(self) -> None:
        """Stop playback."""
        if self._audio_player:
            self._audio_player.stop()
            self._play_btn.configure(text="▶  Play")
            self._status_label.configure(text="Stopped")
    
    def _on_rewind(self) -> None:
        """Rewind to beginning."""
        if self._audio_player and self._current_audio_file:
            self._audio_player.rewind()
            self._play_btn.configure(text="⏸ Pause")
            self._status_label.configure(text="Playing...")
    
    def _on_skip_back(self) -> None:
        """Skip back 5 seconds."""
        if self._audio_player and self._current_audio_file:
            self._audio_player.skip_backward(5.0)
            self._status_label.configure(text="Skipped back 5s")
    
    def _on_skip_forward(self) -> None:
        """Skip forward 5 seconds."""
        if self._audio_player and self._current_audio_file:
            self._audio_player.skip_forward(5.0)
            self._status_label.configure(text="Skipped forward 5s")
    
    def _on_volume_change(self, value: float) -> None:
        """Handle volume slider change."""
        if self._audio_player:
            self._audio_player.set_volume(value)
        self._settings.volume = value
    
    def _on_close(self) -> None:
        """Clean up and close application."""
        # Unregister global hotkey
        self._unregister_hotkey()
        
        # Stop system tray
        if self._system_tray:
            self._system_tray.stop()
        
        # Save final settings
        self._settings.save()
        
        if self._audio_player:
            self._audio_player.shutdown()
        if self._tts_manager:
            self._tts_manager.shutdown()
        
        # Clean up temp file
        if self._current_audio_file and os.path.exists(self._current_audio_file):
            try:
                os.remove(self._current_audio_file)
            except:
                pass
        
        self.destroy()


def main():
    app = TTSApp()
    app.mainloop()


if __name__ == "__main__":
    main()
