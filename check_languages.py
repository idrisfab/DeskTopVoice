import asyncio
import edge_tts

async def get_supported_languages():
    """Get all supported languages from Edge TTS"""
    try:
        voices = await edge_tts.list_voices()
        
        # Group by language/locale
        languages = {}
        for voice in voices:
            locale = voice['Locale']
            if locale not in languages:
                languages[locale] = {
                    'local_name': voice['LocalName'],
                    'voices': []
                }
            languages[locale]['voices'].append({
                'name': voice['ShortName'],
                'gender': voice['Gender'],
                'sample_rate': voice.get('SampleRateHertz', 'N/A')
            })
        
        print("SUPPORTED LANGUAGES FOR SILETI TTS APPLICATION")
        print("=" * 60)
        print()
        
        for locale, info in sorted(languages.items()):
            print(f"🌍 {locale} - {info['local_name']}")
            for voice in info['voices'][:3]:  # Show first 3 voices per language
                print(f"   • {voice['name']} ({voice['gender']})")
            if len(info['voices']) > 3:
                print(f"   • ... and {len(info['voices']) - 3} more voices")
            print()
        
        print(f"Total languages supported: {len(languages)}")
        print(f"Total voices available: {sum(len(info['voices']) for info in languages.values())}")
        
        # Specifically check for Chinese support
        chinese_locales = [loc for loc in languages.keys() if loc.startswith('zh')]
        if chinese_locales:
            print("\n🇨🇳 CHINESE LANGUAGE SUPPORT:")
            for locale in chinese_locales:
                info = languages[locale]
                print(f"   {locale} - {info['local_name']}")
                for voice in info['voices']:
                    print(f"      • {voice['name']} ({voice['gender']})")
        else:
            print("\n❌ No Chinese language support found")
            
    except Exception as e:
        print(f"Error getting languages: {e}")

if __name__ == "__main__":
    asyncio.run(get_supported_languages())
