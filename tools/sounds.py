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

def faults(want, heard):
    """[(number of the word, what is wrong)]. want: the sounds of every word; heard: [(sound, long, middle in seconds)].
    A letter counts when half a word is not what is written; a doubling or a long vowel when it passes as fast as a plain one."""
    flat = [(i, s, long) for i, w in enumerate(want) for s, long in w]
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
