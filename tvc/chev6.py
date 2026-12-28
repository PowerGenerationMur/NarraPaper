"""The old car, as the photographer took it (Stock 220831085): the picture itself, nothing drawn in it. Only its red paint becomes the blue of the car we see from inside, and the camera comes nearer.
python3 chev6.py : makes work/chev/{real,back,mask}.png"""
import cv2, numpy as np, os
def make():
    a = cv2.imread('work/clips/220831085.jpg').astype('float32') / 255; h, w = a.shape[:2]; m = cv2.imread('work/chev/car.png', -1)[..., 3]; body = cv2.imread('work/chev/car.png', -1)
    L = cv2.cvtColor(a, cv2.COLOR_BGR2LAB); l, u, v = L[..., 0], L[..., 1], L[..., 2]; C = np.hypot(u, v); hue = np.degrees(np.arctan2(v, u)); near = np.zeros((h, w), 'uint8'); near[870:1250, 1285:2210] = 1
    k = np.clip((C - 5) / 9, 0, 1) * np.clip((62 - np.abs(hue - 8)) / 22, 0, 1) * cv2.GaussianBlur((cv2.dilate((m > 200).astype('uint8'), np.ones((5, 5))) * near).astype('float32'), (0, 0), 1.2); k = cv2.GaussianBlur(k, (0, 0), 1.0)
    o = L.copy(); c = np.minimum(C, 60) * .72; o[..., 0] = l * 1.02 + 2.0 * k; o[..., 1] = u * (1 - k) + k * (-.10 * c); o[..., 2] = v * (1 - k) + k * (-.98 * c); r = cv2.cvtColor(o, cv2.COLOR_LAB2BGR); cv2.imwrite('work/chev/real.png', (np.clip(r, 0, 1) * 255).astype('uint8')); return r
if __name__ == '__main__': r = make(); cv2.imwrite('work/z.jpg', np.hstack([(np.clip(r, 0, 1) * 255).astype('uint8')[820:1290, 1230:2260]]))
