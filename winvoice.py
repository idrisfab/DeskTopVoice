import asyncio
import threading
import uuid
import os
from typing import Optional, Union
import edge_tts

# Configuration
TEXT_TO_SPEAK = "Hello! This is a test of the Microsoft Edge text to speech API."
VOICE = "en-US-AriaNeural" 

class TTSManager:
    def __init__(self, voice: str = VOICE):
        self._default_voice = voice
        self._loop_ready = threading.Event()
        self._thread = threading.Thread(target=self._thread_main, daemon=True)
        self._loop: Optional[asyncio.AbstractEventLoop] = None
        self._lock: Optional[asyncio.Lock] = None
        
        self._thread.start()
        self._loop_ready.wait()

    def _thread_main(self) -> None:
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        self._loop = loop
        self._lock = asyncio.Lock()
        self._loop_ready.set()

        try:
            loop.run_forever()
        finally:
            # Clean shutdown of async tasks
            pending = asyncio.all_tasks(loop)
            for task in pending:
                task.cancel()
            loop.run_until_complete(asyncio.gather(*pending, return_exceptions=True))
            loop.close()

    async def _speak_impl(self, text: str, voice: str, output_file: str) -> str:
        if self._lock is None:
            raise RuntimeError("TTSManager is not initialized")
        
        # Serialize access to ensure we don't write to files simultaneously
        async with self._lock:
            try:
                communicate = edge_tts.Communicate(text, voice)
                await communicate.save(output_file)
                return output_file
            except Exception as e:
                # Log error here so it's visible even if the future is ignored
                print(f"TTS Error: {e}")
                raise e

    def speak(self, text: str, output_file: Optional[str] = None, voice: Optional[str] = None, wait: bool = True):
        if self._loop is None:
            raise RuntimeError("TTSManager is not initialized")

        voice_to_use = voice or self._default_voice
        
        # If no filename provided, generate a unique temp one to prevent overwrites
        if output_file is None:
             output_file = f"tts_{uuid.uuid4().hex}.mp3"
        
        future = asyncio.run_coroutine_threadsafe(
            self._speak_impl(text=text, voice=voice_to_use, output_file=output_file),
            self._loop,
        )

        if wait:
            return future.result()
        return future

    def shutdown(self, timeout: float = 5.0) -> None:
        loop = self._loop
        if loop and not loop.is_closed():
            loop.call_soon_threadsafe(loop.stop)
        if self._thread.is_alive():
            self._thread.join(timeout=timeout)

def generate_audio():
    print(f"Initializing TTS Manager...")
    tts_manager = TTSManager(voice=VOICE)
    try:
        print(f"Speaking: '{TEXT_TO_SPEAK}'")
        
        # Example: Blocking call (wait=True)
        filename = tts_manager.speak(TEXT_TO_SPEAK, wait=True)
        print(f"Done! Audio saved to {filename}")
        
    finally:
        tts_manager.shutdown()

if __name__ == "__main__":
    generate_audio()