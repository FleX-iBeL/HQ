"""Talking and listening outside a call (app/speech.py), checked with no model loaded: python3 tests/test_speech.py.

HQ_SPEECH_FAKE=1 keeps Whisper and Kokoro out: hear() still decodes each clip for real (WAV, mp4 with AAC, webm with
Opus, made here with PyAV) and answers its length; say() answers a quiet WAV. Also the guards, the caps, the cache, the
text cleaning and both routes' refusals."""
import io
import os
import wave

import _kit
from _kit import need, done

tmp = _kit.workspace("speech")
os.environ["HQ_SPEECH_FAKE"] = "1"

import av  # noqa: E402
import numpy as np  # noqa: E402

import config  # noqa: E402
import speech  # noqa: E402

speech.CACHE_DIR = tmp / "speech-cache"


def tone(secs: float, rate: int) -> np.ndarray:
    t = np.arange(int(secs * rate)) / rate
    return (0.3 * np.sin(2 * np.pi * 440 * t)).astype(np.float32)


def wav_clip(secs: float = 1.0, rate: int = 48000) -> bytes:
    out = io.BytesIO()
    with wave.open(out, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(rate)
        w.writeframes((tone(secs, rate) * 32767).astype(np.int16).tobytes())
    return out.getvalue()


def encoded(fmt: str, codec: str, secs: float = 1.0, rate: int = 48000) -> bytes:
    """A clip as a browser would record it: mp4 with AAC (Safari, the Mac app) or webm with Opus."""
    buf = io.BytesIO()
    with av.open(buf, "w", format=fmt) as box:
        s = box.add_stream(codec, rate=rate)
        s.layout = "mono"
        pcm = tone(secs, rate)
        n = s.codec_context.frame_size or 1024
        for i in range(0, len(pcm), n):
            piece = pcm[i:i + n]
            if len(piece) < n:
                piece = np.pad(piece, (0, n - len(piece)))
            frame = av.AudioFrame.from_ndarray(piece.reshape(1, -1), format="flt", layout="mono")
            frame.sample_rate = rate
            for p in s.encode(frame):
                box.mux(p)
        for p in s.encode(None):
            box.mux(p)
    return buf.getvalue()


def secs_heard(out: dict) -> float:
    return float(out["text"].split()[1]) if out.get("ok") else -1.0


# -- decoding --------------------------------------------------------------------

a = speech.decode(wav_clip(1.0, 48000), "audio/wav")
need(a.dtype == np.float32 and abs(len(a) - 16000) < 200 and a.ndim == 1, f"a WAV at 48 kHz becomes 16 kHz mono ({len(a)} samples)")
mp4 = encoded("mp4", "aac")
out = speech.hear(mp4, "audio/mp4")
need(out["ok"] and 0.9 <= secs_heard(out) <= 1.2, f"an mp4 clip with AAC is decoded and heard ({out})")
webm = encoded("webm", "libopus")
out = speech.hear(webm, "audio/webm;codecs=opus")
need(out["ok"] and 0.9 <= secs_heard(out) <= 1.2, f"a webm clip with Opus is decoded and heard ({out})")
out = speech.hear(wav_clip(2.0, 44100), "")
need(out["ok"] and 1.9 <= secs_heard(out) <= 2.1, f"a WAV without a type is heard too ({out})")
out = speech.hear(b"not a recording at all" * 50, "audio/mp4")
need(not out["ok"] and out["code"] == 400 and out["why"], f"bytes that aren't a recording: a plain refusal ({out})")
out = speech.hear(b"", "audio/webm")
need(not out["ok"] and out["code"] == 400, "an empty clip is refused")

# -- what is spoken, and the voice -------------------------------------------------

s = speech.spoken("**Done.** See https://example.com/x now.\n- one\n- two " + config.HANGUP_MARK)
need("*" not in s and "http" not in s and config.HANGUP_MARK not in s and "one" in s and "two" in s,
     f"the text is cleaned as a call cleans it before speaking ({s!r})")
need(speech.voice_for({"voice": "af_bella"}, "bf_emma") == "bf_emma", "her voice from Settings wins")
need(speech.voice_for({"voice": "af_bella"}, "xx_nobody") == "af_bella", "an unknown voice falls back to hers")
need(speech.voice_for({"voice": "zz_bad"}, "") == config.VOICE, "an agent without a known voice gets HQ's default")

# -- saying, the caps and the cache ----------------------------------------------------

w = speech.say("Hello there. This is a test.", "donna")
with wave.open(io.BytesIO(w)) as r:
    need(r.getnchannels() == 1 and r.getsampwidth() == 2 and r.getnframes() > 0, "say() gives a whole mono 16-bit WAV")
cached = list(speech.CACHE_DIR.rglob("*.wav"))
need(len(cached) == 1 and cached[0].parent.name == "af_bella", f"it's kept once, under her voice ({cached})")
cached[0].write_bytes(b"from the cache")
need(speech.say("Hello there. This is a test.", "donna") == b"from the cache", "the same text again comes from the cache")
need(speech.say("Hello there. This is a test.", "donna", "bf_emma") != b"from the cache", "another voice is its own recording")
for bad, kind, what in (("Hi.", "nobody", "an unknown agent"), ("x" * (speech.MAX_SAY_CHARS + 1), "donna", "a text over the cap"),
                        ("**  **", "donna", "a text with nothing to say once cleaned")):
    try:
        speech.say(bad, kind)
        need(False, f"{what} is refused")
    except (LookupError, ValueError) as e:
        need(isinstance(e, LookupError) == (kind == "nobody"), f"{what} is refused ({e})")

# -- the routes ----------------------------------------------------------------------

from fastapi import FastAPI, Request  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

app = FastAPI()


@app.post("/api/hear")
async def _hear(request: Request):
    return await speech.hear_route(request)


@app.post("/api/say")
async def _say(request: Request):
    return await speech.say_route(request)


c = TestClient(app)
r = c.post("/api/hear", content=mp4, headers={"content-type": "audio/mp4"})
need(r.status_code == 403 and "error" in r.json(), "hear: refused without its x-hq header")
r = c.post("/api/hear", content=mp4, headers={"content-type": "audio/mp4", "x-hq": "speech"})
need(r.status_code == 200 and r.json().get("ok") and r.json()["text"].startswith("heard"), f"hear: an mp4 clip to text ({r.text})")
r = c.post("/api/hear", content=b"", headers={"x-hq": "speech"})
need(r.status_code == 400 and r.json().get("error"), "hear: no body, a 400")
r = c.post("/api/hear", content=b"junk" * 100, headers={"content-type": "audio/webm", "x-hq": "speech"})
need(r.status_code == 400 and r.json().get("error"), "hear: not a recording, a 400 with plain words")
was = speech.MAX_CLIP_BYTES
speech.MAX_CLIP_BYTES = 1000
r = c.post("/api/hear", content=mp4, headers={"content-type": "audio/mp4", "x-hq": "speech"})
need(r.status_code == 413 and r.json().get("error"), "hear: a clip over the size cap is refused")
speech.MAX_CLIP_BYTES = was

r = c.post("/api/say", json={"text": "Hi.", "agent": "pepper"})
need(r.status_code == 403, "say: refused without its x-hq header")
r = c.post("/api/say", json={"text": "Hi there.", "agent": "pepper"}, headers={"x-hq": "speech"})
need(r.status_code == 200 and r.headers["content-type"] == "audio/wav" and r.content[:4] == b"RIFF", "say: a WAV back")
r = c.post("/api/say", json={"agent": "pepper"}, headers={"x-hq": "speech"})
need(r.status_code == 400, "say: no text, a 400")
r = c.post("/api/say", content=b"not json", headers={"x-hq": "speech", "content-type": "application/json"})
need(r.status_code == 400, "say: a body that isn't JSON, a 400")
r = c.post("/api/say", json={"text": "Hi.", "agent": "nobody"}, headers={"x-hq": "speech"})
need(r.status_code == 404 and r.json().get("error"), "say: an unknown agent, a 404")
r = c.post("/api/say", json={"text": "x" * (speech.MAX_SAY_CHARS + 1), "agent": "donna"}, headers={"x-hq": "speech"})
need(r.status_code == 400 and r.json().get("error"), "say: a text over the cap, a 400")

done()
