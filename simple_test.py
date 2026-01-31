import edge_tts
import asyncio

async def test_edge_tts():
    try:
        # Get just a few voices to test
        voices = await edge_tts.list_voices()
        print(f"Found {len(voices)} total voices")
        
        # Show first 10 voices with their locales
        print("\nFirst 10 voices:")
        for i, voice in enumerate(voices[:10]):
            print(f"{i+1}. {voice['ShortName']} - {voice['Locale']} - {voice['LocalName']}")
        
        # Look for Chinese voices specifically
        chinese_voices = [v for v in voices if v['Locale'].startswith('zh')]
        print(f"\nFound {len(chinese_voices)} Chinese voices:")
        for voice in chinese_voices:
            print(f"  • {voice['ShortName']} - {voice['Locale']} - {voice['LocalName']} ({voice['Gender']})")
            
        # Get all unique locales
        locales = sorted(set(v['Locale'] for v in voices))
        print(f"\nTotal locales supported: {len(locales)}")
        print("First 20 locales:", locales[:20])
        
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    asyncio.run(test_edge_tts())
