"""The sea cloth under the renders and the site: blue with white streaks, like the one at the playtests. Tiles both ways.

  python scripts/site/sea_mat.py OUT.png [width height] [--calm]     --calm leaves the white out, so text can sit on it
"""
import sys
import numpy as np
from PIL import Image

args = [a for a in sys.argv[1:] if a != '--calm']; calm = '--calm' in sys.argv
w, h = (int(v) for v in args[1:3]) if len(args) > 2 else (2048, 1536)
rng = np.random.default_rng(7)
fx, fy = np.meshgrid(np.fft.fftfreq(w) * w, np.fft.fftfreq(h) * h)


def noise(sx, sy, p):
    """Smooth noise that wraps, stretched sx by sy."""
    k = np.sqrt((fx * sx) ** 2 + (fy * sy) ** 2); k[0, 0] = 1
    f = np.fft.fft2(rng.standard_normal((h, w))) * k ** -p * (k > 1); f[0, 0] = 0
    n = np.fft.ifft2(f).real; return n / n.std()


y = np.linspace(0, 1, h, endpoint=False)[:, None]
bend = noise(2, 1, 2.6)
v = np.sin(2 * np.pi * (5 * y + .22 * bend)) + .55 * noise(2.6, .55, 1.9)            # long streaks across the cloth
fine = noise(3, .5, 1.25)
stops = np.array([[-2.6, 24, 52, 98], [-1.0, 38, 82, 138], [.1, 58, 112, 168], [.9, 104, 152, 196], [1.45, 196, 214, 228], [2.0, 240, 243, 243], [3, 250, 250, 248]])
t = v + .3 * fine
if calm:                                                                             # flat pools of four blues, like marbled paint
    stops = np.array([[-9, 24, 55, 98], [-.75, 24, 55, 98], [-.68, 29, 65, 110], [.35, 31, 68, 114], [.42, 36, 77, 126], [1.2, 38, 80, 130], [1.26, 50, 95, 146], [1.5, 47, 91, 142], [1.56, 38, 80, 130], [9, 36, 77, 126]])
    t = v + .1 * noise(2.5, .7, 1.9)
rgb = np.stack([np.interp(t, stops[:, 0], stops[:, i]) for i in (1, 2, 3)], -1)
Image.fromarray(rgb.clip(0, 255).astype('uint8')).save(args[0])
