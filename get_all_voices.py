import asyncio
import edge_tts

async def main():
    voices = await edge_tts.list_voices()
    
    # Group by language
    languages = {}
    for voice in voices:
        locale = voice['Locale']
        if locale not in languages:
            languages[locale] = []
        languages[locale].append({
            'name': voice['ShortName'],
            'gender': voice['Gender'],
            'local_name': voice['LocalName']
        })
    
    # Print all supported languages
    print("Supported Languages and Voices:")
    print("=" * 50)
    
    for locale, voice_list in sorted(languages.items()):
        print(f"\n{locale} ({voice_list[0]['local_name']}):")
        for voice in voice_list:
            print(f"  - {voice['name']} ({voice['gender']})")

if __name__ == "__main__":
    asyncio.run(main())
