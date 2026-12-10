#!/usr/bin/env python3
"""Pre-commit secret and private-data check for this repo. No dependencies.

Scans the lines being ADDED in the staged diff (default), or every tracked file (--all),
and blocks the commit if it finds keys, tokens, key-store files or private details.

  tools/check-secrets.py          # staged changes (what the pre-commit hook runs)
  tools/check-secrets.py --all    # whole repo, e.g. before publishing

False positive? Add the exact matched text, or a path, to tools/secrets-allowlist.txt.
Bypass once (you take responsibility): git commit --no-verify
"""
import re, subprocess, sys
from pathlib import Path

ROOT = Path(subprocess.run(['git', 'rev-parse', '--show-toplevel'], capture_output=True, text=True).stdout.strip() or '.')

# (name, regex). Each runs on one added line at a time.
RULES = [
    ('private key block',      r'-----BEGIN [A-Z ]*PRIVATE KEY-----'),
    ('AWS access key id',      r'\b(AKIA|ASIA)[0-9A-Z]{16}\b'),
    ('AWS secret key',         r'(?i)aws.{0,20}(secret|access).{0,20}[=:]\s*["\']?[A-Za-z0-9/+]{40}\b'),
    ('GitHub token',           r'\b(ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9]{36}\b|\bgithub_pat_[A-Za-z0-9_]{50,}'),
    ('Slack token',            r'\bxox[abposr]-[A-Za-z0-9-]{10,}'),
    ('Slack webhook',          r'hooks\.slack\.com/services/T[A-Z0-9]+/B[A-Z0-9]+/[A-Za-z0-9]+'),
    ('Anthropic/OpenAI key',   r'\bsk-(ant-)?[A-Za-z0-9_-]{20,}'),
    ('Google API key',         r'\bAIza[0-9A-Za-z_-]{35}\b'),
    ('JWT',                    r'\beyJ[A-Za-z0-9_-]{10,}\.eyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}'),
    ('password/secret value',  r'(?i)(?<!\$)\b(password|passwd|pwd|secret|api[_-]?key|token)\b["\']?\s*[:=]\s*["\']?(?![<$\[{(]|\*+|x+\b|changeme|your|example|password\b)[^\s"\'<>,;]{6,}'),
    ('URL with credentials',   r'[a-z][a-z0-9+.-]*://[^/\s:@]+:(?![<\[{$])[^/\s@]{3,}@'),
    # 10.0.0.N is skipped: that is how ACE V10 fix packs are numbered (e.g. 'introduced in 10.0.0.5').
    ('private IP address',     r'\b(192\.168\.\d{1,3}\.\d{1,3}|10\.(?!0\.0\.\d{1,2}\b)\d{1,3}\.\d{1,3}\.\d{1,3}|172\.(1[6-9]|2\d|3[01])\.\d{1,3}\.\d{1,3})\b'),
    ('home directory path',    r'/home/(?!user\b|<)[a-z][a-z0-9_-]+/|/Users/(?!user\b|<)[A-Za-z][A-Za-z0-9_-]+/|C:\\Users\\(?!user\b|<)\w+'),
    ('email address',          r'\b[A-Za-z0-9._%+-]+@(?!example\.(com|org)\b|anthropic\.com\b)[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b'),
]
# Files that should never be committed, whatever they contain.
BLOCKED_FILES = re.compile(r'(?i)(\.(p12|pfx|jks|kdb|sth|rdb|keystore|pem|key|crt|der)$|(^|/)\.env(\.|$)|(^|/)odbc\.ini$|(^|/)config/vault/|(^|/)\.vault_pass|id_(rsa|ed25519|ecdsa)$|settings\.local\.json$)')

def load_allowlist():
    f = ROOT / 'tools' / 'secrets-allowlist.txt'
    if not f.exists():
        return []
    return [l.strip() for l in f.read_text().splitlines() if l.strip() and not l.startswith('#')]

def git(*a):
    return subprocess.run(['git', *a], capture_output=True, text=True, cwd=ROOT).stdout

def staged_lines():
    """Yield (path, line_no, text) for each added line in the staged diff."""
    path, n = None, 0
    for line in git('diff', '--cached', '-U0', '--no-color', '--diff-filter=ACMR').splitlines():
        if line.startswith('+++ '):
            path = line[6:] if line.startswith('+++ b/') else None
        elif line.startswith('@@'):
            n = int(re.search(r'\+(\d+)', line).group(1)) - 1
        elif line.startswith('+') and path:
            n += 1
            yield path, n, line[1:]
    return

def all_lines():
    for path in git('ls-files').splitlines():
        try:
            text = (ROOT / path).read_text(errors='strict')
        except (UnicodeDecodeError, FileNotFoundError, IsADirectoryError):
            continue  # binary or missing
        for n, line in enumerate(text.splitlines(), 1):
            yield path, n, line

def main():
    full = '--all' in sys.argv
    allow = load_allowlist()
    files = git('ls-files').splitlines() if full else git('diff', '--cached', '--name-only', '--diff-filter=ACMR').splitlines()
    problems = [(p, 0, 'blocked file type', p) for p in files
                if BLOCKED_FILES.search(p) and not any(a == p for a in allow)]
    for path, n, text in (all_lines() if full else staged_lines()):
        if path.startswith('tools/check-secrets') or path == 'tools/secrets-allowlist.txt':
            continue  # this scanner's own patterns
        for name, rx in RULES:
            for m in re.finditer(rx, text):
                hit = m.group(0)
                if any(a in hit or a == path for a in allow):
                    continue
                problems.append((path, n, name, hit))
    if not problems:
        return 0
    print('check-secrets: commit blocked, possible secret or private detail:\n', file=sys.stderr)
    for path, n, name, hit in problems:
        shown = hit if len(hit) < 60 else hit[:57] + '...'
        print(f'  {path}:{n}  [{name}]  {shown}', file=sys.stderr)
    print('\nFix it, or if it is a false positive add the matched text to tools/secrets-allowlist.txt.', file=sys.stderr)
    return 1

if __name__ == '__main__':
    sys.exit(main())
