import asyncio
import edge_tts

async def list_voices():
    voices = await edge_tts.list_voices()
    for voice in voices:
        # Filter for English US voices as an example
        if "en-US" in voice["ShortName"]:
            print(f"Name: {voice['ShortName']}, Gender: {voice['Gender']}")

asyncio.run(list_voices())