"""Hears whether Arabic was read as it is written: the sounds in a recording against the sounds of its text with the vowel marks. Needs espeak-ng."""
import json, re, subprocess
import torch, torchaudio
from sounds import apart, faults, lengths, mark, sounds, stops

MODEL = 'facebook/wav2vec2-xlsr-53-espeak-cv-ft'  # Apache 2.0

class Listener:
    def __init__(self):
        from huggingface_hub import hf_hub_download
        from transformers import AutoModelForCTC, Wav2Vec2FeatureExtractor
        self.model, self.ear = AutoModelForCTC.from_pretrained(MODEL).eval(), Wav2Vec2FeatureExtractor.from_pretrained(MODEL)
        self.names = {v: k for k, v in json.load(open(hf_hub_download(MODEL, 'vocab.json'))).items()}

    def written(self, text):
        return subprocess.run(['espeak-ng', '-v', 'ar', '-q', '--ipa', text], capture_output=True, text=True, check=True).stdout

    def hear(self, sound, rate):
        """[(sign, the second at which it is heard)]"""
        y = torchaudio.functional.resample(torch.from_numpy(sound), rate, 16000).numpy()
        with torch.no_grad():
            ids = self.model(**self.ear(y, sampling_rate=16000, return_tensors='pt')).logits[0].argmax(-1).tolist()
        step = len(y) / 16000 / max(1, len(ids))
        return [(self.names[k], n * step) for n, (k, before) in enumerate(zip(ids, [None] + ids)) if k != before and not self.names[k].startswith('<')]

    def wrong(self, text, sound, rate, heard=None):
        """The share of sounds that differ. About a tenth is this listener's own mistakes."""
        want = sounds(self.written(text))
        return apart(want, sounds(''.join(k for k, _ in heard or self.hear(sound, rate)))) / max(1, len(want))

    def words(self, text, sound, rate, heard=None):
        """[(word, what is wrong)]: a letter, a doubling (شدة) or a long vowel (مد)."""
        said = re.findall('[\u0621-\u0652\u0670]+', text)
        want = [lengths(self.written(w)) for w in said]
        got = [(s, long, at) for k, at in heard or self.hear(sound, rate) for s, long in lengths(k)]
        return [(said[w], what) for w, what in faults(want, got)]

    def stops(self, text, sound, rate, heard=None):
        """([(from, to, sign)], how many signs the text has inside it): where in the recording the announcer passes a full stop, a comma or another sign."""
        said = list(re.finditer('[\u0621-\u0652\u0670]+', text))
        marks = [mark(text[a.end():b.start()]) for a, b in zip(said, said[1:])]
        got = [(s, long, at) for k, at in heard or self.hear(sound, rate) for s, long in lengths(k)]
        return stops([lengths(self.written(w[0])) for w in said], got, marks), sum(map(bool, marks))
