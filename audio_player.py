"""
Audio player wrapper using pygame for playback control.
Supports play, pause, stop, rewind, and speed adjustment.
"""
import pygame
import threading
import time
from typing import Optional, Callable
from enum import Enum


class PlaybackState(Enum):
    STOPPED = "stopped"
    PLAYING = "playing"
    PAUSED = "paused"


class AudioPlayer:
    def __init__(self, on_playback_end: Optional[Callable] = None):
        pygame.mixer.init(frequency=44100, size=-16, channels=2, buffer=512)
        self._current_file: Optional[str] = None
        self._state = PlaybackState.STOPPED
        self._on_playback_end = on_playback_end
        self._monitor_thread: Optional[threading.Thread] = None
        self._stop_monitor = threading.Event()
        self._position_offset: float = 0.0  # Track seek offset for accurate position
        
    @property
    def state(self) -> PlaybackState:
        return self._state
    
    @property
    def is_playing(self) -> bool:
        return self._state == PlaybackState.PLAYING
    
    @property
    def is_paused(self) -> bool:
        return self._state == PlaybackState.PAUSED
    
    def load(self, filepath: str) -> None:
        """Load an audio file for playback."""
        self.stop()
        pygame.mixer.music.load(filepath)
        self._current_file = filepath
        self._state = PlaybackState.STOPPED
        self._position_offset = 0.0
    
    def play(self, filepath: Optional[str] = None) -> None:
        """Play the loaded audio or load and play a new file."""
        if filepath:
            self.load(filepath)
        
        if self._state == PlaybackState.PAUSED:
            pygame.mixer.music.unpause()
        else:
            pygame.mixer.music.play()
            self._position_offset = 0.0  # Reset offset when starting fresh
        
        self._state = PlaybackState.PLAYING
        self._start_monitor()
    
    def pause(self) -> None:
        """Pause playback."""
        if self._state == PlaybackState.PLAYING:
            pygame.mixer.music.pause()
            self._state = PlaybackState.PAUSED
    
    def resume(self) -> None:
        """Resume paused playback."""
        if self._state == PlaybackState.PAUSED:
            pygame.mixer.music.unpause()
            self._state = PlaybackState.PLAYING
    
    def toggle_pause(self) -> None:
        """Toggle between play and pause."""
        if self._state == PlaybackState.PLAYING:
            self.pause()
        elif self._state == PlaybackState.PAUSED:
            self.resume()
    
    def stop(self) -> None:
        """Stop playback completely."""
        self._stop_monitor.set()
        pygame.mixer.music.stop()
        self._state = PlaybackState.STOPPED
        if self._monitor_thread and self._monitor_thread.is_alive():
            self._monitor_thread.join(timeout=1.0)
    
    def rewind(self) -> None:
        """Rewind to the beginning and play."""
        if self._current_file:
            pygame.mixer.music.rewind()
            self._position_offset = 0.0
            if self._state != PlaybackState.PLAYING:
                self.play()
    
    def get_position(self) -> float:
        """Get current playback position in seconds."""
        if self._state != PlaybackState.STOPPED:
            # get_pos() returns ms since play() was called, add our offset
            return self._position_offset + (pygame.mixer.music.get_pos() / 1000.0)
        return 0.0
    
    def set_position(self, seconds: float) -> None:
        """Set playback position in seconds."""
        if self._current_file and seconds >= 0:
            try:
                pygame.mixer.music.set_pos(seconds)
            except pygame.error:
                # Some formats don't support seeking, restart from beginning
                pass
    
    def skip_forward(self, seconds: float = 5.0) -> None:
        """Skip forward by specified seconds."""
        if self._current_file and self._state != PlaybackState.STOPPED:
            current_pos = self.get_position()
            new_pos = current_pos + seconds
            try:
                # For MP3, rewind first then seek to absolute position
                pygame.mixer.music.rewind()
                pygame.mixer.music.set_pos(new_pos)
                self._position_offset = new_pos
            except pygame.error:
                pass  # Ignore if seeking fails
    
    def skip_backward(self, seconds: float = 5.0) -> None:
        """Skip backward by specified seconds."""
        if self._current_file and self._state != PlaybackState.STOPPED:
            current_pos = self.get_position()
            new_pos = max(0, current_pos - seconds)
            try:
                # For MP3s, rewind first then seek to absolute position
                pygame.mixer.music.rewind()
                if new_pos > 0:
                    pygame.mixer.music.set_pos(new_pos)
                self._position_offset = new_pos
            except pygame.error:
                # Fallback: just rewind to beginning
                pygame.mixer.music.rewind()
                self._position_offset = 0.0
    
    def set_volume(self, volume: float) -> None:
        """Set volume (0.0 to 1.0)."""
        pygame.mixer.music.set_volume(max(0.0, min(1.0, volume)))
    
    def get_volume(self) -> float:
        """Get current volume."""
        return pygame.mixer.music.get_volume()
    
    def _start_monitor(self) -> None:
        """Start a thread to monitor when playback ends."""
        self._stop_monitor.clear()
        self._monitor_thread = threading.Thread(target=self._monitor_playback, daemon=True)
        self._monitor_thread.start()
    
    def _monitor_playback(self) -> None:
        """Monitor playback and trigger callback when done."""
        while not self._stop_monitor.is_set():
            if not pygame.mixer.music.get_busy() and self._state == PlaybackState.PLAYING:
                self._state = PlaybackState.STOPPED
                if self._on_playback_end:
                    self._on_playback_end()
                break
            time.sleep(0.1)
    
    def shutdown(self) -> None:
        """Clean up pygame mixer."""
        self.stop()
        pygame.mixer.quit()
