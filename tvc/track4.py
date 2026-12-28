"""Follows the green screen of the phone beside the coffee: work/app.json, the four corners in every picture."""
import cv2, numpy as np, json, re
from scipy.signal import savgol_filter, medfilt
src = open('track.py').read(); exec(src[src.index('def mask'):src.index('from scipy')])
def big(im): m = mask(im); return max(cv2.findContours(m, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)[0], key=cv2.contourArea)
a = np.array([corners(big(cv2.resize(cv2.imread(f'work/f/app/t/{i:04d}.jpg'), (1920, 1080), interpolation=3))) for i in range(240)]) / (1920, 1080)
a = np.stack([[medfilt(a[:, i, j], 9) for j in (0, 1)] for i in range(4)]).transpose(2, 0, 1); print('step', abs(np.diff(a, axis=0)).max((1, 2)).max() * 1920); s = savgol_filter(a, 11, 2, axis=0); print('kept', abs(s - a).max() * 1920); json.dump(s.tolist(), open('work/app.json', 'w')); print((s[0] * (1920, 1080)).round())
