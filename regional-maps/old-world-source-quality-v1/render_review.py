"""Render native before/after heights and the unchanged flagged raw source."""
import argparse
import json
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
import numpy as np

import candidate as q


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, default=q.ROOT)
    parser.add_argument('--parent', type=Path, required=True)
    parser.add_argument('--candidate', type=Path, required=True)
    args = parser.parse_args()
    parent, candidate = args.parent.resolve(), args.candidate.resolve()
    r = q.recipe(args.source.resolve(), parent)
    manifest = json.loads((candidate/'CANDIDATE.json').read_text())
    if (q.c.sha(candidate/q.BASE/'map_heights.tga') != manifest['maps']['map_heights.tga']['after_sha256']
            or q.c.sha(parent/'CANDIDATE.json') != manifest['parent_candidate_manifest_sha256']):
        raise ValueError('Wrong exact before/after identity')
    x1, y1, x2, y2 = [6258, 1208, 6299, 1249]
    colour = LinearSegmentedColormap.from_list('native_land', ['#6d9d59', '#b8bd77', '#d5b680', '#9c775c', '#eeece6'])
    fig, axes = plt.subplots(1, 3, figsize=(15, 5.2), layout='constrained')
    native_images = []
    for ax, root, label in zip(axes[:2], [parent, candidate], ['Before: exact C06', 'After: C07 baseline fallback']):
        heights = np.memmap(root/q.BASE/'map_heights.hgt', mode='r', dtype='<f4', offset=8, shape=(4081, 8161))[::-1]
        image = ax.imshow(heights[y1:y2, x1:x2], origin='upper', extent=[x1-.5, x2-.5, y2-.5, y1-.5],
                          interpolation='nearest', cmap=colour, vmin=0, vmax=2000)
        native_images.append(image)
        ax.scatter([6278], [1228], s=80, facecolor='none', edgecolor='#b20d25', linewidth=1.5)
        ax.set(title=label, xlabel='Physical node x', ylabel='Physical node image y')
        ax.text(.03, .03, f'Flagged node: {heights[1228,6278]:.2f} m', transform=ax.transAxes,
                bbox={'facecolor': 'white', 'alpha': .85, 'edgecolor': 'none'})
    fig.colorbar(native_images[0], ax=list(axes[:2]), shrink=.72, label='Native height (m), identical colour scale')
    raw = np.asarray(r['review']['raw_source_evidence']['raw_three_by_three_metres'])
    picture = axes[2].imshow(raw, interpolation='nearest', cmap=colour, vmin=200, vmax=4000)
    for yy, xx in np.ndindex(raw.shape):
        axes[2].text(xx, yy, f'{raw[yy,xx]:.0f}', ha='center', va='center', color='#172a40', fontsize=12)
    axes[2].set(title='Unchanged zoom-7 raw source (3×3)', xlabel='Source tile pixel x', ylabel='Source tile pixel y',
                xticks=[0, 1, 2], xticklabels=[213, 214, 215], yticks=[0, 1, 2], yticklabels=[88, 89, 90])
    fig.colorbar(picture, ax=axes[2], shrink=.72, label='Raw reference height (m)')
    fig.supxlabel('One physical height node restored to exact qualified published bytes. Every roughness/feature/coast/marker value stays exact.\n'
                  'Data-derived review, not a game screenshot. Chur access and river rendering remain unrun native holds. Raw source processing cause is unestablished.', fontsize=9)
    output = q.HERE/'evidence/carpathian-source-withhold-before-after.png'
    fig.savefig(output, dpi=160); plt.close(fig)
    receipt = {'status': 'PASS', 'candidate_manifest_sha256': q.c.sha(candidate/'CANDIDATE.json'),
        'parent_manifest_sha256': q.c.sha(parent/'CANDIDATE.json'), 'files': {output.name: {'bytes': output.stat().st_size, 'sha256': q.c.sha(output)}},
        'native_files_modified': False, 'native_runtime_tested': False}
    q.c.dump(output.with_suffix('.png.receipt.json'), receipt)
    print(json.dumps(receipt, indent=2))
