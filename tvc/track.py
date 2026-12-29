"""Follows the green screen of the phone in the hand: its four corners in every frame, from the four crosses on it."""
import cv2, numpy as np, json
P = 'work/f/hand/w/%04d.jpg'; pts = {}
def mask(im): b, g, r = [im[..., i].astype(int) for i in range(3)]; return ((g > 110) & (g > r * 1.5) & (g > b * 1.5)).astype('uint8')
def crosses(im):
    m = mask(im); c = max(cv2.findContours(m, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)[0], key=cv2.contourArea); full = np.zeros_like(m); cv2.drawContours(full, [c], -1, 1, -1)
    hole = (full & (im.min(2) > 150)).astype('uint8'); n, _, s, ce = cv2.connectedComponentsWithStats(hole); k = [ce[i] for i in range(1, n) if 120 < s[i][4] < 4000]
    return c, np.array(k)
def corners(c):  # The sides as straight lines, without the round ends.
    r = cv2.minAreaRect(c); q = cv2.boxPoints(r); s = q.sum(1); q = q[np.argsort(q[:, 1])]; t = q[:2][np.argsort(q[:2, 0])]; d = q[2:][np.argsort(q[2:, 0])]; q = np.array([t[0], t[1], d[1], d[0]]); pt = c[:, 0].astype(float); L = []
    for a, b in ((0, 1), (1, 2), (2, 3), (3, 0)):
        u = q[b] - q[a]; ln = np.hypot(*u); u = u / ln; n = np.array([-u[1], u[0]]); along = (pt - q[a]) @ u / ln; off = (pt - q[a]) @ n; e = pt[(along > .2) & (along < .8) & (abs(off) < ln * .12)]; vx, vy, x, y = cv2.fitLine(e.astype('float32'), cv2.DIST_HUBER, 0, .01, .01)[:, 0]; L.append((vx, vy, x, y))
    out = []
    for i in range(4):
        (a, b, x, y), (c1, d1, x2, y2) = L[i - 1], L[i]; s = np.linalg.solve([[a, -c1], [b, -d1]], [x2 - x, y2 - y]); out.append([x + s[0] * a, y + s[0] * b])
    return np.array(out)
from scipy.signal import savgol_filter, medfilt
a = np.array([corners(crosses(cv2.imread(P % i))[0]) for i in range(360)]); m = np.stack([[medfilt(a[:, i, j], 9) for j in (0, 1)] for i in range(4)]).transpose(2, 0, 1); print('jumps', np.abs(a - m).max((1, 2)).round(1).max(), 'jitter', np.abs(np.diff(m, axis=0)).max())
s = savgol_filter(m, 13, 2, axis=0); print('kept', np.abs(s - m).max()); json.dump(s.tolist(), open('work/hand.json', 'w'))
for i in (20, 230): im = cv2.imread(P % i); cv2.polylines(im, [s[i].astype(int)], 1, (0, 0, 255), 2); cv2.imwrite(f'work/t{i}.jpg', cv2.resize(im, (1024, 576)))
