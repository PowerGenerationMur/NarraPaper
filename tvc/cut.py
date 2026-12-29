"""When everything happens, from the length of the spoken lines. cut.py LANG"""
import sys, json, os, soundfile as sf
GUESS = {'ar': {'1': 4.6, '2': 4.6, '3': 6.2, '4': 3.6, '5': 4.6, '6': 7.8, '7': 3.4, '8': 2.2}, 'en': {'1': 4.4, '2': 4.4, '3': 5.8, '4': 3.4, '5': 4.6, '6': 6.6, '7': 3.2, '8': 2.4}}
# Where a new thought begins inside a line, heard in the chosen takes.
TURN = {'ar': {'1': [3.07], '2': [2.13], '4': [1.59], '5': [1.50], '6': [2.55, 5.35]}, 'en': {'1': [2.02], '2': [2.29], '4': [1.59], '5': [1.11], '6': [2.23, 4.54]}}
def cut(lang):
    d = dict(GUESS[lang])
    for k in d:
        p = f'work/voice/{lang}/{k}.wav'
        if os.path.exists(p): d[k] = sf.info(p).duration
    T, V = {}, {}
    def say(k, t): V[k] = t; return t + d[k]
    T['road'] = 0; e = say('1', .9); T['face'] = 2.5; T['alert'] = e + .25
    e = say('2', T['alert'] + .75); T['hand'] = T['alert'] + 1.7; T['inter'] = max(e - .5, T['hand'] + 1.9); T['hit'] = T['inter'] + 3.1
    T['after'] = T['hit'] + 1.9; T['call'] = T['after'] + .95; T['news'] = T['call'] + 1.9; e = say('3', T['news'] + .35); T['push'] = e - 1.5; T['black'] = e + .5
    e = say('4', T['black'] + .3); T['radio'] = e + .75; e = say('5', T['radio'] + .7); T['classic'] = e + .25
    e = say('6', T['classic'] + .35); T['app'] = e + .3; e = say('7', T['app'] + .75); T['end'] = e + .45; e = say('8', T['end'] + .7); T['total'] = e + 3.4
    return dict(T=T, V=V, D=d)
if __name__ == '__main__': o = cut(sys.argv[1]); print({k: round(v, 2) for k, v in o['T'].items()}); print({k: round(v, 2) for k, v in o['V'].items()})
