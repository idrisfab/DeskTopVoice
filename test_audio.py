"""Quick test to verify TTS and audio playback work."""
import asyncio
import edge_tts
import os
import tempfile
import time

# Test edge-tts
async def test_tts():
    print("Testing edge-tts...")
    temp_dir = tempfile.gettempdir()
    output_file = os.path.join(temp_dir, "test_sileti.mp3")
    
    try:
        communicate = edge_tts.Communicate("Hello, this is a test of Sileti text to speech.", "en-US-AriaNeural", rate="+0%")
        await communicate.save(output_file)
        
        if os.path.exists(output_file) and os.path.getsize(output_file) > 0:
            print(f"✓ TTS Success! File: {output_file} ({os.path.getsize(output_file)} bytes)")
            return output_file
        else:
            print("✗ TTS Failed - no audio file created")
            return None
    except Exception as e:
        print(f"✗ TTS Error: {e}")
        return None

# Test pygame playback
def test_playback(filepath):
    print("\nTesting pygame playback...")
    try:
        import pygame
        pygame.mixer.init(frequency=44100, size=-16, channels=2, buffer=512)
        pygame.mixer.music.load(filepath)
        pygame.mixer.music.set_volume(1.0)
        pygame.mixer.music.play()
        print("✓ Playback started")
        
        # Wait for playback
        while pygame.mixer.music.get_busy():
            time.sleep(0.1)
        
        print("✓ Playback complete")
        pygame.mixer.quit()
        return True
    except Exception as e:
        print(f"✗ Playback Error: {e}")
        return False

if __name__ == "__main__":
    print("=" * 50)
    print("Sileti Audio Test")
    print("=" * 50)
    
    # Run TTS test
    filepath = asyncio.run(test_tts())
    
    if filepath:
        # Run playback test
        test_playback(filepath)
        
        # Cleanup
        try:
            os.remove(filepath)
            print("\n✓ Cleanup complete")
        except:
            pass
    
    print("\n" + "=" * 50)
    print("Test complete")
    print("=" * 50)
