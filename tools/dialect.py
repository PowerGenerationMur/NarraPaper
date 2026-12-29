"""The breaks are spoken as people speak in Baghdad: گ and چ stay what they are, and no word gets an ending of the written language."""
import re
ENDINGS = re.compile('[\u064b-\u064d]')

def spoken(text):
    """The line as the announcer gets it. Marks inside a word are the writer's own and stay."""
    text = re.sub('[\u200b-\u200f\u202a-\u202e\u2060-\u2069\ufeff\u0640]', '', text)
    text = text.replace('ک', 'ك').replace('ی', 'ي').replace('ھ', 'ه')
    text = re.sub('[\u064e\u064f\u0650\u0652]+(?=[\\s.،؛:!؟]|$)', '', ENDINGS.sub('', text))
    if re.search(r'\d|[A-Za-z]', text):
        raise ValueError('write figures and foreign words as they are said: ' + text)
    text = re.sub(r'\s+', ' ', text).strip()
    return text if text[-1] in '.!؟' else text + '.'
