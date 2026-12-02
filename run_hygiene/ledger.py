"""rule_ledger core: lock a pass-rule file before a run, verify afterwards that it was not changed.

The ledger (.ledger.json next to the rule file) is an append-only list. Each entry keeps the sha256, the lock time,
the git HEAD of the working directory (if any) AND a full copy of the file text: stored hashes alone break when git
history is rewritten, and a copy lets verify print the exact diff."""
from __future__ import annotations

import difflib
import hashlib
import json
import os
import subprocess
import time


def sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode('utf-8')).hexdigest()


def ledger_path(rule_path: str) -> str:
    return rule_path + '.ledger.json'


def _git_head(cwd: str):
    try:
        out = subprocess.run(['git', 'rev-parse', 'HEAD'], cwd=cwd, capture_output=True, text=True, timeout=5)
        return out.stdout.strip() if out.returncode == 0 else None
    except (OSError, subprocess.SubprocessError):
        return None


def load_ledger(rule_path: str):
    p = ledger_path(rule_path)
    if not os.path.exists(p):
        return []
    with open(p) as f:
        return json.load(f)


def lock(rule_path: str, now: float | None = None, cwd: str | None = None) -> dict:
    with open(rule_path, encoding='utf-8') as f:
        text = f.read()
    entries = load_ledger(rule_path)
    entry = dict(sha256=sha256_text(text), locked_at=time.time() if now is None else float(now),
                 git_head=_git_head(cwd or os.path.dirname(os.path.abspath(rule_path))), text=text)
    entries.append(entry)                                   # append-only: earlier locks are never edited
    with open(ledger_path(rule_path), 'w') as f:
        json.dump(entries, f, indent=1)
    return entry


def verify(rule_path: str, run_start: float | None = None, result_files=()):
    """Returns (ok, messages). Checks the newest lock: hash unchanged, and the lock is earlier than the run start
    (given, or the earliest mtime among result_files)."""
    entries = load_ledger(rule_path)
    if not entries:
        return False, ['no lock found: run `lock` before the run']
    last = entries[-1]
    msgs, ok = [], True
    with open(rule_path, encoding='utf-8') as f:
        now_text = f.read()
    if sha256_text(now_text) != last['sha256']:
        ok = False
        diff = ''.join(difflib.unified_diff(last['text'].splitlines(True), now_text.splitlines(True),
                                            'locked', 'now'))
        msgs.append('rule changed after lock:\n' + diff)
    start = run_start
    if start is None and result_files:
        mt = [os.path.getmtime(p) for p in result_files if os.path.exists(p)]
        start = min(mt) if mt else None
    if start is None:
        msgs.append('note: no run start or result files given, so the lock-before-run order was not checked')
    elif last['locked_at'] > start:
        ok = False
        msgs.append(f"lock is later than the run start by {last['locked_at'] - start:.1f} s: the rule was locked after results existed")
    if len(entries) > 1:
        msgs.append(f'note: {len(entries)} locks in the ledger; only the newest is checked (earlier ones: '
                    + ', '.join(e['sha256'][:8] for e in entries[:-1]) + ')')
    return ok, msgs
