"""
Word Highlighter - Synchronizes text highlighting with audio playback.
Pure logic layer with no UI dependencies.
"""
import threading
import time
from typing import List, Dict, Callable, Optional


class WordHighlighter:
    """Monitors audio playback position and triggers word highlighting callbacks."""
    
    def __init__(
        self,
        word_timings: List[Dict],
        audio_player,
        on_highlight_change: Callable[[Dict], None]
    ):
        """Initialize word highlighter.
        
        Args:
            word_timings: List of dicts with offset_ms, duration_ms, text, char_start, char_len
            audio_player: AudioPlayer instance for position polling
            on_highlight_change: Callback(word_data) invoked when word changes
        """
        self._word_timings = word_timings
        self._audio_player = audio_player
        self._on_highlight_change = on_highlight_change
        self._current_word_index = -1
        self._monitor_thread: Optional[threading.Thread] = None
        self._stop_event = threading.Event()
        
    def start(self) -> None:
        """Start monitoring playback position."""
        if self._monitor_thread and self._monitor_thread.is_alive():
            return
        
        print(f"[WordHighlighter] Starting with {len(self._word_timings)} word timings")
        self._stop_event.clear()
        self._current_word_index = -1
        self._monitor_thread = threading.Thread(target=self._monitor_loop, daemon=True)
        self._monitor_thread.start()
        
    def _monitor_loop(self) -> None:
        """Background thread: poll position every 75ms, find current word."""
        while not self._stop_event.is_set():
            try:
                if self._audio_player and self._audio_player.is_playing:
                    position_ms = self._audio_player.get_position() * 1000
                    word_index = self._find_current_word(position_ms)
                    
                    if word_index != self._current_word_index and word_index >= 0:
                        self._current_word_index = word_index
                        word_data = self._word_timings[word_index]
                        self._on_highlight_change(word_data)
            except Exception as e:
                print(f"[WordHighlighter] Error in monitor loop: {e}")
            
            time.sleep(0.075)  # 75ms polling interval
        
    def _find_current_word(self, position_ms: float) -> int:
        """Find word at given playback position.
        
        Args:
            position_ms: Current playback position in milliseconds
            
        Returns:
            Index of current word, or -1 if not found
        """
        for i, word in enumerate(self._word_timings):
            word_start = word.get('offset_ms', 0)
            word_duration = word.get('duration_ms', 0)
            if word_start <= position_ms < word_start + word_duration:
                return i
        return -1
        
    def stop(self) -> None:
        """Stop monitoring and clean up thread."""
        self._stop_event.set()
        if self._monitor_thread and self._monitor_thread.is_alive():
            self._monitor_thread.join(timeout=1.0)
        self._current_word_index = -1
