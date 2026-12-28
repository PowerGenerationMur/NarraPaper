"""The timing of the fourth film: the road opens while he reads, a real bump; the other one hears of it on his radio. Arabic, long."""
import soundfile as sf, os
GUESS = dict(d1=3.7, d2=1.9, d3=4.3, e1=5.4, e2=2.9, r1=9.33, n1=5.0, n2=6.0)
MARK = dict(jam=.45, what=.62, read=.235, hear=.675)  # where a sentence turns, as a part of it
if os.path.exists('voice4.json'): import json; MARK.update(json.load(open('voice4.json'))['marks'])
def cut():
    D = {k: sf.info(f'work/voice/d/{k}.wav').duration if os.path.exists(f'work/voice/d/{k}.wav') else GUESS[k] for k in GUESS}; T, V = {}, {}
    def say(k, t): V[k] = t; return t + D[k]
    T['side'] = 0; e = say('d1', .9); T['jam'] = V['d1'] + D['d1'] * MARK['jam']; T['side2'] = max(e - .1, T['jam'] + 1.4); e = say('d2', T['side2'] + .35); T['ding'] = e + .15; T['hand'] = T['ding'] + .40; e = say('d3', T['ding'] + .75)
    T['green'] = V['d3'] + D['d3'] * MARK['what'] - .1; T['go'] = T['green'] + .95; T['rush'] = max(T['go'] + 1.0, e - .5); T['hand2'] = T['rush'] + 1.25; T['text'] = T['hand2'] + 1.35; T['bump'] = T['text'] + 1.0; T['hit'] = T['bump'] + 1.55; T['after'] = T['hit'] + 2.55; T['calm'] = T['after'] + 1.75
    T['man'] = T['calm'] + 1.8; e = say('e1', T['calm'] + 1.15); T['open'] = max(e - 1.5, T['man'] + 2.0); e = say('e2', e + .35); T['think'] = V['e2'] - .25; T['radio'] = e - .15; T['click'] = T['radio'] + .7; e = say('r1', T['click'] + 1.1); T['man2'] = V['r1'] + D['r1'] * .30; T['radio2'] = V['r1'] + D['r1'] * .66
    T['app'] = e + .10; T['phone'] = T['app'] + .8; e = say('n1', T['phone'] + .10); T['read'] = V['n1'] + D['n1'] * MARK['read'] - .1; T['cafe'] = T['read'] + 1.7; T['hear'] = max(V['n1'] + D['n1'] * MARK['hear'], T['cafe'] + .8)
    for i, k in enumerate(('chop', 'shower', 'wood', 'ride')): T[k] = T['hear'] + i * 1.15
    T['end'] = T['ride'] + 1.35; e = say('n2', T['end'] + .5); T['total'] = e + 1.9; return dict(T=T, V=V, D=D)
if __name__ == '__main__': o = cut(); [print({k: round(v, 2) for k, v in o[q].items()}) for q in 'TVD']
