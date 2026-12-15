"""The calmer front-end palette: orange -> muted sepia on dark umber.

recolour(rgb) maps each pixel by its brightness onto a sepia ramp (dark umber -> warm parchment),
keeps a little of the original colour, and lowers brightness so the engine's orange menu text
(fixed by the game, not by our files) stands out against the background instead of melting into it.
"""
import numpy as np

# brightness ramp stops: (input luminance 0..1, output RGB)
RAMP = [
    (0.00, (14, 11, 9)),
    (0.15, (34, 27, 21)),
    (0.35, (70, 57, 42)),
    (0.60, (118, 99, 74)),
    (0.85, (165, 144, 110)),
    (1.00, (196, 178, 140)),
]
KEEP = 0.12      # share of the original hue kept
GAIN = 0.80      # overall brightness after the ramp


def _ramp(l):
    xs = np.array([s[0] for s in RAMP])
    out = np.empty(l.shape + (3,), np.float32)
    for c in range(3):
        out[..., c] = np.interp(l, xs, [s[1][c] for s in RAMP])
    return out


def recolour(rgb, gain=GAIN, keep=KEEP):
    f = rgb.astype(np.float32)
    l = (0.30 * f[..., 0] + 0.59 * f[..., 1] + 0.11 * f[..., 2]) / 255.0
    l = np.clip(l * 1.15, 0, 1) ** 1.1           # orange art is mid-dark; spread it a little
    s = _ramp(l)
    o = (1 - keep) * s + keep * f
    return np.clip(o * gain, 0, 255).astype(np.uint8)
