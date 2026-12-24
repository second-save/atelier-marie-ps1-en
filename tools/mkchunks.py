"""Assign each string a layout budget (W px, L lines, mode) and write translator chunks in script order."""
import json, struct, collections, os
ROOT = '.'
d = open(ROOT + '/extracted/SLPS_008.56', 'rb').read(); B = 0x8000f800
db = json.load(open(ROOT + '/strings.json')); by = {s['addr']: s for s in db}
FONT = (0x800a88bc, 0x800be9d6)
for s in db: s['refs'] = [r for r in s['refs'] if not (r[0] == 'data' and FONT[0] <= r[1] < FONT[1])]
refs = sorted((r[1], s['addr']) for s in db for r in s['refs'] if r[0] == 'data')
runs = []; cur = [refs[0]]
for r in refs[1:]:
    if r[0] - cur[-1][0] <= 0x40: cur.append(r)
    else: runs.append(cur); cur = [r]
runs.append(cur)
cells = lambda t: [len(x) for x in t.split('￥')]
def cls(s, run):
    jp = s['jp']; own = cells(jp); n = len(jp.replace('￥', ''))
    ra = run[0][0] if run else 0
    tmax = max(max(cells(by[a]['jp'])) for _, a in run) if run else max(own)
    if run and 0x800c68e8 <= ra <= 0x800c6b3c or (run and any(0x800c0324 <= p <= 0x800c04a4 for p, a in run if a == s['addr'])):
        return (112, 3, 'wrap') if n > 8 else (112, 1, 'line')
    if run and ra == 0x800be9d8:
        return (140, 4, 'wrap') if n > 8 else (98, 1, 'line')
    if run and any(0x800c0244 <= p < 0x800c0324 for p, a in run if a == s['addr']): return (140, 3, 'wrap')
    if n > 42: return (196, max(3, len(own) + sum(c // 14 for c in own)), 'wrap')
    if max(own) > 16 or (run and tmax > 16) or n > 16: return (196, 3, 'wrap')
    return (max(max(own), min(tmax, 16)) * 14, len(own), 'line')
runof = {}
for run in runs:
    for p, a in run: runof.setdefault(a, []).append(run)
order = []; seen = set()
for run in runs:
    for p, a in run:
        slot = struct.unpack_from("<I", d, p - 4 - B)[0] & 0xffff
        best = max((cls(by[a], r) for r in runof[a]), key=lambda c: c[0] * c[1])
        by[a]['budget'] = best
        if a not in seen:
            seen.add(a); order.append((a, f'{run[0][0]:x}', slot if slot < 0x40 else None))
for s in db:
    if s['addr'] not in seen:
        s['budget'] = cls(s, None); order.append((s['addr'], 'code', None))
json.dump(db, open(ROOT + '/strings.json', 'w'), ensure_ascii=False, indent=0)
# chunks: ~equal JP size, split on table boundaries
os.makedirs(ROOT + '/tl/in', exist_ok=True)
N = 8; total = sum(len(by[a]['jp']) for a, _, _ in order); chunk = []; size = 0; k = 0; prev = None
def flush():
    global chunk, size, k
    with open(ROOT + f'/tl/in/chunk{k}.txt', 'w') as f:
        t = None
        for a, tb, slot in chunk:
            if tb != t: f.write(f'\n## table {tb}\n'); t = tb
            W, L, mode = by[a]['budget']; c = W * 10 // 56
            f.write(f"{a:x}\t{L}x{c}{'w' if mode == 'wrap' else 'l'}\t{'' if slot is None else slot}\t{by[a]['jp']}\n")
    k += 1; chunk = []; size = 0
for a, tb, slot in order:
    if size > total / N and tb != prev and k < N - 1: flush()
    chunk.append((a, tb, slot)); size += len(by[a]['jp']); prev = tb
flush()
c = collections.Counter(tuple(s['budget']) for s in db)
print(k, 'chunks', c.most_common(12))
