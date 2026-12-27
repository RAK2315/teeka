"""The family-voice option for the family emergency drill.

A relative reads a sentence shown on screen, in this session. Only then is their voice
cloned. Every line is rendered to a file before the call, and both the cloned voice and
the files are deleted when the call ends.
"""

import asyncio
import difflib
import io
import re
import secrets
import shutil
import time
import unicodedata
import wave
from pathlib import Path

from loguru import logger
from pipecat.frames.frames import ErrorFrame, TTSAudioRawFrame
from pipecat.services.settings import TTSSettings
from pipecat.services.tts_service import TTSService

from db import DATA
from scenarios.definitions import SCENARIOS, lines
from voices import voice_for

RATE = 24000
SCENARIO = "family_emergency"
VALID_FOR = 15 * 60
MATCH = 0.7

# The two changing words mean an old recording of someone cannot be reused.
SENTENCES = {
    "hi-IN": "यह मेरी आवाज़ है और मैं इसे अपनी मर्ज़ी से रिकॉर्ड होने दे रही हूँ या दे रहा हूँ। इसका इस्तेमाल सिर्फ़ इस एक अभ्यास कॉल में होगा और उसके तुरंत बाद इसे मिटा दिया जाएगा। आज के मेरे दो शब्द हैं {} और {}।",
    "ta-IN": "இது என் குரல், இதை என் விருப்பத்துடன் பதிவு செய்கிறேன். இது இந்த ஒரு பயிற்சி அழைப்பில் மட்டும் பயன்படுத்தப்படும், உடனே அழிக்கப்படும். இன்றைய என் இரண்டு சொற்கள் {} மற்றும் {}.",
    "bn-IN": "এটা আমার গলা, আমি নিজের ইচ্ছায় এটা রেকর্ড করতে দিচ্ছি। এটা শুধু এই একটা মহড়া কলে ব্যবহার হবে, আর তারপরেই মুছে ফেলা হবে। আজকের আমার দুটো শব্দ হল {} আর {}।",
    "en-IN": "This is my own voice, and I am letting it be recorded because I choose to. It will be used only in this one practice call, and deleted straight after it. My two words for today are {} and {}.",
}
WORDS = {
    "hi-IN": ["आम", "नदी", "पहाड़", "किताब", "सूरज", "बारिश", "चिड़िया", "खिड़की"],
    "ta-IN": ["மாம்பழம்", "நதி", "மலை", "புத்தகம்", "சூரியன்", "மழை", "பறவை", "ஜன்னல்"],
    "bn-IN": ["আম", "নদী", "পাহাড়", "বই", "সূর্য", "বৃষ্টি", "পাখি", "জানালা"],
    "en-IN": ["mango", "river", "mountain", "book", "sunshine", "rain", "bird", "window"],
}


class ConsentError(ValueError):
    """The message is a key the interface translates."""


_asked: dict[str, tuple[str, tuple[str, str], float]] = {}
_last = ""


def last_sentence() -> str:
    return _last  # only the mock speech-to-text uses this


def ask(sid: str, language: str) -> str:
    global _last
    words = tuple(secrets.SystemRandom().sample(WORDS[language], 2))
    sentence = SENTENCES[language].format(*words)
    _asked[sid] = (sentence, words, time.time())
    _last = sentence
    return sentence


def _words(text: str) -> list[str]:
    text = unicodedata.normalize("NFC", text)
    return re.sub(r"[।.,!?;:\-\"'|]", " ", text).lower().split()


def matches(sentence: str, words: tuple[str, str], heard: str) -> bool:
    spoken = _words(heard)
    close = difflib.SequenceMatcher(None, _words(sentence), spoken).ratio() >= MATCH
    return close and all(difflib.get_close_matches(unicodedata.normalize("NFC", w), spoken, 1, 0.75) for w in words)


def _folder(sid: str) -> Path:
    assert re.fullmatch(r"[0-9a-f]{32}", sid)
    return DATA / "clips" / sid


def _wav_seconds(data: bytes) -> float:
    try:
        with wave.open(io.BytesIO(data)) as w:
            return w.getnframes() / w.getframerate()
    except (wave.Error, EOFError):
        raise ConsentError("clip_unreadable")


async def prepare(sid: str, language: str, wav: bytes, client, db):
    """Check the consent clip, clone the voice, and render every line to a file."""
    if sid not in _asked or time.time() - _asked[sid][2] > VALID_FOR:
        raise ConsentError("sentence_expired")
    if not 5 <= _wav_seconds(wav) <= 40:
        raise ConsentError("clip_length")
    sentence, words, _ = _asked[sid]
    if not matches(sentence, words, await client.stt(wav, language)):
        raise ConsentError("clip_mismatch")
    del _asked[sid]

    voice_id = await client.create_voice(wav, f"teeka-{sid[:8]}", language)
    db.save_voice(sid, voice_id)
    folder = _folder(sid)
    folder.mkdir(parents=True, exist_ok=True)
    limit = asyncio.Semaphore(4)

    async def render(name: str, make):
        async with limit:
            (folder / f"{name}.wav").write_bytes(await make())

    jobs = []
    for key in _caller_keys():
        for i, line in enumerate(lines(language, SCENARIO, key)):
            jobs.append(render(f"{key}-{i}", lambda t=line.text: client.clone_tts(t, language, voice_id, RATE)))
    # "This was a drill" must never come in the relative's voice.
    guide = voice_for(language, SCENARIO, "guide")
    for key in _GUIDE_KEYS:
        jobs.append(render(f"{key}-0", lambda t=lines(language, "common", key)[0].text: client.tts(t, language, guide, RATE)))
    try:
        await asyncio.gather(*jobs)
    except Exception:
        await cleanup(sid, client, db)
        raise


_GUIDE_KEYS = ("reveal", "reveal_resisted", "reveal_early", "abort_credential", "abort_distress")


def _caller_keys():
    return (*SCENARIOS[SCENARIO].states, "resist", "silence")


def clips(sid: str, language: str) -> dict[str, bytes] | None:
    """Text of each line -> PCM audio, or None if no voice was prepared for this session."""
    folder = _folder(sid)
    if not folder.exists():
        return None
    out = {}
    for scenario, keys in ((SCENARIO, _caller_keys()), ("common", _GUIDE_KEYS)):
        for key in keys:
            for i, line in enumerate(lines(language, scenario, key)):
                path = folder / f"{key}-{i}.wav"
                if path.exists():
                    with wave.open(str(path)) as w:
                        out[line.text] = w.readframes(w.getnframes())
    return out


async def cleanup(sid: str, client, db):
    """Delete the rendered files and the cloned voice. If Sarvam is unreachable the ID is
    kept, so the next start-up tries again."""
    shutil.rmtree(_folder(sid), ignore_errors=True)
    _asked.pop(sid, None)
    voice_id = db.voice(sid)
    if voice_id:
        try:
            await client.delete_voice(voice_id)
            db.forget_voice(sid)
        except Exception as e:
            logger.error(f"could not delete the cloned voice, will retry at next start: {e}")


async def sweep(client, db):
    for sid, _ in db.all_voices():
        await cleanup(sid, client, db)
    shutil.rmtree(DATA / "clips", ignore_errors=True)


class ClipTTS(TTSService):
    """Plays the pre-rendered files instead of calling a speech service."""

    def __init__(self, clips: dict[str, bytes], **kw):
        super().__init__(push_start_frame=True, push_stop_frames=True, stop_frame_timeout_s=0.3,
                         settings=TTSSettings(model="clips", voice="family", language=None), **kw)
        # The base class may split a line into sentences, so look up by whole line only.
        self._clips = {_key(k): v for k, v in clips.items()}

    def can_generate_metrics(self) -> bool:
        return False

    async def run_tts(self, text: str, context_id: str):
        pcm = self._clips.get(_key(text))
        if pcm is None:
            yield ErrorFrame(error="no pre-rendered clip for this line")
            return
        size = RATE // 10 * 2
        for i in range(0, len(pcm), size):
            yield TTSAudioRawFrame(pcm[i:i + size], RATE, 1, context_id=context_id)


def _key(text: str) -> str:
    return "".join(_words(text))
