"""The clock of the film made in Blender: when each shot starts, when each line is said (seconds)."""
import json, os
LEN = dict(A1=62, A2=36, A3=46, B1=84, B2=112, B3=30, C1=18, C2=72, C3=46, D1=144, D2=84, E0=60, E1=84, E2=54, E4=50, E3=36, F1=158, F3=48, F2=86, G=104)
def cut():
    T, n = {}, 0
    for k, v in LEN.items(): T[k] = n / 24; n += v
    T.update(total=n / 24, hit=T['C2'] + 10.5 / 24, ding=T['B1'] + .75, morph=T['F1'] + .85); D = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'voice7.json')))
    V = dict(k1=.75, k2=T['ding'] + .75, k3=T['D1'] + .25, k5=T['E0'] + .75); V['k4'] = T['D2'] + .10; V['k6'] = V['k5'] + D['k5'] + .22; V['k10'] = max(T['E3'] - .1, V['k6'] + D['k6'] + .15); V['n7'] = V['k10'] + D['k10'] + .22; V['k8'] = max(T['F3'] - .1, V['n7'] + D['n7'] + .15); V['k9'] = V['k8'] + D['k8'] + .30
    return dict(T=T, V=V, D=D, LEN=LEN)
if __name__ == '__main__':
    c = cut()
    for k, t in sorted([(k, round(t, 2)) for k, t in c['T'].items()] + [(k, (round(t, 2), round(t + c['D'][k], 2))) for k, t in c['V'].items()], key=lambda q: q[1] if isinstance(q[1], float) else q[1][0]): print(k, t)
