"""Hears whether Arabic was read as it is written: the sounds in a recording against the sounds of its text with the vowel marks. Needs espeak-ng."""
import json, re, subprocess
import torch, torchaudio

MODEL = 'facebook/wav2vec2-xlsr-53-espeak-cv-ft'  # Apache 2.0
SAME = {'æ': 'a', 'ɑ': 'a', 'ɐ': 'a', 'ə': 'a', 'ʌ': 'a', 'ɛ': 'i', 'e': 'i', 'ɪ': 'i', 'ᵻ': 'i', 'y': 'i', 'ʊ': 'u', 'o': 'u', 'ɔ': 'u', 'ɒ': 'a'}

def sounds(ipa):
    return [SAME.get(c, c) for c in re.sub('[ˈˌ ˤˠʲʰ\\n.‿͡ʔʕ|ː]', '', re.sub(r'\(\w+\)', '', ipa))]

def apart(a, b):
    d = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        p, d[0] = d[0], i
        for j, y in enumerate(b, 1):
            p, d[j] = d[j], min(d[j] + 1, d[j - 1] + 1, p + (x != y))
    return d[-1]

class Listener:
    def __init__(self):
        from huggingface_hub import hf_hub_download
        from transformers import AutoModelForCTC, Wav2Vec2FeatureExtractor
        self.model, self.ear = AutoModelForCTC.from_pretrained(MODEL).eval(), Wav2Vec2FeatureExtractor.from_pretrained(MODEL)
        self.names = {v: k for k, v in json.load(open(hf_hub_download(MODEL, 'vocab.json'))).items()}

    def wrong(self, text, sound, rate):
        """The share of sounds that differ. About a tenth is this listener's own mistakes."""
        want = sounds(subprocess.run(['espeak-ng', '-v', 'ar', '-q', '--ipa', text], capture_output=True, text=True, check=True).stdout)
        y = torchaudio.functional.resample(torch.from_numpy(sound), rate, 16000).numpy()
        with torch.no_grad():
            ids = self.model(**self.ear(y, sampling_rate=16000, return_tensors='pt')).logits[0].argmax(-1).tolist()
        heard = ''.join(self.names[k] for k, before in zip(ids, [None] + ids) if k != before and not self.names[k].startswith('<'))
        return apart(want, sounds(heard)) / max(1, len(want))
