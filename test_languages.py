"""Test language detection and list all available voices."""
import asyncio
import edge_tts

async def list_all_voices():
    """List all edge-tts voices grouped by language."""
    print("=" * 60)
    print("AVAILABLE EDGE-TTS VOICES (Cloud-based, no install needed)")
    print("=" * 60)
    
    voices = await edge_tts.list_voices()
    
    # Group by locale
    by_locale = {}
    for v in voices:
        locale = v['Locale']
        lang = locale.split('-')[0]  # e.g., 'en' from 'en-US'
        if lang not in by_locale:
            by_locale[lang] = []
        by_locale[lang].append(v)
    
    # Print sorted by language code
    for lang in sorted(by_locale.keys()):
        voice_list = by_locale[lang]
        # Get language name from first voice
        sample = voice_list[0]
        print(f"\n{lang.upper()} - {len(voice_list)} voices")
        print("-" * 40)
        for v in voice_list[:3]:  # Show first 3 per language
            print(f"  {v['ShortName']:<30} {v['Gender']:<8} {v['Locale']}")
        if len(voice_list) > 3:
            print(f"  ... and {len(voice_list) - 3} more")
    
    print(f"\n{'=' * 60}")
    print(f"TOTAL: {len(voices)} voices across {len(by_locale)} languages")
    print("=" * 60)

def test_language_detection():
    """Test if lingua-py is working."""
    print("\n" + "=" * 60)
    print("TESTING LANGUAGE DETECTION (lingua-py)")
    print("=" * 60)
    
    try:
        from lingua import Language, LanguageDetectorBuilder
        print("✓ lingua-py imported successfully")
        
        # Build a simple detector
        detector = LanguageDetectorBuilder.from_languages(
            Language.ENGLISH, Language.FRENCH, Language.GERMAN, 
            Language.SPANISH, Language.CHINESE, Language.JAPANESE
        ).build()
        print("✓ Detector built successfully")
        
        # Test detection
        test_texts = [
            ("Hello, how are you today?", "English"),
            ("Bonjour, comment allez-vous?", "French"),
            ("Guten Tag, wie geht es Ihnen?", "German"),
            ("Hola, ¿cómo estás?", "Spanish"),
            ("你好，你好吗？", "Chinese"),
            ("こんにちは、お元気ですか？", "Japanese"),
        ]
        
        print("\nDetection tests:")
        for text, expected in test_texts:
            detected = detector.detect_language_of(text)
            status = "✓" if detected and detected.name.upper() == expected.upper() else "✗"
            detected_name = detected.name if detected else "None"
            print(f"  {status} '{text[:30]}...' -> {detected_name} (expected: {expected})")
            
    except ImportError as e:
        print(f"✗ lingua-py NOT installed: {e}")
        print("\nTo install, run:")
        print("  venv\\Scripts\\pip.exe install lingua-language-detector")
    except Exception as e:
        print(f"✗ Error: {e}")

if __name__ == "__main__":
    # Test language detection first
    test_language_detection()
    
    # Then list voices
    print("\n")
    asyncio.run(list_all_voices())
