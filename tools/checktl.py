"""checktl.py <chunk.txt> <out.json>: validate a translated chunk against budgets (approximate char rule)."""
import json, sys, re
src = [l.rstrip('\n').split('\t') for l in open(sys.argv[1]) if l.strip() and not l.startswith('#')]
out = json.load(open(sys.argv[2])); bad = 0
for i, b, sp, jp in src:
    en = out.get(i)
    if not en: print('MISSING', i, jp); bad += 1; continue
    m = re.match(r'(\d+)x(\d+)([wl])', b); L, C, mode = int(m[1]), int(m[2]), m[3]
    if re.search(r'[^\x20-\x7e\n♪☆]', en): print('NON-ASCII', i, repr(en)); bad += 1
    if mode == 'w':
        if len(en) > L * C - 8 or en.count('\n') >= L or any(len(w) > C for w in en.split()): print(f'TOO LONG {i} ({len(en)} > {L * C - 8})', repr(en)); bad += 1
    else:
        ls = en.split('\n')
        if len(ls) > L or any(len(x) > C for x in ls): print(f'TOO LONG {i} (max {L} lines x {C} chars)', repr(en)); bad += 1
extra = set(out) - {s[0] for s in src}
if extra: print('UNKNOWN IDS', sorted(extra)[:10]); bad += 1
print('OK' if not bad else f'{bad} problems', len(out), '/', len(src))
