"""DLVA full map relief pass (Claude, 2026-12-01).

Restores real terrain detail to the installed signed height map while keeping
everything the campaign depends on. For each land height node:

    new = blur(installed) + (reference - blur(reference))

so the installed broad shape stays and the reference (Terrarium z6, sampled on
the installed frame by build_reference.py) supplies the local ridges and valleys
the installed surface lacks.

Protections, in order:
  * sea nodes are never changed; land nodes stay land (>= LAND_MIN);
  * a shoreline collar (COAST nodes) keeps installed heights, so coasts and ports
    are untouched; settlements and ports keep installed heights within SETTLE
    nodes, feathered out to SETTLE_FEATHER;
  * where the broad shapes disagree by more than MISMATCH metres (ice sheets,
    reference gaps) installed heights are kept;
  * river, crossing and other feature tiles never rise above installed;
  * slope cap: no node may become steeper than the steepest installed node within
    CAP_RADIUS nodes (floor SLOPE_CAP), so no new steep ground appears away from
    existing steep ground; violations shrink the added detail
    locally until none remain.

Passes follow the requested order: East (centre column to east edge), West,
North (centre row to north edge), South. East/West apply the relief transfer;
North/South sweep the protections band by band. Pass borders are blended with
a linear feather of BLEND nodes either side of the centre lines. Each pass
reports per-band changes.

Reads the installed mod read-only; writes map_heights.hgt (same header and
float32 SW-ordered layout), REPORT.json and previews into --output-new.
"""
import argparse, hashlib, json, os, sys
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
W, H = 6801, 3081
BLUR = 6            # nodes (~18 km): scale separating broad shape from detail
COAST = 3
SETTLE, SETTLE_FEATHER = 6, 14
MISMATCH = 600.0
LAND_MIN = 1.0
SLOPE_CAP = 60.0    # m per node floor; installed land p50 ~19, p90 ~95
CAP_RADIUS = 3      # cap = max(steepest installed slope within this many nodes, SLOPE_CAP)
BLEND = 48
BAND = 400          # nodes per reporting band


def sha(b):
    return hashlib.sha256(b).hexdigest()


def box(a, r):
    c = np.cumsum(np.cumsum(np.pad(a.astype(np.float64), ((r + 1, r), (r + 1, r)), mode='edge'), 0), 1)
    k = 2 * r + 1
    return ((c[k:, k:] - c[:-k, k:] - c[k:, :-k] + c[:-k, :-k]) / (k * k)).astype(np.float32)


def dilate(m, r):
    out = m.copy()
    for _ in range(r):
        o = out.copy()
        o[1:] |= out[:-1]; o[:-1] |= out[1:]; o[:, 1:] |= out[:, :-1]; o[:, :-1] |= out[:, 1:]
        out = o
    return out


def dist_from(mask, rmax):
    """Approximate chessboard distance (nodes) from mask, capped at rmax."""
    d = np.full(mask.shape, rmax, np.float32)
    cur = mask.copy(); d[cur] = 0
    for k in range(1, rmax):
        nxt = dilate(cur, 1)
        d[nxt & ~cur] = k
        cur = nxt
    return d


def slope(a):
    gy, gx = np.gradient(a)
    return np.hypot(gx, gy)


def tga(path, w, h):
    b = open(path, 'rb').read()
    if b[2] != 2 or tuple(np.frombuffer(b[12:16], '<u2')) != (w, h):
        raise SystemExit('unexpected TGA ' + path)
    return np.frombuffer(b, np.uint8, offset=18, count=w * h * 3).reshape(h, w, 3)


def up2(m):
    """Logical (1540x3400) mask -> raw node grid (3081x6801): node (j,i) covers tiles around (j/2, i/2)."""
    big = np.repeat(np.repeat(m, 2, 0), 2, 1)
    out = np.zeros((H, W), bool)
    out[:big.shape[0], :big.shape[1]] = big
    out[-1, :] |= out[-2, :]; out[:, -1] |= out[:, -2]
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('--mod', required=True)
    ap.add_argument('--output-new', required=True)
    a = ap.parse_args(argv)
    base = os.path.join(a.mod, 'data', 'world', 'maps', 'base')
    raw = open(os.path.join(base, 'map_heights.hgt'), 'rb').read()
    hdr = raw[:8]
    if tuple(np.frombuffer(hdr, '<u4')) != (W, H) or len(raw) != 8 + 4 * W * H:
        raise SystemExit('unexpected HGT layout')
    h0 = np.frombuffer(raw, '<f4', offset=8).reshape(H, W).copy()
    ref = np.load(os.path.join(ROOT, 'reference', 'ref_z6.npy')).astype(np.float32)
    regions = tga(os.path.join(base, 'map_regions.tga'), 3400, 1540)
    feats = tga(os.path.join(base, 'map_features.tga'), 3400, 1540)

    land = h0 > 0
    sea = ~land
    coast = dilate(sea, COAST) & land
    marker = (regions == 0).all(-1) | (regions == 255).all(-1)
    settle_d = dist_from(up2(marker), SETTLE_FEATHER + 1)
    settle_w = np.clip((settle_d - SETTLE) / (SETTLE_FEATHER - SETTLE), 0, 1)
    feature = dilate(up2(feats.any(-1)), 1)

    lo_h, lo_r = box(h0, BLUR), box(ref, BLUR)
    detail = ref - lo_r
    mismatch = np.abs(lo_h - lo_r) > MISMATCH
    s0 = slope(h0)
    loc = s0.copy()
    for _ in range(CAP_RADIUS):
        o = loc.copy(); o[1:] = np.maximum(o[1:], loc[:-1]); o[:-1] = np.maximum(o[:-1], loc[1:])
        o[:, 1:] = np.maximum(o[:, 1:], loc[:, :-1]); o[:, :-1] = np.maximum(o[:, :-1], loc[:, 1:]); loc = o
    cap = np.maximum(loc, SLOPE_CAP)

    # pass weights: E/W split at centre column, feathered
    cx, cy = W // 2, H // 2
    xs = np.arange(W, dtype=np.float32)
    w_east = np.clip((xs - (cx - BLEND)) / (2 * BLEND), 0, 1)[None, :].repeat(H, 0)
    w_west = 1 - w_east

    alpha = np.where(land & ~coast & ~mismatch, settle_w, 0).astype(np.float32)
    report = {'passes': {}, 'constants': dict(BLUR=BLUR, COAST=COAST, SETTLE=SETTLE, SETTLE_FEATHER=SETTLE_FEATHER,
                                               MISMATCH=MISMATCH, SLOPE_CAP=SLOPE_CAP, CAP_RADIUS=CAP_RADIUS, BLEND=BLEND, BAND=BAND)}

    def build(alpha_):
        cand = np.where(land, lo_h + alpha_ * detail + (1 - alpha_) * (h0 - lo_h), h0)
        cand = np.where(feature & land, np.minimum(cand, h0), cand)
        cand = np.where(land, np.maximum(cand, np.minimum(h0, LAND_MIN)), h0)
        return cand.astype(np.float32)

    # East and West passes: relief transfer, each over its half, blended at the seam
    new = h0.copy()
    for name, wpass, sl in (('east', w_east, np.s_[:, cx:]), ('west', w_west, np.s_[:, :cx])):
        part = build(alpha)
        new = new + wpass * (part - h0)
        report['passes'][name] = {'half_nodes_changed': int((np.abs(part - h0)[sl] > 0.5).sum())}
    new = new.astype(np.float32)

    # North and South passes: enforce protections band by band outward from the centre row
    def enforce(rows, name):
        nonlocal new, alpha
        bands = []
        for b0 in rows:
            b1 = min(b0 + BAND, H) if name == 'north' else b0
            r0, r1 = (b0, b1) if name == 'north' else (max(b0 - BAND, 0), b0)
            fixed = 0
            for _ in range(12):
                lo, hi = max(r0 - 2, 0), min(r1 + 2, H)
                s = slope(new[lo:hi]); viol = (s > cap[lo:hi] + 1e-3) & land[lo:hi]
                if not viol.any():
                    break
                vz = dilate(viol, 2)
                alpha[lo:hi][vz] *= 0.5
                alpha[lo:hi][vz & (alpha[lo:hi] < 0.05)] = 0
                part = build(alpha)
                new[lo:hi] = part[lo:hi]
                fixed += int(viol.sum())
            s = slope(new[r0:r1]); remaining = int(((s > cap[r0:r1] + 1e-3) & land[r0:r1]).sum())
            d = np.abs(new[r0:r1] - h0[r0:r1])
            bands.append({'rows': [int(r0), int(r1)], 'slope_violations_fixed': fixed, 'remaining': remaining,
                          'nodes_changed': int((d > 0.5).sum()), 'mean_abs_change_m': float(d[land[r0:r1]].mean()) if land[r0:r1].any() else 0.0,
                          'max_abs_change_m': float(d.max())})
        report['passes'][name] = {'bands': bands}
    enforce(list(range(cy, H, BAND)), 'north')
    enforce(list(range(cy, 0, -BAND)), 'south')

    # final guarantees
    new = np.where(sea, h0, new)
    new = np.where(land, np.maximum(new, np.minimum(h0, LAND_MIN)), new)
    new = np.where(coast, h0, new)
    s1 = slope(new)
    final_viol = int(((s1 > cap + 1e-3) & land).sum())
    for k in range(8):
        if not final_viol:
            break
        # last resort: revert offending neighbourhoods to installed, widening each round
        vz = dilate((s1 > cap + 1e-3) & land, 2 + k)
        new = np.where(vz, h0, new)
        s1 = slope(new); final_viol = int(((s1 > cap + 1e-3) & land).sum())
    report['final'] = {
        'sea_changed': int((new[sea] != h0[sea]).sum()),
        'land_became_sea': int((new[land] <= 0).sum()),
        'settlement_core_changed': int((np.abs(new - h0)[settle_d <= SETTLE] > 0.01).sum()),
        'coast_collar_changed': int((np.abs(new - h0)[coast] > 0.01).sum()),
        'feature_raised': int(((new > h0 + 0.01) & feature).sum()),
        'slope_violations': final_viol,
        'land_nodes_changed': int((np.abs(new - h0)[land] > 0.5).sum()),
        'land_nodes': int(land.sum()),
        'mean_abs_change_land_m': float(np.abs(new - h0)[land].mean()),
        'high_pass_std_land': {'installed': float((h0 - lo_h)[land].std()), 'new': float((new - box(new, BLUR))[land].std()),
                               'reference': float(detail[land].std())},
        'corr_with_reference_land': {'installed': float(np.corrcoef(h0[land & (ref > 0)], ref[land & (ref > 0)])[0, 1]),
                                     'new': float(np.corrcoef(new[land & (ref > 0)], ref[land & (ref > 0)])[0, 1])},
    }
    os.makedirs(a.output_new)
    out = hdr + new.astype('<f4').tobytes()
    open(os.path.join(a.output_new, 'map_heights.hgt'), 'xb').write(out)
    report['files'] = {'map_heights.hgt': {'before_sha256': sha(raw), 'after_sha256': sha(out), 'bytes': len(out)}}
    json.dump(report, open(os.path.join(a.output_new, 'REPORT.json'), 'x'), indent=1)
    print(json.dumps(report['final'], indent=1))


if __name__ == '__main__':
    sys.exit(main())
