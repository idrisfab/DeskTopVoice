import asyncio
import edge_tts

async def main():
    voices = await edge_tts.list_voices()
    us_voices = [v['ShortName'] for v in voices if 'en-US' in v['ShortName']]
    for v in us_voices:
        print(v)

asyncio.run(main())
