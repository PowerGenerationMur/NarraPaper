"""The timing of the fifth film: two black title cards, a modern car that meets another one, an old blue car with a radio, the app. Arabic, long."""
import soundfile as sf, os, json
GUESS = dict(t1=1.0, h1=3.1, h3=1.48, h2=2.6, t2=1.1, j1=4.6, e2=2.08, r1=9.33, n1=4.62, n2=5.85)
MARK = dict(what=.52, read=.26, hear=.675)
if os.path.exists('voice5.json'): MARK.update(json.load(open('voice5.json'))['marks'])
def cut():
    p = 'work/voice/e/{}.wav'; D = {k: sf.info(p.format(k)).duration if os.path.exists(p.format(k)) else v for k, v in GUESS.items()}; T, V = {}, {}
    def say(k, t): V[k] = t; return t + D[k]
    T['card1'] = 0; e = say('t1', .55); T['side'] = max(2.0, e + .35); e = say('h1', T['side'] + .35); T['jam'] = T['side'] + 1.35; T['face'] = T['jam'] + 1.05
    e = say('h3', max(e + .30, T['face'] + .6)); T['wheel'] = V['h3'] + .55; T['ding'] = max(e + .15, T['wheel'] + .85); e = say('h2', T['ding'] + .62); T['look'] = V['h2'] + D['h2'] * MARK['what'] - .1
    T['green'] = e + .12; T['rush'] = T['green'] + .95; T['hand2'] = T['rush'] + 1.0; T['near'] = T['hand2'] + 1.45; T['hit'] = T['near'] + .62; T['dazed'] = T['hit'] + 2.25; T['card2'] = T['dazed'] + 1.75
    e = say('t2', T['card2'] + .75); T['calm'] = max(T['card2'] + 2.15, e + .35); e = say('j1', T['calm'] + .75); T['man'] = T['calm'] + 2.35; e = say('e2', e + .25); T['radio'] = e - .15; T['click'] = T['radio'] + .55; e = say('r1', T['click'] + .85); T['man2'] = V['r1'] + D['r1'] * .30; T['radio2'] = V['r1'] + D['r1'] * .66
    T['app'] = e + .10; T['phone'] = T['app'] + .8; e = say('n1', T['phone'] + .10); T['read'] = V['n1'] + D['n1'] * MARK['read'] - .1; T['cafe'] = T['read'] + 1.7; T['hear'] = max(V['n1'] + D['n1'] * MARK['hear'], T['cafe'] + .8)
    for i, k in enumerate(('chop', 'shower', 'wood', 'ride')): T[k] = T['hear'] + i * 1.1
    T['end'] = T['ride'] + 1.35; e = say('n2', T['end'] + .4); T['total'] = e + 1.6; return dict(T=T, V=V, D=D)
if __name__ == '__main__': o = cut(); [print({k: round(v, 2) for k, v in o[q].items()}) for q in 'TVD']
