"""The timing of the second look: slower, softer. Arabic, long."""
import soundfile as sf
TURN = {'1': [3.07], '2': [2.17], '4': [1.81], '5': [1.56], '6': [2.84, 5.88]}
def cut():
    D = {k: sf.info(f'work/voice/b/{k}.wav').duration for k in '12345678'}; T, V = {}, {}
    def say(k, t): V[k] = t; return t + D[k]
    T['side'] = 0; e = say('1', .9); T['road'] = 2.5; T['face'] = 4.15; T['wheel'] = e + .25; e = say('2', T['wheel'] + .75); T['text'] = V['2'] + .62; T['hand'] = V['2'] + 1.7
    T['glance'] = e - .75; T['near'] = T['glance'] + 1.25; T['up'] = T['near'] + .85; T['touch'] = T['up'] + .42; T['hit'] = T['touch'] + .38; T['cars'] = T['hit'] + .62; T['dazed'] = T['cars'] + 2.0; T['call'] = T['dazed'] + 2.1; T['news'] = T['call'] + 1.8
    e = say('3', T['news'] + .3); T['dent2'] = V['3'] + 3.74; T['chat'] = e - .05; T['words'] = T['chat'] + 2.5; e = say('4', T['words'] + .25); T['radio'] = e + .55; e = say('5', T['radio'] + .6); T['spider'] = V['5'] + TURN['5'][0] + .4
    T['classic'] = e + .15; e = say('6', T['classic'] + .3); T['spider2'] = V['6'] + TURN['6'][0] - .05; T['man2'] = T['spider2'] + 1.55; T['dash'] = V['6'] + TURN['6'][1] - .15; T['app'] = e + .4; e = say('7', T['app'] + .55); T['end'] = e + .3; e = say('8', T['end'] + .65); T['total'] = e + 2.5
    return dict(T=T, V=V, D=D)
if __name__ == '__main__': o = cut(); print({k: round(v, 2) for k, v in o['T'].items()}); print({k: round(v, 2) for k, v in o['V'].items()})
