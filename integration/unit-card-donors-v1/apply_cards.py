"""Apply or roll back a unit-card donor PLAN.json against a mod folder.

  plan      check every row: target absent, donor present with the planned hash
  apply     copy donor -> target for every row (all rows must pass the check
            first); write RECEIPT.json next to the plan (refuses if one exists)
  rollback  delete every target listed in RECEIPT.json whose bytes still match
            the receipt; refuses the whole rollback if any target differs

Refuses to run apply or rollback while medieval2.exe / kingdoms.exe is running.
Only creates files in empty slots; never overwrites or deletes anything else.
"""
import argparse, hashlib, json, os, shutil, subprocess, sys


def sha(p):
    return hashlib.sha256(open(p, 'rb').read()).hexdigest()


def game_running():
    if os.name != 'nt':
        return False
    out = subprocess.run(['tasklist'], capture_output=True, text=True).stdout.lower()
    return any(x in out for x in ('medieval2.exe', 'kingdoms.exe', 'm2ex'))


def check(D, rows):
    bad = []
    for r in rows:
        t = os.path.join(D, r['target']); s = os.path.join(D, r['donor'])
        if os.path.exists(t):
            bad.append(('target_exists', r['target']))
        elif not os.path.exists(s) or sha(s) != r['sha256']:
            bad.append(('donor_changed', r['donor']))
    return bad


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('mode', choices=('plan', 'apply', 'rollback'))
    ap.add_argument('--mod', required=True)
    ap.add_argument('--plan', required=True)
    a = ap.parse_args(argv)
    D = os.path.join(a.mod, 'data')
    plan = json.load(open(a.plan, encoding='utf-8'))
    receipt_path = os.path.join(os.path.dirname(os.path.abspath(a.plan)), 'RECEIPT.json')
    if a.mode != 'plan' and game_running():
        raise SystemExit('game is running; close it first')
    if a.mode == 'plan':
        bad = check(D, plan['rows'])
        print(json.dumps({'rows': len(plan['rows']), 'problems': bad[:20], 'problem_count': len(bad)}, indent=1))
        return 1 if bad else 0
    if a.mode == 'apply':
        if os.path.exists(receipt_path):
            raise SystemExit('receipt exists; roll back or move it aside first')
        bad = check(D, plan['rows'])
        if bad:
            raise SystemExit('refused: %d problems, first %r' % (len(bad), bad[0]))
        done = []
        with open(receipt_path, 'x', encoding='utf-8') as rf:
            for r in plan['rows']:
                t = os.path.join(D, r['target'])
                os.makedirs(os.path.dirname(t), exist_ok=True)
                with open(os.path.join(D, r['donor']), 'rb') as src, open(t, 'xb') as dst:
                    shutil.copyfileobj(src, dst)
                if sha(t) != r['sha256']:
                    raise SystemExit('copy mismatch at %s' % r['target'])
                done.append({'target': r['target'], 'sha256': r['sha256']})
            json.dump({'mod': a.mod, 'created': done}, rf, indent=1)
        print('applied %d files; receipt %s' % (len(done), receipt_path))
        return 0
    rec = json.load(open(receipt_path, encoding='utf-8'))
    bad = [c['target'] for c in rec['created']
           if not os.path.exists(os.path.join(D, c['target'])) or sha(os.path.join(D, c['target'])) != c['sha256']]
    if bad:
        raise SystemExit('refused: %d targets changed or missing, first %s' % (len(bad), bad[0]))
    for c in rec['created']:
        os.remove(os.path.join(D, c['target']))
    os.replace(receipt_path, receipt_path + '.rolled-back')
    print('removed %d files' % len(rec['created']))
    return 0


if __name__ == '__main__':
    sys.exit(main())
