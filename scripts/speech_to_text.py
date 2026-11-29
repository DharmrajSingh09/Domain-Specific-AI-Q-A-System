"""
Speech-to-Text Module
======================
Records audio from the microphone and transcribes it using faster-whisper.
Falls back gracefully to text-only mode if audio hardware is unavailable.

Dependencies:
    pip install faster-whisper sounddevice scipy
"""

import sys
import os
import tempfile
import time
from pathlib import Path

if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

try:
    import numpy as np
    import sounddevice as sd
    from scipy.io.wavfile import write as wav_write
    AUDIO_AVAILABLE = True
except (ImportError, OSError, Exception):
    AUDIO_AVAILABLE = False

try:
    from faster_whisper import WhisperModel
    WHISPER_AVAILABLE = True
except ImportError:
    WHISPER_AVAILABLE = False

try:
    from groq import Groq
    GROQ_AVAILABLE = True
except ImportError:
    GROQ_AVAILABLE = False


# ── Configuration ────────────────────────────────────────────────────────────

GROQ_WHISPER_MODEL = "whisper-large-v3-turbo"
WHISPER_MODEL_SIZE = "base"       # Options: tiny, base, small, medium, large-v3
WHISPER_DEVICE = "cpu"            # "cpu" or "cuda"
WHISPER_COMPUTE_TYPE = "int8"     # "int8" for CPU, "float16" for GPU
SAMPLE_RATE = 16000               # 16kHz — standard for speech recognition
CHANNELS = 1                      # mono


def get_groq_api_key():
    """Retrieve Groq API key from environment or Streamlit secrets if available."""
    key = os.getenv("GROQ_API_KEY")
    if key and key.strip():
        return key.strip()
    try:
        import streamlit as st
        if hasattr(st, "secrets") and "GROQ_API_KEY" in st.secrets:
            k = st.secrets["GROQ_API_KEY"]
            if k and str(k).strip():
                return str(k).strip()
    except Exception:
        pass
    try:
        project_root = Path(__file__).resolve().parent.parent
        secrets_file = project_root / ".streamlit" / "secrets.toml"
        if secrets_file.exists():
            for line in secrets_file.read_text(encoding="utf-8").splitlines():
                line = line.strip()
                if line.startswith("GROQ_API_KEY") and "=" in line:
                    val = line.split("=", 1)[1].strip().strip('"').strip("'")
                    if val:
                        return val
    except Exception:
        pass
    return None


# ── Whisper Model (lazy-loaded singleton) ────────────────────────────────────

_whisper_model = None


def _get_whisper_model() -> "WhisperModel":
    """Load the faster-whisper model (cached after first call)."""
    global _whisper_model
    if _whisper_model is None:
        if not WHISPER_AVAILABLE:
            raise RuntimeError(
                "faster-whisper is not installed. "
                "Install it with: pip install faster-whisper"
            )
        print(f"  Loading Whisper model ({WHISPER_MODEL_SIZE})... ", end="", flush=True)
        _whisper_model = WhisperModel(
            WHISPER_MODEL_SIZE,
            device=WHISPER_DEVICE,
            compute_type=WHISPER_COMPUTE_TYPE,
        )
        print("done.")
    return _whisper_model


# ── Audio Recording ──────────────────────────────────────────────────────────

def check_microphone() -> bool:
    """Check if a microphone is available."""
    if not AUDIO_AVAILABLE:
        return False
    try:
        devices = sd.query_devices()
        # Check if there's at least one input device
        for d in devices:
            if d["max_input_channels"] > 0:
                return True
        return False
    except Exception:
        return False


def record_audio(
    max_duration: int = 120,
    silence_threshold: float = 0.01,
    silence_duration: float = 5.0,
) -> np.ndarray:
    """
    Record audio from the microphone until the user stops speaking
    (silence detected) or max_duration is reached.

    The recording uses a press-Enter-to-stop approach for reliability,
    with an optional auto-stop on extended silence.

    Args:
        max_duration: Maximum recording length in seconds.
        silence_threshold: RMS amplitude below which audio is considered silence.
        silence_duration: Seconds of continuous silence before auto-stopping.

    Returns:
        numpy array of audio samples (float32, 16kHz, mono).
    """
    if not AUDIO_AVAILABLE:
        raise RuntimeError("Audio libraries not available (sounddevice/scipy).")

    print(f"\n Recording... (speak your answer, press Enter when done)")
    print(f"      Max duration: {max_duration}s | Auto-stop after {silence_duration}s silence")

    audio_chunks = []
    is_recording = True
    chunk_duration = 0.5  # record in 0.5s chunks
    chunk_samples = int(SAMPLE_RATE * chunk_duration)
    silence_counter = 0.0

    try:
        stream = sd.InputStream(
            samplerate=SAMPLE_RATE,
            channels=CHANNELS,
            dtype="float32",
            blocksize=chunk_samples,
        )
        stream.start()

        start_time = time.time()

        while is_recording:
            elapsed = time.time() - start_time

            # Check max duration
            if elapsed >= max_duration:
                print(f"\n  Max duration ({max_duration}s) reached.")
                break

            # Read a chunk
            data, overflowed = stream.read(chunk_samples)
            audio_chunks.append(data.copy())

            # Check for silence (auto-stop)
            rms = np.sqrt(np.mean(data ** 2))
            if rms < silence_threshold:
                silence_counter += chunk_duration
                if silence_counter >= silence_duration and elapsed > 3.0:
                    # Only auto-stop if we've been recording for at least 3 seconds
                    print(f"\n Silence detected, stopping recording.")
                    break
            else:
                silence_counter = 0.0

            # Show recording indicator
            bar_len = int(elapsed) % 4
            indicator = "." * (bar_len + 1)
            print(f"\r Recording {elapsed:.0f}s {indicator}    ", end="", flush=True)

        stream.stop()
        stream.close()

    except KeyboardInterrupt:
        print("\n  Recording stopped by user.")
    except Exception as e:
        print(f"\n Recording error: {e}")
        raise

    if not audio_chunks:
        raise RuntimeError("No audio recorded.")

    audio = np.concatenate(audio_chunks, axis=0)
    duration = len(audio) / SAMPLE_RATE
    print(f"\n  ✓ Recorded {duration:.1f}s of audio.")
    return audio


def save_audio_to_temp(audio: np.ndarray) -> str:
    """Save audio array to a temporary WAV file and return the path."""
    temp_dir = tempfile.gettempdir()
    temp_path = os.path.join(temp_dir, "interview_answer.wav")

    # Convert float32 [-1, 1] to int16
    audio_int16 = (audio * 32767).astype(np.int16)
    wav_write(temp_path, SAMPLE_RATE, audio_int16)
    return temp_path


# ── Transcription ────────────────────────────────────────────────────────────

def transcribe_audio(audio: np.ndarray) -> str:
    """
    Transcribe recorded audio using Groq Whisper or faster-whisper.

    Args:
        audio: numpy array of audio samples (float32, 16kHz, mono).

    Returns:
        Transcribed text string.
    """
    temp_path = save_audio_to_temp(audio)
    try:
        return transcribe_file(temp_path)
    finally:
        try:
            os.remove(temp_path)
        except OSError:
            pass


def transcribe_file(filepath: str) -> str:
    """
    Transcribe an audio file using Groq Whisper (cloud) or faster-whisper (local).

    Args:
        filepath: Path to a WAV/MP3/etc audio file.

    Returns:
        Transcribed text string.
    """
    groq_key = get_groq_api_key()
    if groq_key and GROQ_AVAILABLE:
        try:
            print(f" Transcribing with Groq ({GROQ_WHISPER_MODEL})...", end=" ", flush=True)
            client = Groq(api_key=groq_key)
            with open(filepath, "rb") as f:
                filename = Path(filepath).name or "audio.wav"
                transcription = client.audio.transcriptions.create(
                    file=(filename, f),
                    model=GROQ_WHISPER_MODEL,
                    language="en",
                    temperature=0.0,
                )
            full_text = (transcription.text or "").strip()
            print("done.")
            return full_text
        except Exception as groq_err:
            print(f"Groq transcription error ({groq_err}), falling back to local faster-whisper...")

    model = _get_whisper_model()

    print(" Transcribing with faster-whisper...", end=" ", flush=True)
    segments, info = model.transcribe(
        filepath,
        language="en",
        beam_size=5,
        vad_filter=True,
    )

    full_text = " ".join(segment.text.strip() for segment in segments)
    full_text = full_text.strip()
    print("done.")

    return full_text


# ── High-level API for the Interview Engine ──────────────────────────────────

def get_spoken_answer(max_duration: int = 120, silence_duration: float = 5.0) -> str:
    """
    Record audio from the microphone and return the transcribed text.

    Returns:
        Transcribed answer text, or empty string if recording/transcription fails.
    """
    try:
        audio = record_audio(max_duration=max_duration, silence_duration=silence_duration)
        text = transcribe_audio(audio)
        if text:
            print(f"\n Transcription: \"{text}\"")
        else:
            print("\n No speech detected in the recording.")
        return text
    except Exception as e:
        print(f"\n Speech-to-text failed: {e}")
        return ""


def is_speech_available() -> bool:
    """Check if speech-to-text is fully available (mic + whisper/groq)."""
    has_transcriber = bool(get_groq_api_key()) or WHISPER_AVAILABLE
    return AUDIO_AVAILABLE and has_transcriber and check_microphone()


# ── Quick self-test ──────────────────────────────────────────────────────────

if __name__ == "__main__":
    print("=" * 60)
    print("  Speech-to-Text Module — Self Test")
    print("=" * 60)

    print(f"\n  Audio libraries available: {AUDIO_AVAILABLE}")
    print(f"  Faster-whisper available:  {WHISPER_AVAILABLE}")
    print(f"  Microphone detected:       {check_microphone()}")
    print(f"  Speech mode ready:         {is_speech_available()}")

    if is_speech_available():
        print("\n  Testing microphone recording + transcription...")
        text = get_spoken_answer(max_duration=10)
        print(f"\n  Result: '{text}'")
    else:
        print("\n Speech mode not available. Text-only mode will be used.")

