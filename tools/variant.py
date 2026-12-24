import re, sys
v = sys.argv[1]; p = 'app/src/main/assets/index.html'; t = open(p).read()
i, j = t.index('<style>'), t.index('</style>'); c = t[i:j]
def grads(c, kind):
    out = ''; k = 0
    for m in re.finditer(kind, c):
        if m.start() < k: continue
        e = m.end(); d = 1
        while d: d += {'(': 1, ')': -1}.get(c[e], 0); e += 1
        out += c[k:m.start()] + 'linear-gradient(#a87a3b,#a87a3b)'; k = e
    return out + c[k:]
if v == 'conic': c = grads(c, r'conic-gradient\(')
if v == 'repeating': c = grads(c, r'repeating-linear-gradient\(')
if v == 'allgrad': c = grads(c, r'(?:repeating-)?(?:linear|radial|conic)-gradient\(')
if v == 'shadow': c = re.sub(r'(box|text)-shadow:[^;}]*', 'x:y', c)
if v == 'tick': c = re.sub(r'animation:tick [^;}]*;will-change:transform', '', c)
if v == 'backface': c = c.replace('backface-visibility:hidden', '')
if v == 'hidden': c += '#radio{visibility:hidden}'
open(p, 'w').write(t[:i] + c + t[j:])
