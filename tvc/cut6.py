"""The timing of the sixth film: the young man looks down at the phone in his hand, plays with it, reads, and so meets the car in front; the old car as it is. Arabic, long."""
import soundfile as sf, os, json
GUESS = dict(t1=.95, h1=2.95, h3=1.54, h2=2.62, t2=.99, j1=4.69, e2=2.08, r1=9.33, n1=4.62, n2=5.85)
MARK = dict(what=.62, read=.26, hear=.675)
if os.path.exists('voice6.json'): MARK.update(json.load(open('voice6.json'))['marks'])
def cut():
    p = 'work/voice/f/{}.wav'; D = {k: sf.info(p.format(k)).duration if os.path.exists(p.format(k)) else v for k, v in GUESS.items()}; T, V = {}, {}
    def say(k, t): V[k] = t; return t + D[k]
    T['card1'] = 0; e = say('t1', .55); T['side'] = max(1.95, e + .35); e = say('h1', T['side'] + .3); T['jam'] = T['side'] + 1.15; T['face'] = T['jam'] + 1.0
    T['down'] = max(e + .10, T['face'] + .9); e = say('h3', T['down'] + .12); T['lap'] = T['down'] + 1.05; T['ding'] = max(e + .10, T['lap'] + 1.0); T['wheel'] = T['ding'] + .55; e = say('h2', T['wheel'] + .12); T['look'] = V['h2'] + D['h2'] * MARK['what'] - .1
    T['green'] = max(e + .10, T['look'] + 1.0); T['rush'] = T['green'] + .85; T['play'] = T['rush'] + .85; T['hand2'] = T['play'] + 1.15; T['eyes'] = T['hand2'] + 1.30; T['near'] = T['eyes'] + .85; T['hit'] = T['near'] + .62; T['dazed'] = T['hit'] + 2.0; T['card2'] = T['dazed'] + 1.55
    e = say('t2', T['card2'] + .72); T['calm'] = max(T['card2'] + 2.0, e + .3); e = say('j1', T['calm'] + .6); T['man'] = T['calm'] + 1.9; e = say('e2', e + .22); T['radio'] = e - .15; T['click'] = T['radio'] + .5; e = say('r1', T['click'] + .82); T['man2'] = V['r1'] + D['r1'] * .30; T['radio2'] = V['r1'] + D['r1'] * .66
    T['app'] = e + .10; T['phone'] = T['app'] + .8; e = say('n1', T['phone'] + .10); T['read'] = V['n1'] + D['n1'] * MARK['read'] - .1; T['cafe'] = T['read'] + 1.6; T['hear'] = max(V['n1'] + D['n1'] * MARK['hear'], T['cafe'] + .8)
    for i, k in enumerate(('chop', 'shower', 'wood', 'ride')): T[k] = T['hear'] + i * 1.05
    T['end'] = T['ride'] + 1.3; e = say('n2', T['end'] + .4); T['total'] = e + 1.5; return dict(T=T, V=V, D=D)
if __name__ == '__main__': o = cut(); [print({k: round(v, 2) for k, v in o[q].items()}) for q in 'TVD']
