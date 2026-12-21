"""Linear EXR -> display: soft bloom, highlight shoulder, a touch of contrast, fine grain. Brand red survives untouched below the shoulder."""
import os
import cv2, numpy as np, OpenEXR

def load(p):
    """BGR, linear float32."""
    ch = OpenEXR.File(p).channels(); x = ch['RGB'] if 'RGB' in ch else ch['RGBA']
    return x.pixels[..., 2::-1].astype(np.float32)

def grade(x, f=0, bloom=.06, grain=.006, contrast=.0):
    h, w = x.shape[:2]; x = np.nan_to_num(np.maximum(x, 0), posinf=8)
    if bloom:
        s = cv2.resize(np.minimum(np.maximum(x - .97, 0), 4), (w // 4, h // 4), interpolation=cv2.INTER_AREA); b = cv2.GaussianBlur(s, (0, 0), w / 4 * .012) * .6 + cv2.GaussianBlur(s, (0, 0), w / 4 * .04) * .4; x = x + bloom * 4 * cv2.resize(b, (w, h), interpolation=cv2.INTER_LINEAR)
    k = .82; x = np.where(x > k, k + (1 - k) * (1 - np.exp(-(x - k) / (1 - k))), x)     # shoulder starts at .82 linear
    y = np.where(x <= .0031308, x * 12.92, 1.055 * np.power(np.maximum(x, 1e-6), 1 / 2.4) - .055)
    if contrast: y = y + contrast * (y - .5) * y * (1 - y) * 4
    if grain:
        n = np.random.default_rng(1000 + f).normal(0, 1, (h, w, 1)).astype(np.float32); y = y + grain * n * (1.15 - .75 * y.mean(-1, keepdims=True))
    return np.clip(y, 0, 1)

if __name__ == '__main__':   # contact sheet: grade.py out.png cols width f1.exr f2.exr ...
    import sys
    out, cols, wd = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]); ims = []
    for p in sys.argv[4:]:
        y = (grade(load(p), grain=0) * 255).astype(np.uint8); y = cv2.resize(y, (wd, int(wd * y.shape[0] / y.shape[1])), interpolation=cv2.INTER_AREA); cv2.putText(y, os.path.basename(p)[:4], (6, 16), 0, .45, (0, 160, 0), 1, cv2.LINE_AA); ims.append(y)
    while len(ims) % cols: ims.append(np.zeros_like(ims[0]))
    cv2.imwrite(out, np.vstack([np.hstack(ims[i:i + cols]) for i in range(0, len(ims), cols)]))
