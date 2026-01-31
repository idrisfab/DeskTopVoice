import asyncio
import edge_tts

async def test_word_boundaries():
    """Test if edge_tts emits WordBoundary events."""
    text = "Hello world, this is a test of word boundaries."
    voice = "en-US-AriaNeural"
    
    communicate = edge_tts.Communicate(text, voice)
    
    word_count = 0
    audio_count = 0
    
    print(f"Testing with text: {text}")
    print(f"Voice: {voice}\n")
    
    async for chunk in communicate.stream():
        chunk_type = chunk["type"]
        
        if chunk_type == "audio":
            audio_count += 1
        elif chunk_type == "WordBoundary":
            word_count += 1
            print(f"Word {word_count}: {chunk}")
        else:
            print(f"Other chunk type: {chunk_type}")
    
    print(f"\nTotal audio chunks: {audio_count}")
    print(f"Total word boundaries: {word_count}")

if __name__ == "__main__":
    asyncio.run(test_word_boundaries())
