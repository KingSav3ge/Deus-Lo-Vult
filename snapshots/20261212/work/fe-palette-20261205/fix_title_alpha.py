"""Restore fe_texture1's alpha channel (lost in the 12-04 ASCENDANCE rebrand: every pixel opaque, so the
title shows on a solid orange box and the icons on orange squares).

Alpha comes from DLV 6.0's fe_texture1 (same layout). Where the rebrand changed the pixels, alpha is
worked out from the colour: DLV's transparent fill is flat orange (216,130,25), so a pixel near it is
transparent and one far from it is opaque, with a soft edge between.
usage: fix_title_alpha.py <live fe_texture1> <DLV 6.0 fe_texture1> <out>
"""
import sys
import numpy as np
import tga

FILL = np.array([216, 130, 25], np.float32)


def fixed(live_path, dlv_path):
    L, _ = tga.read(live_path)
    O, _ = tga.read(dlv_path)
    assert L.shape == O.shape
    out = L.copy()
    out[..., 3] = O[..., 3]
    changed = np.abs(L[..., :3].astype(int) - O[..., :3]).sum(2) > 0
    d = np.sqrt(((L[..., :3].astype(np.float32) - FILL) ** 2).sum(2))
    a = np.clip((d - 18) / (70 - 18), 0, 1) * 255
    out[..., 3][changed] = a[changed].astype(np.uint8)
    return out, int(changed.sum())


if __name__ == '__main__':
    out, n = fixed(sys.argv[1], sys.argv[2])
    tga.write(sys.argv[3], out)
    print('alpha restored; %d rebranded pixels given colour-keyed alpha' % n)
