"""Hears whether a reading is in the voice of the app's owner, from its beginning to its end: no other voice, not for a moment either."""
import subprocess
import numpy as np
import torch, torchaudio

MODEL = 'speechbrain/spkrec-ecapa-voxceleb'  # Apache 2.0
# How alike two voices are, 1 being the same. WHOLE is for a line, PART for the least alike two seconds of it.
WHOLE, PART = .62, .3

class Owner:
    def __init__(self, recording):
        from speechbrain.inference.speaker import EncoderClassifier
        self.model = EncoderClassifier.from_hparams(source=MODEL)
        raw = subprocess.run(['ffmpeg', '-loglevel', 'error', '-i', recording, '-f', 'f32le', '-ar', '16000', '-ac', '1', '-'], capture_output=True, check=True).stdout
        self.voice = self.print_of(np.frombuffer(raw, dtype='<f4').copy())

    def print_of(self, a):
        with torch.no_grad():
            return torch.nn.functional.normalize(self.model.encode_batch(torch.from_numpy(a)[None]).flatten(), dim=0)

    def like(self, sound, rate):
        """How the line and its least alike part compare, in words, and whether that is good enough."""
        a = torchaudio.functional.resample(torch.from_numpy(np.array(sound, dtype=np.float32)), rate, 16000).numpy()
        whole = float(self.print_of(a) @ self.voice)
        part = min(float(self.print_of(a[max(0, min(i, len(a) - 32000)):][:32000]) @ self.voice) for i in range(0, max(1, len(a) - 16000), 16000))
        return f'{whole:.2f} (least {part:.2f}) like', whole >= WHOLE and part >= PART
