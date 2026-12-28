"""The old car on the road, from one real picture taken while it drove (Stock 220831085): the car stays, the road and the trees go by, the wheels turn. Its red becomes the blue of the car we see from inside.
python3 chev.py : makes work/chev/{car,bg}.png"""
import cv2, numpy as np, math, os, sys
WH = ((1743, 1168, 58, 66), (1393, 1177, 34, 50), (2082, 1184, 38, 46))  # the wheels: middle and half axes
def make():
    a = cv2.imread('work/clips/220831085.jpg'); h, w = a.shape[:2]; m = np.full((h, w), cv2.GC_BGD, 'uint8'); m[850:1260, 1270:2215] = cv2.GC_PR_FGD
    poly = np.float32([(566, 455), (590, 440), (612, 440), (640, 400), (690, 384), (780, 379), (822, 384), (846, 416), (900, 424), (950, 432), (958, 470), (962, 500), (936, 508), (925, 532), (890, 534), (880, 512), (800, 518), (790, 540), (758, 542), (742, 526), (640, 518), (628, 536), (606, 534), (596, 508), (566, 498)]) * 2.2857
    z = np.zeros((h, w), 'uint8'); cv2.fillPoly(z, [poly.astype(int)], 255); m[cv2.dilate(z, np.ones((25, 25))) == 0] = cv2.GC_BGD; m[cv2.erode(z, np.ones((23, 23))) > 0] = cv2.GC_FGD
    cv2.grabCut(a, m, None, np.zeros((1, 65)), np.zeros((1, 65)), 6, cv2.GC_INIT_WITH_MASK); c = ((m == 1) | (m == 3)).astype('uint8') * 255; c = cv2.morphologyEx(cv2.morphologyEx(c, cv2.MORPH_OPEN, np.ones((5, 5))), cv2.MORPH_CLOSE, np.ones((15, 15)))
    n, l, s, _ = cv2.connectedComponentsWithStats(c); c = (l == 1 + s[1:, 4].argmax()).astype('uint8') * 255; al = cv2.GaussianBlur(c, (0, 0), 1.6).astype('float32') / 255
    # its own shadow goes with it
    g = np.zeros((h, w), 'float32'); cv2.ellipse(g, (1690, 1214), (470, 34), 0, 0, 360, 1, -1); g = cv2.GaussianBlur(g, (0, 0), 16) * (np.arange(h)[:, None] > 1150)
    f = a.astype('float32') / 255; hs = cv2.cvtColor(f, cv2.COLOR_BGR2HSV); H, S, V = hs[..., 0], hs[..., 1], hs[..., 2]; hd = np.where(H > 180, 360 - H, H * 1.25); red = np.clip((S - .05) / .07, 0, 1) * np.clip((40 - hd) / 12, 0, 1); red = cv2.GaussianBlur(red, (0, 0), 1.2)[..., None]; bl = cv2.cvtColor(np.dstack([np.full_like(H, 209), np.clip(S * .80, 0, .72), np.clip(V * 1.06, 0, 1)]), cv2.COLOR_HSV2BGR); car = f * (1 - red) + bl * red
    os.makedirs('work/chev', exist_ok=True); A = np.maximum(al, g * .96); cv2.imwrite('work/chev/car.png', (np.dstack([car, A]) * 255).astype('uint8'))
    k = cv2.GaussianBlur(cv2.dilate(np.maximum(c, (g > .03).astype('uint8') * 255), np.ones((41, 41))), (0, 0), 9).astype('float32')[..., None] / 255; src = np.roll(f, -930, 1); bg = f * (1 - k) + src * k; cv2.imwrite('work/chev/bg.png', (bg * 255).astype('uint8'))
_c = {}
def load():
    if not _c: q = cv2.imread('work/chev/car.png', -1).astype('float32') / 255; _c.update(car=q[..., :3], a=q[..., 3:], bg=cv2.imread('work/chev/bg.png').astype('float32') / 255)
    return _c
def spin(car, ang):
    o = car.copy()
    for x, y, rx, ry in WH:
        R = 80; M = np.float32([[rx * .72 / R, 0, x - rx * .72], [0, ry * .72 / R, y - ry * .72]]); u = cv2.warpAffine(car, M, (2 * R, 2 * R), flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP); b = sum(cv2.warpAffine(u, cv2.getRotationMatrix2D((R, R), -(ang + j * 5), 1), (2 * R, 2 * R), borderMode=cv2.BORDER_REPLICATE) for j in range(9)) / 9; yy, xx = np.mgrid[0:2 * R, 0:2 * R]; m = np.clip((R - 4 - np.hypot(xx - R, yy - R)) / 6, 0, 1).astype('float32')
        I = cv2.invertAffineTransform(np.float32([[R / (rx * .72), 0, R - x * R / (rx * .72)], [0, R / (ry * .72), R - y * R / (ry * .72)]])); h, w = car.shape[:2]; bb = cv2.warpAffine(b, I, (w, h)); mm = cv2.warpAffine(m, I, (w, h))[..., None]; o = o * (1 - mm) + bb * mm
    return o
def frame(s, far=230, near=1000, x0=-150):  # the whole picture, s seconds in
    q = load(); h, w = q['bg'].shape[:2]; yy, xx = np.mgrid[0:h, 0:w].astype('float32'); v = far + (near - far) * np.clip((yy - 1150) / 420, 0, 1.5) - (far * .7) * np.clip((700 - yy) / 700, 0, 1); bg = cv2.remap(q['bg'], xx + v * s * .55 + x0, yy, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT_101)
    k = np.clip((yy - 1130) / 60, 0, 1)[..., None]; b2 = cv2.blur(bg, (61, 1)); b1 = cv2.blur(bg, (15, 1)); bg = b1 * (1 - k) + b2 * k; car = spin(q['car'], s * 900); dy = 1.6 * math.sin(s * 11) + 1.1 * math.sin(s * 17 + 1); M = np.float32([[1, 0, 5 * math.sin(s * 1.3)], [0, 1, dy]]); car = cv2.warpAffine(car, M, (w, h)); a = cv2.warpAffine(q['a'], M, (w, h))[..., None]; return bg * (1 - a) + car * a
if __name__ == '__main__': make(); cv2.imwrite('work/z.jpg', np.hstack([(np.clip(frame(s), 0, 1) * 255).astype('uint8')[200:1700, 1100:2400] for s in (0, 1.1, 2.2)])[::2, ::2])
