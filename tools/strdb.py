"""Build strings.json: every SJIS string in the EXE with its slot size and all references (data words / lui+addiu pairs)."""
import struct, re, json, sys, collections
EXE = 'extracted/SLPS_008.56'; BASE = 0x8000f800
d = open(EXE, 'rb').read()
TEXT_END = 0x16ae0   # file offset: end of string area (libs' ascii after)
pat = re.compile(rb'(?:[\x81-\x9f\xe0-\xea][\x40-\x7e\x80-\xfc])+')
strs = []
for m in pat.finditer(d, 0x800, TEXT_END):
    s = m.group()
    if m.start() % 4: continue           # compiler aligns strings on 4
    if d[m.end()] != 0: continue
    try: t = s.decode('cp932')
    except UnicodeDecodeError: continue
    strs.append([m.start(), t])
# slot = bytes up to next non-zero byte (padding belongs to us), keeping the terminator
out = []
for off, t in strs:
    e = off + len(t.encode('cp932'))
    n = e
    while d[n] == 0: n += 1
    out.append(dict(addr=off + BASE, off=off, jp=t, slot=(n & ~3) - off, refs=[]))
by = {s['addr']: s for s in out}
# data refs: aligned words anywhere equal to a string address
for o in range(0x800, len(d) - 3, 4):
    v = struct.unpack_from('<I', d, o)[0]
    if v in by: by[v]['refs'].append(['data', o + BASE])
# code refs: lui + addiu/ori pairs
luis = {}
words = struct.unpack_from('<%dI' % ((len(d) - 0x800) // 4), d, 0x800)
for i, w in enumerate(words):
    op = w >> 26
    if op in (0x09, 0x0d):
        rs, rt, imm = (w >> 21) & 31, (w >> 16) & 31, w & 0xffff
        for j in range(i - 1, max(i - 12, -1), -1):
            p = words[j]
            if p >> 26 == 0x0f and ((p >> 16) & 31) == rs:
                hi = p & 0xffff
                v = ((hi << 16) + (imm - 0x10000 if (op == 9 and imm & 0x8000) else imm)) & 0xffffffff
                if v in by:
                    by[v]['refs'].append(['code', j * 4 + 0x800 + BASE, i * 4 + 0x800 + BASE])
                    luis.setdefault(j, set()).add(v)
                break
shared = {j for j, vs in luis.items() if len(vs) > 1}
for s in out:
    s['shared_lui'] = any(r[0] == 'code' and (r[1] - BASE - 0x800) // 4 in shared for r in s['refs'])
json.dump(out, open('strings.json', 'w'), ensure_ascii=False, indent=0)
c = collections.Counter()
for s in out:
    kinds = {r[0] for r in s['refs']}
    c['none' if not kinds else '+'.join(sorted(kinds)) + ('/sharedlui' if s['shared_lui'] else '')] += 1
print(len(out), dict(c), 'slot bytes', sum(s['slot'] for s in out))
for s in out:
    if not s['refs']: print(hex(s['addr']), s['jp'][:30])
