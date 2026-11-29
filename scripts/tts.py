"""
Text-to-Speech (TTS) Abstraction
=================================
Provides selectable offline/browser TTS backends for the live interview UI:
  1. Browser Web Speech API (default — lowest latency, runs in client browser)
  2. Piper TTS (offline neural TTS, optional if piper + .onnx voice model exist)
  3. pyttsx3 (last-resort system SAPI5/espeak fallback)

Supports selectable English accents defaulting to Indian English (en-IN).
Never raises unhandled exceptions or blocks Streamlit UI on synthesis errors.
"""

import base64
import os
import shutil
import subprocess
import tempfile
from pathlib import Path
from typing import Any, Optional

BACKEND_BROWSER = "Browser Web Speech API"
BACKEND_PIPER = "Piper TTS (Offline Neural)"
BACKEND_PYTTSX3 = "pyttsx3 (System SAPI5)"

TTS_BACKENDS = [
    BACKEND_BROWSER,
    BACKEND_PIPER,
    BACKEND_PYTTSX3,
]

ACCENT_INDIA = "Indian English (en-IN)"
ACCENT_US = "US English (en-US)"
ACCENT_UK = "UK English (en-GB)"

TTS_ACCENTS = [
    ACCENT_INDIA,
    ACCENT_US,
    ACCENT_UK,
]

ACCENT_BCP47_MAP = {
    ACCENT_INDIA: "en-IN",
    ACCENT_US: "en-US",
    ACCENT_UK: "en-GB",
}

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_PIPER_DIR = PROJECT_ROOT / "models" / "piper"

try:
    import pyttsx3
    PYTTSX3_AVAILABLE = True
except ImportError:
    PYTTSX3_AVAILABLE = False

try:
    import pythoncom
except ImportError:
    pythoncom = None

try:
    from piper.voice import PiperVoice  # type: ignore
    PIPER_PY_AVAILABLE = True
except ImportError:
    PiperVoice = None
    PIPER_PY_AVAILABLE = False


def get_bcp47_lang(accent: str) -> str:
    """Map UI accent label to BCP-47 language tag (defaults to en-IN)."""
    return ACCENT_BCP47_MAP.get(accent, "en-IN")


def find_piper_model(
    custom_path: Optional[str] = None,
    accent: str = ACCENT_INDIA,
) -> Optional[Path]:
    """Locate a Piper .onnx voice model on disk, preferring matching accent if present."""
    candidates: list[Path] = []
    if custom_path:
        candidates.append(Path(custom_path))
    env_path = os.environ.get("PIPER_MODEL_PATH")
    if env_path:
        candidates.append(Path(env_path))

    for p in candidates:
        if p.is_file() and p.suffix == ".onnx":
            return p

    if DEFAULT_PIPER_DIR.is_dir():
        onnx_files = sorted(DEFAULT_PIPER_DIR.glob("*.onnx"))
        if onnx_files:
            if accent == ACCENT_INDIA:
                in_models = [f for f in onnx_files if "in" in f.name.lower()]
                if in_models:
                    return in_models[0]
            return onnx_files[0]

    return None


def is_piper_available(
    custom_model_path: Optional[str] = None,
    accent: str = ACCENT_INDIA,
) -> bool:
    """Return True if Piper (Python package or CLI) AND an .onnx voice model are present."""
    model = find_piper_model(custom_model_path, accent=accent)
    if model is None:
        return False
    return PIPER_PY_AVAILABLE or (shutil.which("piper") is not None)


def get_backend_status(
    piper_model_path: Optional[str] = None,
    accent: str = ACCENT_INDIA,
) -> dict[str, dict[str, Any]]:
    """Return availability details for each backend (safe for sidebar status)."""
    piper_model = find_piper_model(piper_model_path, accent=accent)
    piper_bin = PIPER_PY_AVAILABLE or (shutil.which("piper") is not None)
    return {
        BACKEND_BROWSER: {
            "available": True,
            "reason": f"Runs in browser speechSynthesis (prefers {get_bcp47_lang(accent)} voices).",
        },
        BACKEND_PIPER: {
            "available": bool(piper_bin and piper_model),
            "reason": (
                f"Ready ({piper_model.name})"
                if (piper_bin and piper_model)
                else (
                    "Install piper-tts and place a .onnx voice model in models/piper/"
                    if not piper_bin
                    else "piper installed, but no .onnx voice model found in models/piper/ or PIPER_MODEL_PATH"
                )
            ),
        },
        BACKEND_PYTTSX3: {
            "available": PYTTSX3_AVAILABLE,
            "reason": "System SAPI5/espeak available" if PYTTSX3_AVAILABLE else "pyttsx3 not installed",
        },
    }


def _select_pyttsx3_voice(engine: Any, accent: str) -> None:
    """Choose an installed system voice matching the requested accent (e.g. Indian English)."""
    voices = engine.getProperty("voices") or []
    if not voices:
        return

    if accent == ACCENT_INDIA:
        keywords = ("india", "en-in", "en_in", "heera", "ravi", "neerja", "prabhat", "rishi", "veena")
    elif accent == ACCENT_UK:
        keywords = ("great britain", "united kingdom", "en-gb", "en_gb", "hazel", "george", "susan", "libby")
    else:
        keywords = ("united states", "en-us", "en_us", "zira", "david", "mark", "aria", "jenny")

    for v in voices:
        haystack = f"{getattr(v, 'name', '')} {getattr(v, 'id', '')} {getattr(v, 'languages', '')}".lower()
        if any(kw in haystack for kw in keywords):
            engine.setProperty("voice", v.id)
            return


def _synthesize_piper_wav(
    text: str,
    rate: float = 1.0,
    model_path: Optional[str] = None,
    accent: str = ACCENT_INDIA,
) -> bytes:
    """Synthesize WAV bytes using Piper TTS (Python API first, then CLI)."""
    model = find_piper_model(model_path, accent=accent)
    if model is None:
        raise RuntimeError("No Piper .onnx voice model found.")

    clamped_rate = max(0.5, min(2.0, float(rate)))
    length_scale = 1.0 / clamped_rate

    tmp_path = None
    try:
        tmp_file = tempfile.NamedTemporaryFile(suffix=".wav", delete=False)
        tmp_path = tmp_file.name
        tmp_file.close()

        if PIPER_PY_AVAILABLE and PiperVoice is not None:
            import wave

            voice = PiperVoice.load(str(model))
            with wave.open(tmp_path, "wb") as wav_file:
                voice.synthesize(text, wav_file, length_scale=length_scale)
        else:
            piper_exe = shutil.which("piper")
            if not piper_exe:
                raise RuntimeError("Neither piper-tts Python package nor piper CLI is installed.")
            proc = subprocess.run(
                [
                    piper_exe,
                    "--model",
                    str(model),
                    "--length_scale",
                    f"{length_scale:.2f}",
                    "--output_file",
                    tmp_path,
                ],
                input=text.encode("utf-8"),
                capture_output=True,
                timeout=30,
                check=False,
            )
            if proc.returncode != 0:
                stderr_txt = proc.stderr.decode("utf-8", errors="replace").strip()
                raise RuntimeError(f"Piper CLI failed: {stderr_txt or proc.returncode}")

        data = Path(tmp_path).read_bytes()
        if not data:
            raise RuntimeError("Piper produced an empty WAV file.")
        return data
    finally:
        if tmp_path and os.path.exists(tmp_path):
            try:
                os.remove(tmp_path)
            except OSError:
                pass


def _synthesize_pyttsx3_wav(text: str, rate: float = 1.0, accent: str = ACCENT_INDIA) -> bytes:
    """Synthesize WAV bytes using pyttsx3 with worker-thread COM safety on Windows."""
    if not PYTTSX3_AVAILABLE:
        raise RuntimeError("pyttsx3 is not installed.")

    clamped_rate = max(0.5, min(2.0, float(rate)))
    tmp_path = None
    com_initialized = False
    try:
        if pythoncom is not None:
            pythoncom.CoInitialize()
            com_initialized = True

        tmp_file = tempfile.NamedTemporaryFile(suffix=".wav", delete=False)
        tmp_path = tmp_file.name
        tmp_file.close()

        engine = pyttsx3.init()
        _select_pyttsx3_voice(engine, accent)
        base_rate = engine.getProperty("rate") or 175
        engine.setProperty("rate", max(80, min(360, int(base_rate * clamped_rate))))
        engine.save_to_file(text, tmp_path)
        engine.runAndWait()
        engine.stop()

        data = Path(tmp_path).read_bytes()
        if not data:
            raise RuntimeError("pyttsx3 produced an empty WAV file.")
        return data
    finally:
        if com_initialized and pythoncom is not None:
            try:
                pythoncom.CoUninitialize()
            except Exception:
                pass
        if tmp_path and os.path.exists(tmp_path):
            try:
                os.remove(tmp_path)
            except OSError:
                pass


def synthesize_speech(
    text: str,
    backend: str = BACKEND_BROWSER,
    rate: float = 1.0,
    accent: str = ACCENT_INDIA,
    piper_model_path: Optional[str] = None,
) -> dict[str, Any]:
    """
    Produce a TTS payload for the live interviewer component.

    For Browser Web Speech API, returns immediately with audio_b64=None so the
    browser speaks `text` natively at `rate` with `lang` set to `get_bcp47_lang(accent)`.
    For Piper / pyttsx3, synthesizes WAV bytes and falls back gracefully on error.
    """
    clean_text = (text or "").strip()
    clamped_rate = max(0.6, min(1.6, float(rate)))
    lang_tag = get_bcp47_lang(accent)

    if not clean_text:
        return {
            "backend_used": BACKEND_BROWSER,
            "audio_b64": None,
            "mime_type": None,
            "text": "",
            "rate": clamped_rate,
            "lang": lang_tag,
            "fallback_note": None,
        }

    if backend == BACKEND_BROWSER:
        return {
            "backend_used": BACKEND_BROWSER,
            "audio_b64": None,
            "mime_type": None,
            "text": clean_text,
            "rate": clamped_rate,
            "lang": lang_tag,
            "fallback_note": None,
        }

    if backend == BACKEND_PIPER:
        try:
            wav_bytes = _synthesize_piper_wav(
                clean_text,
                rate=clamped_rate,
                model_path=piper_model_path,
                accent=accent,
            )
            return {
                "backend_used": BACKEND_PIPER,
                "audio_b64": base64.b64encode(wav_bytes).decode("ascii"),
                "mime_type": "audio/wav",
                "text": clean_text,
                "rate": clamped_rate,
                "lang": lang_tag,
                "fallback_note": None,
            }
        except Exception as piper_err:
            return {
                "backend_used": BACKEND_BROWSER,
                "audio_b64": None,
                "mime_type": None,
                "text": clean_text,
                "rate": clamped_rate,
                "lang": lang_tag,
                "fallback_note": f"Piper unavailable ({piper_err}); fell back to Browser Web Speech API.",
            }

    if backend == BACKEND_PYTTSX3:
        try:
            wav_bytes = _synthesize_pyttsx3_wav(clean_text, rate=clamped_rate, accent=accent)
            return {
                "backend_used": BACKEND_PYTTSX3,
                "audio_b64": base64.b64encode(wav_bytes).decode("ascii"),
                "mime_type": "audio/wav",
                "text": clean_text,
                "rate": clamped_rate,
                "lang": lang_tag,
                "fallback_note": None,
            }
        except Exception as p_err:
            return {
                "backend_used": BACKEND_BROWSER,
                "audio_b64": None,
                "mime_type": None,
                "text": clean_text,
                "rate": clamped_rate,
                "lang": lang_tag,
                "fallback_note": f"pyttsx3 unavailable ({p_err}); fell back to Browser Web Speech API.",
            }

    return {
        "backend_used": BACKEND_BROWSER,
        "audio_b64": None,
        "mime_type": None,
        "text": clean_text,
        "rate": clamped_rate,
        "lang": lang_tag,
        "fallback_note": f"Unknown backend '{backend}'; using Browser Web Speech API.",
    }
