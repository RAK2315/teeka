"""Direct Sarvam REST calls. mock/rest.py has the same methods; get_client() picks one."""

import asyncio
import base64

import httpx

import config

BASE = "https://api.sarvam.ai"


class SarvamError(RuntimeError):
    pass


class SarvamREST:
    def __init__(self):
        self._http = httpx.AsyncClient(base_url=BASE, headers={"api-subscription-key": config.api_key()}, timeout=20)

    async def _post(self, path: str, **kw) -> dict:
        r = await self._http.post(path, **kw)
        if r.is_error:
            # Never include the request: it can hold what the user said.
            raise SarvamError(f"{path} returned {r.status_code}: {r.text[:300]}")
        return r.json()

    async def _get(self, path: str) -> dict:
        r = await self._http.get(path)
        if r.is_error:
            raise SarvamError(f"GET returned {r.status_code}")
        return r.json()

    async def decide(self, state, questions: dict) -> dict:
        """Prism. Returns the full response: {model, answers, usage}."""
        return await self._post("/v2/systemone", json={"model": "sarvam-prism", "state": state, "questions": questions}, timeout=8)

    async def chat(self, system: str, user: str) -> str:
        data = await self._post("/v1/chat/completions", json={
            "model": "sarvam-105b-conversations", "reasoning_effort": None, "max_tokens": 120,
            "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}]})
        return data["choices"][0]["message"]["content"]

    async def open_chat(self, system: str, user: str) -> str:
        """An open-weight model on Token Factory, for text that is read rather than spoken in a call."""
        data = await self._post("/v2/chat/completions", json={
            "model": "gemma4", "max_tokens": 300,
            "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}]})
        return data["choices"][0]["message"]["content"]

    async def read_document(self, data: bytes, mime: str, language: str) -> str:
        """Document AI: a job that is submitted, polled, then read back in reading order."""
        name = "document." + mime.split("/")[1]
        job = (await self._post("/doc-ai/v1/job/parse", files={"file": (name, data, mime)}, data={"language": language, "output_format": "md"}, timeout=60))["job_id"]
        for _ in range(60):
            status = (await self._get(f"/doc-ai/v1/job/{job}/status"))["status"]
            if status in ("completed", "partially_completed"):
                break
            if status in ("failed", "rejected"):
                raise SarvamError(f"document job {status}")
            await asyncio.sleep(1)
        else:
            raise SarvamError("document job timed out")
        pages = [p for d in (await self._get(f"/doc-ai/v1/job/{job}/results"))["documents"] for p in d["pages"]]
        return "\n".join(b["text"] for p in pages for b in sorted(p.get("blocks", []), key=lambda b: b["reading_order"]))

    async def dictate(self, wav: bytes, language: str) -> str:
        """Dictate: a spoken account, up to 30 seconds, tidied into text."""
        return (await self._post("/v2/dictate", files={"file": ("clip.wav", wav, "audio/wav")}, data={"language_code": language}, timeout=40))["text"]

    async def translate(self, text: str, source: str, target: str) -> str:
        data = await self._post("/translate", json={
            "input": text, "source_language_code": source, "target_language_code": target, "model": "sarvam-translate:v1"})
        return data["translated_text"]

    async def tts(self, text: str, language: str, voice: str, sample_rate: int = 24000) -> bytes:
        """WAV bytes."""
        data = await self._post("/text-to-speech", json={
            "text": text, "language_code": language, "speaker": voice, "model": "bulbul:v4-flash", "speech_sample_rate": sample_rate})
        return base64.b64decode(data["audios"][0])

    async def stt(self, wav: bytes, language: str) -> str:
        data = await self._post("/speech-to-text", files={"file": ("clip.wav", wav, "audio/wav")},
                                data={"model": "saaras:v4", "language_code": language})
        return data["transcript"]

    async def create_voice(self, wav: bytes, name: str, language: str) -> str:
        data = await self._post("/voices/create", files={"file": ("consent.wav", wav, "audio/wav")},
                                data={"name": name, "language": language}, timeout=60)
        return data["data"]["voice_id"]

    async def clone_tts(self, text: str, language: str, voice_id: str, sample_rate: int = 24000) -> bytes:
        # multipart/form-data with no file: (None, value) parts
        fields = {"voice_id": voice_id, "text": text, "language_code": language, "speech_sample_rate": str(sample_rate)}
        data = await self._post("/voices/clone", files={k: (None, v) for k, v in fields.items()}, timeout=60)
        return base64.b64decode(data.get("audio_b64") or data["audio"])

    async def delete_voice(self, voice_id: str):
        r = await self._http.delete(f"/voices/delete/{voice_id}")
        if r.is_error and r.status_code != 404:
            raise SarvamError(f"delete voice returned {r.status_code}")


_client = None


def get_client():
    global _client
    if _client is None:
        if config.is_mock():
            from mock.rest import MockREST
            _client = MockREST()
        else:
            _client = SarvamREST()
    return _client
