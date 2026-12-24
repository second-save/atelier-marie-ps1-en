"""Simulate the in-game layout (same rules as src/text.c) and report strings that overflow their box."""
import json, sys, glob
ROOT = '.'
font = json.load(open(ROOT + '/build/font.json')); fw = lambda c: font[c][0] if c in font else 14
def layout(s, W):
    lines = []; i = 0; n = len(s)
    while i < n:
        x = 0
        while i < n:
            c = s[i]
            if c == '\n': i += 1; break
            if c == '\x7f': i += 1; continue
            if c == ' ':
                ww = fw(' '); q = i + 1
                while q < n and ' ' < s[q] <= '~': ww += fw(s[q]); q += 1
                if x and x + ww > W: i += 1; break
                x += fw(' '); i += 1; continue
            if x and x + fw(c) > W: break
            x += fw(c); i += 1
        lines.append(x)
    return lines
def check(verbose=True):
    tl = {}
    for f in sorted(glob.glob(ROOT + '/tl/*.json')): tl.update({int(k, 16): v for k, v in json.load(open(f)).items()})
    bad = []
    for s in json.load(open(ROOT + '/strings.json')):
        en = tl.get(s['addr'])
        if en is None: continue
        W, L, mode = s['budget']; ls = layout(en, W if mode == 'wrap' else 10 ** 6)
        if len(ls) > L or max(ls, default=0) > W: bad.append((s['addr'], W, L, mode, len(ls), max(ls, default=0), en, s['jp']))
    if verbose:
        for b in bad: print(f'{b[0]:x} box {b[1]}x{b[2]}{b[3][0]} got {b[4]} lines max {b[5]}px | {b[6]!r} | {b[7]}')
    return bad
if __name__ == '__main__': print(len(check()), 'overflow')
