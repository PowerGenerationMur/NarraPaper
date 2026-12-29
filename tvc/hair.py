"""The driver's hair in the roadster clip, as soft masks for every frame."""
import cv2, numpy as np, os, mediapipe as mp
from mediapipe.tasks.python import vision, BaseOptions
s = vision.ImageSegmenter.create_from_options(vision.ImageSegmenterOptions(base_options=BaseOptions('work/hair.tflite'), running_mode=vision.RunningMode.IMAGE, output_confidence_masks=True))
os.makedirs('work/hair', exist_ok=True); M = []
for i in range(400):
    a = cv2.imread(f'work/f/roadster/w/{i:04d}.jpg'); h, w = a.shape[:2]; b = a[:, int(w * .2):int(w * .2) + h]
    m = s.segment(mp.Image(image_format=mp.ImageFormat.SRGB, data=cv2.cvtColor(b, cv2.COLOR_BGR2RGB).copy())).confidence_masks[-1].numpy_view().squeeze(); f = np.zeros((h, w), 'float32'); f[:, int(w * .2):int(w * .2) + h] = m; M.append(cv2.resize(f, (960, int(960 * h / w))))
M = np.array(M)
for i in range(400): cv2.imwrite(f'work/hair/{i:04d}.png', (M[max(0, i - 1):i + 2].mean(0) * 255).astype('uint8'))
