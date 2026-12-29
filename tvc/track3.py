"""Follows the car's inside in the side shot, so that the view in the windscreen can be replaced by a traffic jam."""
import cv2, numpy as np, json, sys
from scipy.signal import savgol_filter
name, a, b = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]); P = f'work/f/{name}/t/%04d.jpg'; S = 540 / 2160
g = lambda i: cv2.cvtColor(cv2.resize(cv2.imread(P % i), None, fx=S, fy=S, interpolation=3), cv2.COLOR_BGR2GRAY)
r = g(a); m = np.zeros_like(r); m[:140, 60:] = 255; m[430:640, 270:] = 255; m[230:420, 215:262] = 255; m[640:, 440:] = 255
p = cv2.goodFeaturesToTrack(r, 500, .004, 6, mask=m); out = []; prev = r; q = p.copy(); ok = np.ones(len(p), bool)
for i in range(a, b):
    f = g(i); n, s, e = cv2.calcOpticalFlowPyrLK(r, f, p, q.copy(), winSize=(25, 25), maxLevel=4, flags=cv2.OPTFLOW_USE_INITIAL_FLOW); s = s[:, 0] == 1
    M, inl = cv2.estimateAffinePartial2D(p[s], n[s], ransacReprojThreshold=2.5); out.append(M.ravel()); q = cv2.transform(p, M).astype('float32')
    if i % 40 == 0: print(i, int(inl.sum()), len(p), M.round(2).tolist())
o = savgol_filter(np.array(out), 7, 2, axis=0); json.dump(dict(a=a, m=o.tolist()), open(f'work/{name}.json', 'w'))
