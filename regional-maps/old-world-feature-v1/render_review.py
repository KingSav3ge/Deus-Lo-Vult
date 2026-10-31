"""Render data-derived before/after feature previews; no game/editor execution."""
import argparse
import importlib.util
import json
from pathlib import Path
import sys

import matplotlib
matplotlib.use('Agg')
from matplotlib.colors import LinearSegmentedColormap
import matplotlib.pyplot as plt
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
spec = importlib.util.spec_from_file_location('feature_preview_candidate', HERE/'candidate.py')
f = importlib.util.module_from_spec(spec)
spec.loader.exec_module(f)


def render(source, parent, specpath, candidate, output):
    r = f.recipe(source, parent, specpath)
    manifest = json.loads((candidate/'CANDIDATE.json').read_text())
    if (manifest['parent_candidate_manifest_sha256'] != f.c.sha(parent/'CANDIDATE.json')
            or f.c.sha(candidate/f.BASE/f.FEATURE) != manifest['maps'][f.FEATURE]['after_sha256']):
        raise ValueError('Candidate identity differs from named parent/result')
    x1, y1, x2, y2 = r['box']
    hgt = np.memmap(parent/f.BASE/'map_heights.hgt', mode='r', dtype='<f4', offset=8,
                    shape=(4081, 8161))[::-1]
    surface = hgt[2*y1:2*y2+1, 2*x1:2*x2+1]
    colours = LinearSegmentedColormap.from_list('native_land',
        ['#6d9d59', '#b8bd77', '#d5b680', '#9c775c', '#eeece6'])
    figures = []
    before_title = ('Before: exact terrain candidate 06' if r['spec']['index'] == 1
                    else 'Before: exact feature parent '+r['parent_manifest']['id'])
    after_title = r['spec'].get('preview_title', 'After: F01 geometry-only overlay')
    for title, path in [(before_title, r['old_path']), (after_title, r['new_path'])]:
        has_secondary = bool(r.get('secondary_references'))
        fig, ax = plt.subplots(figsize=(10.5, 7) if has_secondary else (9, 5.2), layout='constrained')
        ax.set_facecolor('#d7e5ee')
        picture = ax.imshow(np.ma.masked_where(surface <= 0, surface), origin='upper',
            extent=[x1-.75, x2-.25, y2-.25, y1-.75], interpolation='nearest',
            cmap=colours, vmin=0, vmax=4000)
        reference = r['fixed']/r['spec']['reference_fixed_units_per_regional_tile']
        lines = [reference] if reference.ndim == 2 else reference
        for index, line in enumerate(lines):
            ax.plot(line[:, 0], line[:, 1], color='#172a40', ls='--', lw=1,
                    label=r['spec'].get('source_label', 'Pinned NE 1:10 million reference') if index == 0 else None)
        for secondary in r.get('secondary_references', []):
            secondary = secondary/r['spec']['reference_fixed_units_per_regional_tile']
            secondary_lines = [secondary] if secondary.ndim == 2 else secondary
            for index, line in enumerate(secondary_lines):
                ax.plot(line[:, 0], line[:, 1], color='#8e3f2f', ls=':', lw=1.3,
                        label='Pinned original NE 1:10 million reference' if index == 0 else None)
        points = np.asarray(path)
        ax.plot(points[:, 0], points[:, 1], 'o-', color='#164bb0', lw=2, ms=3,
                label='Native feature-pixel centres')
        # All nonblue markers are unchanged, so use the exact parent layer.
        features = r['before'][y1:y2, x1:x2]
        for colour, marker, label, face in [([255, 255, 255], '*', 'Fixed game source anchor', 'white'),
                                            ([0, 255, 255], 's', 'Fixed generic ford pixels', '#21d9e9')]:
            yy, xx = np.where(np.all(features == colour, axis=2))
            ax.scatter(xx+x1, yy+y1, marker=marker, s=65, c=face,
                       edgecolors='#172a40', linewidths=.6, zorder=5, label=label)
        regions = r['regions'][y1:y2, x1:x2]
        for colour, marker, label, face in [([0, 0, 0], 'o', 'Unchanged town carrier', '#202020'),
                                            ([255, 255, 255], 'D', 'Unchanged port carrier', 'white')]:
            yy, xx = np.where(np.all(regions == colour, axis=2))
            ax.scatter(xx+x1, yy+y1, marker=marker, s=28, c=face, edgecolors='#202020',
                       linewidths=.7, zorder=6, label=label)
        ax.set(xlim=(x1-.5, x2-.5), ylim=(y2-.5, y1-.5), xlabel='Current region image x',
               ylabel='Current region image y', title=title)
        ax.set_aspect('equal')
        if has_secondary:
            ax.legend(fontsize=7, loc='upper center', bbox_to_anchor=(.5, -.12), ncol=2)
        else:
            ax.legend(fontsize=7, loc='lower left')
        fig.colorbar(picture, ax=ax, shrink=.8, label='Unchanged native terrain height (m)')
        credit = ' '.join(r['spec'].get('source_attributions', []))
        fig.supxlabel((credit+' | ' if credit else '')+'Source-derived preview, not a game screenshot. Heights, coast, town/port carriers and nonblue features stay exact.\n'
                      'Regional-centre sampling is not verified river flow. Chur access and river rendering remain native-review holds.', fontsize=8)
        figures.append(fig)
    output.mkdir(parents=True, exist_ok=True)
    prior = output/'preview-receipt.json'
    if prior.exists() and json.loads(prior.read_text()).get('candidate_id') != manifest['id']:
        raise ValueError('Preview output belongs to another candidate; use a separate evidence directory')
    files = []
    for name, fig in zip(('upper-rhone-before.png', 'upper-rhone-after.png'), figures):
        path = output/name; fig.savefig(path, dpi=160); plt.close(fig); files.append(path)
    from PIL import Image
    with Image.open(files[0]) as before, Image.open(files[1]) as after:
        combined = Image.new('RGB', (before.width, before.height+after.height), '#ffffff')
        combined.paste(before, (0, 0)); combined.paste(after, (0, before.height))
        path = output/'upper-rhone-before-after.png'; combined.save(path); files.append(path)
    result = {'status': 'PASS', 'candidate_id': manifest['id'],
        'candidate_manifest_sha256': f.c.sha(candidate/'CANDIDATE.json'),
        'parent_candidate_manifest_sha256': f.c.sha(parent/'CANDIDATE.json'),
        'files': {p.name: {'bytes': p.stat().st_size, 'sha256': f.c.sha(p)} for p in files},
        'native_files_modified': False, 'native_runtime_tested': False}
    f.c.dump(output/'preview-receipt.json', result)
    return result


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--source', type=Path, default=f.ROOT); p.add_argument('--parent', type=Path, required=True)
    p.add_argument('--spec', type=Path, default=HERE/'inputs/sources.json')
    p.add_argument('--candidate', type=Path, required=True); p.add_argument('--output', type=Path)
    args = p.parse_args()
    specpath = args.spec.resolve(); output = args.output.resolve() if args.output else specpath.parent.parent/'evidence'
    print(json.dumps(render(args.source.resolve(), args.parent.resolve(), specpath,
                            args.candidate.resolve(), output), indent=2))


if __name__ == '__main__':
    main()
