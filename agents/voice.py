"""Voice agent: free TTS via edge-tts."""
import asyncio
import edge_tts


async def _synth(text, voice, path):
    await edge_tts.Communicate(text, voice).save(str(path))


def synthesize(text, voice, path):
    asyncio.run(_synth(text, voice, path))
    return path
