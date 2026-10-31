"""Refresh the source inventory; archive creation is retired for this workflow."""
import argparse
import json
from pathlib import Path
from verify_current import ROOT, REPORT, RETAINED_REVIEW_ARCHIVES, inventory


def write_text(path, text):
    ending = '\r\n' if path.exists() and b'\r\n' in path.read_bytes() else '\n'
    path.write_text(text, encoding='utf-8', newline=ending)


def refresh_inventory(root):
    build = json.loads((root/'CURRENT-BUILD.json').read_text(encoding='utf-8'))
    excludes = ['PACKAGE-CONTENTS.json', REPORT, '.git', 'downloads', '__pycache__', '.venv']
    if build.get('source_distribution', {}).get('kind') == 'hydrated_git_checkout':
        excludes.extend(sorted(RETAINED_REVIEW_ARCHIVES))
    write_text(root/'PACKAGE-CONTENTS.json', json.dumps({
        'checkpoint': build['checkpoint'], 'status': build['status'],
        'counts': build['counts'], 'frame': build['frame'], 'files': inventory(root),
        'inventory_excludes': excludes,
        'policy': 'Required hydrated source bytes; self/current report excluded to avoid cycles. '
                  'Completed archives remain historical and are not a source delivery requirement.'
    }, indent=2)+'\n')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=ROOT)
    parser.add_argument('--inventory-only', action='store_true')
    args = parser.parse_args()
    if not args.inventory_only:
        parser.error('Archive creation is retired. Use --inventory-only to refresh the hydrated source inventory.')
    refresh_inventory(args.root.resolve())


if __name__ == '__main__':
    main()
