"""cover.py <cover.exr> <out.jpg|png>   Lays the headline and logo bar over the rendered gang sheet."""
import sys, os
import numpy as np, cv2, skia
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from grade import load, grade
from overlay import tp, white_logo, fill, SMP, RED, BLACK
W, H = 2160, 3840
y = grade(load(sys.argv[1]), grain=0); up = y.shape[1] < W; y = cv2.resize(y, (W, H), interpolation=cv2.INTER_CUBIC).clip(0, 1) if up else y
s = skia.Surface(W, H); cv = s.getCanvas(); cv.clear(0); cv.scale(2, 2)
cv.drawPath(tp('12 SHIRTS.', 'anton-400', w=620, x=540, y=214), fill(BLACK))
cv.drawRect(skia.Rect(0, 1744, 1080, 1920), fill(RED)); im = white_logo('logo-full'); w = 560; h = w * im.height() / im.width(); cv.drawImageRect(im, skia.Rect(540 - w / 2, 1832 - h / 2, 540 + w / 2, 1832 + h / 2), SMP)
l = s.makeImageSnapshot().toarray(colorType=skia.kRGBA_8888_ColorType).astype(np.float32) / 255; a = l[..., 3:]
y = y * (1 - a) + l[..., 2::-1] * a; cv2.imwrite(sys.argv[2], (y.clip(0, 1) * 255 + .5).astype(np.uint8), [cv2.IMWRITE_JPEG_QUALITY, 95])
