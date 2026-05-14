from __future__ import annotations

import tempfile
from pathlib import Path

import numpy as np

try:
    import sounddevice as sd
    import soundfile as sf
except ImportError:  # pragma: no cover - optional dependency
    sd = None
    sf = None

try:
    from faster_whisper import WhisperModel
except ImportError:  # pragma: no cover - optional dependency
    WhisperModel = None


class STT:
    def __init__(self, model_name: str = "whisper-large-v3", device: str = "auto") -> None:
        self.model_name = model_name
        self.device = device
        self._model = None

    def transcribe(self, audio_path: str) -> str:
        if WhisperModel is None:
            raise RuntimeError("faster-whisper is not installed.")
        if self._model is None:
            self._model = WhisperModel(self.model_name, device=self.device, compute_type="int8")
        segments, _ = self._model.transcribe(audio_path, language="zh")
        return "".join(segment.text.strip() for segment in segments).strip()

    def transcribe_from_mic(self, timeout_seconds: int = 30) -> tuple[str, str]:
        if sd is None or sf is None:
            raise RuntimeError("Microphone recording dependencies are not installed.")

        sample_rate = 16000
        frames = int(timeout_seconds * sample_rate)
        recording = sd.rec(frames, samplerate=sample_rate, channels=1, dtype="float32")
        sd.wait()

        temp_dir = Path(tempfile.mkdtemp(prefix="voice_dating_sim_"))
        audio_path = temp_dir / "input.wav"
        sf.write(audio_path, np.squeeze(recording), sample_rate)
        transcript = self.transcribe(str(audio_path))
        return transcript, str(audio_path)

    def transcribe_text_input(self) -> str:
        return input("你: ").strip()
