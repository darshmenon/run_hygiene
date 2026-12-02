"""Command line: python3 -m run_hygiene {lock,verify,probe-check} ..."""
from __future__ import annotations

import argparse
import csv
import json
import re
import sys

from .ledger import lock, verify
from .probe import align, frozen_windows, plot_probe


def _read_series(path, cols):
    """CSV (header row) or JSONL (one object per line). Returns t and an (N,len(cols)) list of rows."""
    rows = []
    if path.endswith('.jsonl'):
        for line in open(path):
            if line.strip():
                rows.append(json.loads(line))
    else:
        rows = list(csv.DictReader(open(path)))
    t = [float(r['t']) for r in rows]
    v = [[float(r[c]) for c in cols] for r in rows]
    return t, v


def parse_probe_log(path):
    """probe.log lines '[ 100s] ... map_base=(1.72,-0.53) ...' -> (t, [[x,y]]); lines with MISSING are skipped."""
    t, v = [], []
    for line in open(path):
        m = re.match(r'\[\s*(\d+)s\].*map_base=\(([-\d.]+),([-\d.]+)\)', line)
        if m:
            t.append(float(m.group(1)))
            v.append([float(m.group(2)), float(m.group(3))])
    return t, v


def main(argv=None):
    ap = argparse.ArgumentParser(prog='run_hygiene', description=__doc__)
    sub = ap.add_subparsers(dest='cmd', required=True)
    p = sub.add_parser('lock', help='store the hash + copy of a pass-rule file before the run')
    p.add_argument('rule')
    p = sub.add_parser('verify', help='after the run: exit 0 only if the rule is unchanged and was locked before the run')
    p.add_argument('rule')
    p.add_argument('--run-start', type=float, default=None, help='unix time the run started')
    p.add_argument('--results', nargs='*', default=[], help='result files; earliest mtime counts as the run start')
    p = sub.add_parser('probe-check', help='flag a measured signal that is flat while the reference moves')
    p.add_argument('measured', help='CSV/JSONL with columns t,<cols> or a probe.log with map_base=(x,y)')
    p.add_argument('reference', help='CSV/JSONL with columns t,<cols>')
    p.add_argument('--cols', nargs='+', default=['x', 'y'])
    p.add_argument('--flat-tol', type=float, default=0.01)
    p.add_argument('--ref-move', type=float, default=0.5)
    p.add_argument('--min-s', type=float, default=30.0)
    p.add_argument('--plot', metavar='PNG', help='also draw measured vs reference with frozen stretches shaded (needs matplotlib)')
    a = ap.parse_args(argv)
    if a.cmd == 'lock':
        e = lock(a.rule)
        print(f"locked {a.rule} sha256 {e['sha256'][:12]} git {str(e['git_head'])[:10]}")
        return 0
    if a.cmd == 'verify':
        ok, msgs = verify(a.rule, a.run_start, a.results)
        print('\n'.join(msgs) if msgs else 'rule unchanged and locked before the run')
        print('OK' if ok else 'FAIL')
        return 0 if ok else 1
    tm, vm = parse_probe_log(a.measured) if a.measured.endswith('.log') else _read_series(a.measured, a.cols)
    tr, vr = _read_series(a.reference, a.cols)
    t, m, r = align(tm, vm, tr, vr)
    hits = frozen_windows(t, m, r, a.flat_tol, a.ref_move, a.min_s)
    print(f'{len(t)} aligned samples, {t[0]:.0f}-{t[-1]:.0f} s' if len(t) else 'no overlap between measured and reference times')
    for s, e, mv in hits:
        print(f'FROZEN {s:.0f}-{e:.0f} s: measured flat (< {a.flat_tol}) while reference moved {mv:.2f}')
    if a.plot and len(t):
        plot_probe(t, m, r, hits, a.plot)
    print('PROBE FROZEN' if hits else 'no frozen probe found')
    return 1 if hits else 0


if __name__ == '__main__':
    sys.exit(main())
