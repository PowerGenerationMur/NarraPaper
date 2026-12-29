"""What was read against what is written, sound by sound. Nothing here needs a model."""
import re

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

def lengths(ipa):
    """[(sound, long)]: a long vowel or a doubled consonant is one long sound."""
    out = []
    for c in re.sub('[ˈˌ ˤˠʲʰ\\n.‿͡ʔʕ|\u032a]', '', re.sub(r'\(\w+\)', '', ipa)):
        if c == 'ː' and out:
            out[-1] = out[-1][0], True
        elif out and SAME.get(c, c) == out[-1][0] and c not in 'ː':
            out[-1] = out[-1][0], True
        elif c != 'ː':
            out.append((SAME.get(c, c), False))
    return out

def matched(flat, heard):
    """{number of a written sound: number of the sound that was heard for it}"""
    n, m = len(flat), len(heard)
    cost = [[i + j if not i or not j else 0 for j in range(m + 1)] for i in range(n + 1)]
    for i in range(1, n + 1):
        for j in range(1, m + 1):
            cost[i][j] = min(cost[i - 1][j] + 1, cost[i][j - 1] + 1, cost[i - 1][j - 1] + (flat[i - 1][1] != heard[j - 1][0]))
    i, j, met = n, m, {}
    while i and j:
        if cost[i][j] == cost[i - 1][j - 1] + (flat[i - 1][1] != heard[j - 1][0]):
            i, j = i - 1, j - 1
            if flat[i][1] == heard[j][0]:
                met[i] = j
        elif cost[i][j] == cost[i - 1][j] + 1:
            i -= 1
        else:
            j -= 1
    return met

def faults(want, heard):
    """[(number of the word, what is wrong)]. want: the sounds of every word; heard: [(sound, long, middle in seconds)].
    A letter counts when half a word is not what is written; a doubling or a long vowel when it passes as fast as a plain one."""
    flat = [(i, s, long) for i, w in enumerate(want) for s, long in w]
    m, met = len(heard), matched(flat, heard)
    room = lambda j: heard[j + 1][2] - heard[j - 1][2] if 0 < j < m - 1 else None
    vowel = lambda s: s in 'aiu'
    usual = {}
    for kind in (True, False):
        plain = sorted(room(j) for i, j in met.items() if not flat[i][2] and vowel(flat[i][1]) == kind and room(j))
        usual[kind] = plain[len(plain) // 2] if len(plain) > 4 else None
    out = []
    for w, sounds_of in enumerate(want):
        mine = [i for i, x in enumerate(flat) if x[0] == w]
        if len(mine) > 2 and sum(i not in met for i in mine) * 2 >= len(mine):
            out.append((w, 'حرف'))
            continue
        for i in mine:
            j, plain = met.get(i), usual[vowel(flat[i][1])]
            if flat[i][2] and j is not None and not heard[j][1] and plain and room(j) and room(j) <= plain:
                out.append((w, 'مد' if vowel(flat[i][1]) else 'شدة'))
                break
    return out

# How long the announcer rests, in seconds. A full stop ends the thought; two dots or a semicolon hold it; after a colon somebody begins to speak; a comma is a breath.
RESTS = {'.': .46, '!': .46, '؟': .46, '?': .46, '..': .36, '؛': .36, ':': .3, '،': .24, ',': .24, '-': .2}
NONE = .13

def mark(between):
    """The sign that stands between two words, or None. How much room the text leaves there means nothing."""
    between = re.sub(r'\s+', '', between).replace('…', '..').replace('–', '-').replace('—', '-')
    if '..' in between:
        return '..'
    return next((c for c in '.!؟?؛:،,-' if c in between), None)

def stops(want, heard, marks):
    """[(from, to, sign)]: the seconds between which the announcer passes from one word to the next, wherever a sign stands. marks: what follows every word but the last."""
    flat = [(i, s, long) for i, w in enumerate(want) for s, long in w]
    met, first, last = matched(flat, heard), {}, {}
    for i, j in sorted(met.items()):
        first.setdefault(flat[i][0], heard[j][2])
        last[flat[i][0]] = heard[j][2]
    out = []
    for w, sign in enumerate(marks):
        if sign and w in last and w + 1 in first and last[w] < first[w + 1]:
            out.append((last[w], first[w + 1], sign))
    return out

def rests(quiet, passes, signs):
    """How long every silence of a recording should be. quiet: [(from, to)] in seconds; passes: what stops() found; signs: how many signs the text has.
    A silence where no sign stands is short. If a sign could not be placed, nobody knows which silence is its own, so they keep a little more."""
    other, out = NONE if len(passes) == signs else .24, []
    for a, b in quiet:
        here = [(min(b, y) - max(a, x), sign) for x, y, sign in passes if min(b, y) - max(a, x) > 0]
        out.append(None if not here else max(here)[1])
    for x, y, sign in passes:  # Of two silences at one sign the longer one is the rest.
        mine = [i for i, (a, b) in enumerate(quiet) if out[i] == sign and min(b, y) > max(a, x)]
        for i in mine:
            if i != max(mine, key=lambda i: quiet[i][1] - quiet[i][0]):
                out[i] = None
    return [RESTS[sign] if sign else min(b - a, other) for (a, b), sign in zip(quiet, out)]
