"""Talking and listening outside a call: a recorded clip becomes text, and a text is read out in an agent's voice.

    hear(data, mime) -> {"ok": True, "text": "…"} or {"ok": False, "why": "plain words", "code": 400|500}
    say(text, agent, voice="") -> a whole WAV (mono, 16-bit, Kokoro's own rate)

hear() decodes the clip itself with PyAV (what browsers record: audio/mp4 with AAC from Safari and the Mac app, audio/webm
with Opus, WAV) to float32 mono at 16 kHz, then hears it with the calls' own listener: make_stt() from pipeline.py, so the
same engine (MLX on a Mac, faster-whisper elsewhere), the same model, the same word list (config.WHISPER_PROMPT), the
same "made louder" step and the same output filter (keep_words). Its model and its lock are the calls' (both kept on the
listener's class or by mlx_whisper), so a clip and a call's piece of speech are never heard at once. Nothing is decoded
by an ffmpeg program: the server has none, and PyAV carries its own.

say() cleans the text the way a call does before it speaks (claude_llm's Marks and SpeechFilter: the call's marks, bold,
list marks, web addresses), then runs Kokoro the way the fillers record a line (fillers._render), under the fillers' lock.
A call makes its own Kokoro and keeps none between calls, so this one is kept here, made the first time it's needed.

The routes (bot.py registers them): POST /api/hear and POST /api/say, x-hq: speech (see API.md).

Tests: HQ_SPEECH_FAKE=1 loads no model: hear() still decodes the clip and answers "heard <seconds> s", say() answers a
quiet WAV as long as the text would roughly take.
"""
from __future__ import annotations

import hashlib
import io
import os
import threading
import wave

import numpy as np

import config

RATE = 16000  # what the listener takes
MAX_CLIP_BYTES = 25 * 1024 * 1024  # an upload larger than this is refused before it's read whole
MAX_SAY_CHARS = 4000  # a text longer than this isn't read out
CACHE_DIR = config.ROOT / "scratch" / "speech"  # one WAV per voice and text, as the fillers keep theirs

_listener = None
_listener_lock = threading.Lock()
_kokoro = None
_kokoro_lock = threading.Lock()


def fake() -> bool:
    return os.environ.get("HQ_SPEECH_FAKE") == "1"


class BadClip(Exception):
    """The upload isn't a recording PyAV can read, or has no sound in it."""


# -- hearing ---------------------------------------------------------------------

_FORMATS = {"audio/mp4": "mp4", "audio/x-m4a": "mp4", "audio/aac": "aac", "audio/webm": "webm", "audio/ogg": "ogg",
            "audio/wav": "wav", "audio/x-wav": "wav", "audio/wave": "wav", "audio/mpeg": "mp3"}


def decode(data: bytes, mime: str = "") -> np.ndarray:
    """The clip as float32 mono at 16 kHz. PyAV looks at the bytes itself; the type is only a hint when it can't tell."""
    import av

    if not data:
        raise BadClip("The recording was empty.")
    hint = _FORMATS.get((mime or "").split(";")[0].strip().lower())
    last = None
    for fmt in (None, hint) if hint else (None,):
        try:
            with av.open(io.BytesIO(data), format=fmt) as box:
                stream = next((s for s in box.streams if s.type == "audio"), None)
                if stream is None:
                    raise BadClip("The recording has no sound in it.")
                resampler = av.AudioResampler(format="flt", layout="mono", rate=RATE)
                parts = []
                for frame in box.decode(stream):
                    for out in resampler.resample(frame):
                        parts.append(out.to_ndarray().reshape(-1))
                for out in resampler.resample(None):
                    parts.append(out.to_ndarray().reshape(-1))
            audio = np.concatenate(parts).astype(np.float32) if parts else np.zeros(0, dtype=np.float32)
            if not audio.size:
                raise BadClip("The recording has no sound in it.")
            return audio
        except BadClip:
            raise
        except Exception as e:  # av's own errors: not a recording it can read (in this format)
            last = e
    raise BadClip("That recording couldn't be read.") from last


def _the_listener():
    """The calls' own listener (make_stt), made once and kept; the model behind it is the one the calls load."""
    global _listener
    with _listener_lock:
        if _listener is None:
            from pipeline import make_stt

            _listener = make_stt(quiet=True)
        return _listener


def words(audio: np.ndarray) -> str:
    """Blocking: the words in this audio (float32, 16 kHz), heard exactly as a call hears a turn."""
    if fake():
        return f"heard {len(audio) / RATE:.1f} s"
    from pipeline import HQFasterWhisperSTT

    stt = _the_listener()
    if isinstance(stt, HQFasterWhisperSTT):
        return stt._text(audio, stt._model)  # the main model, as the whole turn is heard
    return stt._text(audio)


def hear(data: bytes, mime: str = "") -> dict:
    """Blocking: a recorded clip to text."""
    try:
        audio = decode(data, mime)
    except BadClip as e:
        return {"ok": False, "why": str(e), "code": 400}
    try:
        return {"ok": True, "text": words(audio).strip()}
    except Exception as e:
        from loguru import logger

        logger.warning(f"Hearing a recorded clip failed: {e!r}")
        return {"ok": False, "why": "The recording couldn't be turned into text just now.", "code": 500}


# -- saying ----------------------------------------------------------------------

def voice_for(agent: dict, voice: str = "") -> str:
    """The voice the page sends (Settings keeps it on the device, as for a call), else hers; one of config.VOICES."""
    v = voice if voice in config.VOICES else agent.get("voice", "")
    return v if v in config.VOICES else config.VOICE


def spoken(text: str) -> str:
    """The text as a call would say it: the call's marks taken out, then bold, list marks and web addresses."""
    import agents
    from claude_llm import Marks, SpeechFilter

    others = agents.load(config.FOLDER)
    marks = Marks([config.HANGUP_MARK, config.CALLBACK_MARK, *agents.switch_marks(others)])
    text = marks.feed(text or "") + marks.flush()
    speech = SpeechFilter()
    text = speech.feed(text) + speech.flush()
    return " ".join(text.split())


def _the_kokoro():
    global _kokoro
    with _kokoro_lock:
        if _kokoro is None:
            from kokoro_onnx import Kokoro

            _kokoro = Kokoro(str(config.KOKORO_MODEL), str(config.KOKORO_VOICES))
        return _kokoro


def _wav(pcm: bytes, rate: int) -> bytes:
    out = io.BytesIO()
    with wave.open(out, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(rate)
        w.writeframes(pcm)
    return out.getvalue()


def cache_path(voice: str, text: str):
    name = hashlib.sha1(f"{voice}|{text}".encode()).hexdigest()[:20]
    return CACHE_DIR / voice / f"{name}.wav"


def say(text: str, agent: str, voice: str = "") -> bytes:
    """Blocking: the text read out in this agent's voice, as a whole WAV. Raises LookupError for an unknown agent and
    ValueError for a text that is empty (once cleaned) or too long."""
    import agents

    every = {a["id"]: a for a in agents.load(config.FOLDER)}
    who = every.get(str(agent or "").lower())
    if who is None:
        raise LookupError("No such agent.")
    if len(text or "") > MAX_SAY_CHARS:
        raise ValueError(f"That text is too long to read out (over {MAX_SAY_CHARS} characters).")
    clean = spoken(text)
    if not clean:
        raise ValueError("There's nothing in that text to read out.")
    v = voice_for(who, voice)
    path = cache_path(v, clean)
    if path.exists():
        return path.read_bytes()
    if fake():
        rate = 24000
        pcm = np.zeros(int(rate * (0.3 + 0.06 * len(clean))), dtype=np.int16).tobytes()
    else:
        from fillers import _RENDER_LOCK  # one recording at a time, with the fillers'

        kokoro = _the_kokoro()
        with _RENDER_LOCK:
            audio, rate = kokoro.create(clean, voice=v, speed=1.0, lang=config.voice_lang(v))
        pcm = (np.clip(np.asarray(audio, dtype=np.float32), -1, 1) * 32767).astype(np.int16).tobytes()
    data = _wav(pcm, rate)
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
    except OSError:
        pass
    return data


# -- the routes (registered in bot.py) ---------------------------------------------

async def hear_route(request):
    """POST /api/hear: the clip as the raw body, its type as Content-Type. Only from the page itself (x-hq: speech)."""
    import asyncio

    from fastapi.responses import JSONResponse

    if request.headers.get("x-hq") != "speech":
        return JSONResponse({"error": "Only the HQ page can send a recording"}, status_code=403)
    try:
        if int(request.headers.get("content-length") or 0) > MAX_CLIP_BYTES:
            return JSONResponse({"error": "That recording is too large"}, status_code=413)
    except ValueError:
        pass
    data = bytearray()
    async for chunk in request.stream():
        data += chunk
        if len(data) > MAX_CLIP_BYTES:
            return JSONResponse({"error": "That recording is too large"}, status_code=413)
    if not data:
        return JSONResponse({"error": "no recording sent"}, status_code=400)
    out = await asyncio.to_thread(hear, bytes(data), request.headers.get("content-type", ""))
    if not out["ok"]:
        return JSONResponse({"error": out["why"]}, status_code=out.get("code", 500))
    return JSONResponse({"ok": True, "text": out["text"]}, headers={"Cache-Control": "no-cache"})


async def say_route(request):
    """POST /api/say: {"text", "agent", "voice" (optional: her voice from Settings)} -> audio/wav. Only from the page
    itself (x-hq: speech)."""
    import asyncio

    from fastapi.responses import JSONResponse, Response

    if request.headers.get("x-hq") != "speech":
        return JSONResponse({"error": "Only the HQ page can ask for a text read out"}, status_code=403)
    try:
        ask = await request.json()
    except Exception:
        ask = None
    if not isinstance(ask, dict) or not isinstance(ask.get("text"), str) or not ask.get("agent"):
        return JSONResponse({"error": "which text, and which agent?"}, status_code=400)
    try:
        wav = await asyncio.to_thread(say, ask["text"], str(ask["agent"]), str(ask.get("voice") or ""))
    except LookupError as e:
        return JSONResponse({"error": str(e)}, status_code=404)
    except ValueError as e:
        return JSONResponse({"error": str(e)}, status_code=400)
    except Exception as e:
        from loguru import logger

        logger.warning(f"Reading a text out failed: {e!r}")
        return JSONResponse({"error": "The text couldn't be read out just now."}, status_code=500)
    return Response(wav, media_type="audio/wav", headers={"Cache-Control": "no-cache"})
