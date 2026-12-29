"""The timing of the third film: one story without a word on the screen, and the app only at its end. Arabic, long."""
import soundfile as sf, os
PICK = dict(a1='a1', a2='a2', c1='c1', c2='c2', r1='r1', n1='n1', n2='n2'); GUESS = dict(a1=5.0, a2=2.9, c1=4.6, c2=2.7, r1=8.6, n1=5.0, n2=6.2)
MARK = dict(jam=.636, read=.235, hear=.675)  # where a sentence turns, as a part of it
def cut():
    D = {k: sf.info(f'work/voice/c/{k}.wav').duration if os.path.exists(f'work/voice/c/{k}.wav') else GUESS[k] for k in PICK}; T, V = {}, {}
    def say(k, t): V[k] = t; return t + D[k]
    T['side'] = 0; e = say('a1', 1.0); T['jam'] = V['a1'] + D['a1'] * MARK['jam']; T['side2'] = e - .1; e = say('a2', T['side2'] + .45); T['ding'] = e + .35; T['hand'] = T['ding'] + .45; T['bump'] = T['hand'] + 2.5; T['hit'] = T['bump'] + 1.55; T['calm'] = T['hit'] + 3.35
    T['man'] = T['calm'] + 2.0; e = say('c1', T['calm'] + 1.35); T['open'] = max(e - 1.3, T['man'] + 2.2); e = say('c2', e + .45); T['think'] = V['c2'] - .25; T['radio'] = e - .1; T['click'] = T['radio'] + .75; e = say('r1', T['click'] + 1.15); T['man2'] = V['r1'] + D['r1'] * .30; T['radio2'] = V['r1'] + D['r1'] * .66
    T['app'] = e + .15; T['phone'] = T['app'] + .9; e = say('n1', T['phone'] + .15); T['read'] = V['n1'] + D['n1'] * MARK['read'] - .1; T['cafe'] = T['read'] + 1.75
    T['hear'] = V['n1'] + D['n1'] * MARK['hear']
    if T['hear'] < T['cafe'] + .95: T['hear'] = T['cafe'] + .95
    for i, k in enumerate(('chop', 'shower', 'wood', 'ride')): T[k] = T['hear'] + i * 1.15
    T['end'] = T['ride'] + 1.5; e = say('n2', T['end'] + .7); T['total'] = e + 2.2; return dict(T=T, V=V, D=D)
if __name__ == '__main__': o = cut(); print({k: round(v, 2) for k, v in o['T'].items()}); print({k: round(v, 2) for k, v in o['V'].items()}); print({k: round(v, 2) for k, v in o['D'].items()})
