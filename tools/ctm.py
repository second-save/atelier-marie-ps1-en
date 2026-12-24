"""Gust 'ar01' archives and compressed TIM (0x90 header, 'C0' blocks): unpack / decode / encode."""
import struct, sys, os
ESC = {0xd0, 0xd2, 0xd3, 0xd4, 0xd6, 0xd7, 0xd8, 0xe2, 0xe3, 0xe6}

def arc_unpack(d):
    assert d[:4] == b'ar01'; n = struct.unpack_from('<I', d, 4)[0]
    offs = list(struct.unpack_from('<%dI' % n, d, 8)) + [len(d)]
    return [d[offs[i]:offs[i + 1]] for i in range(n)]

def arc_pack(entries):
    n = len(entries); off = 8 + 4 * n; out = bytearray(b'ar01' + struct.pack('<I', n))
    for e in entries: out += struct.pack('<I', off); off += len(e)
    return bytes(out) + b''.join(entries)

def c0_decode(b):
    assert b[0:1] == b'C', b[:4]
    stride = struct.unpack_from('<h', b, 2)[0]; n = struct.unpack_from('<I', b, 4)[0]
    p, end, o = 8, 8 + n, bytearray()
    while p < end:
        c = b[p]
        if c == 0xd0: o.append(b[p + 1]); p += 2
        elif c == 0xd2: o += bytes([b[p + 1]]) * (b[p + 2] + 4); p += 3
        elif c == 0xd3: o += b[p + 1:p + 3] * (b[p + 3] + 3); p += 4
        elif c == 0xd4: o += b[p + 1:p + 4] * (b[p + 4] + 2); p += 5
        elif c == 0xd6: o += b[p + 1:p + 5] * (b[p + 5] + 2); p += 6
        elif c in (0xd7, 0xd8, 0xe2):
            dist = {0xd7: stride, 0xd8: stride + 1, 0xe2: stride - 1}[c]
            for _ in range(b[p + 1] + 3): o.append(o[-dist])
            p += 2
        elif c == 0xe3:
            dist = b[p + 1] + 4
            for _ in range(b[p + 2] + 4): o.append(o[-dist])
            p += 3
        elif c == 0xe6:
            dist = struct.unpack_from('<H', b, p + 1)[0] + 5
            for _ in range(b[p + 3] + 5): o.append(o[-dist])
            p += 4
        else: o.append(c); p += 1
    return bytes(o), stride

def c0_encode(data, stride):
    """greedy encoder using the same opcode set"""
    n = len(data); out = bytearray(); i = 0
    heads = {}; prev = [-1] * n
    def insert(j):
        if j + 4 <= n:
            k = data[j:j + 4]; prev[j] = heads.get(k, -1); heads[k] = j
    def mlen(a, b, mx):
        l = 0
        while l < mx and b + l < n and data[a + l] == data[b + l]: l += 1
        return l
    while i < n:
        best = (0, None)   # (saved bytes, action)
        def cand(length, cost, op):
            nonlocal best
            if length - cost > best[0]: best = (length - cost, (length, op))
        # runs
        r = mlen(i, i + 1, 258) + 1 if i + 1 < n else 1
        if r >= 4: cand(r, 3, bytes([0xd2, data[i], r - 4]))
        for k, opc, base in ((2, 0xd3, 3), (3, 0xd4, 2), (4, 0xd6, 2)):
            if i + 2 * k <= n:
                m = mlen(i, i + k, 255 * k) // k + 1
                if m >= base: m = min(m, base + 255); cand(m * k, k + 2, bytes([opc]) + data[i:i + k] + bytes([m - base]))
        for opc, dist in ((0xd7, stride), (0xd8, stride + 1), (0xe2, stride - 1)):
            if dist > 0 and i - dist >= 0:
                m = mlen(i - dist, i, 258)
                if m >= 3: cand(m, 2, bytes([opc, m - 3]))
        j = heads.get(data[i:i + 4], -1); tries = 0
        while j >= 0 and tries < 48:
            dist = i - j
            if dist > 65540: break
            if 4 <= dist <= 259:
                m = mlen(j, i, 259)
                if m >= 4: cand(m, 3, bytes([0xe3, dist - 4, m - 4]))
            if dist >= 5:
                m = mlen(j, i, 260)
                if m >= 5: cand(m, 4, bytes([0xe6]) + struct.pack('<H', dist - 5) + bytes([m - 5]))
            j = prev[j]; tries += 1
        if best[1]:
            length, op = best[1]; out += op
            for j in range(i, i + length): insert(j)
            i += length
        else:
            c = data[i]; out += bytes([0xd0, c]) if c in ESC else bytes([c]); insert(i); i += 1
    return b'C0' + struct.pack('<hI', stride, len(out)) + bytes(out)

def ctm_decode(d):
    """-> dict(flag, clut=(x,y,w,h,data)|None, img=(x,y,w,h,data), meta for re-encoding)"""
    idw, flag = struct.unpack_from('<II', d, 0); assert idw & 0xff == 0x90, hex(idw)
    p = 8; res = dict(flag=flag, idw=idw, clut=None)
    def block(p, comp):
        size, x, y, w, h = struct.unpack_from('<I4H', d, p)
        if comp: data, stride = c0_decode(d[p + 12:])
        else: data, stride = d[p + 12:p + size], None
        return (x, y, w, h, data, stride), p + (size & ~3 if not comp else size & ~3)
    if flag & 8: res['clut'], p = block(p, idw & 0x10000)
    res['img'], p = block(p, idw & 0x20000)
    res['end'] = p
    return res

def ctm_encode(t):
    out = bytearray(struct.pack('<II', t['idw'], t['flag']))
    def block(b, comp):
        x, y, w, h, data, stride = b
        body = c0_encode(data, stride) if comp else data
        body += bytes(-len(body) % 4)
        return struct.pack('<I4H', len(body) + 12, x, y, w, h) + body
    if t['clut']: out += block(t['clut'], t['idw'] & 0x10000)
    out += block(t['img'], t['idw'] & 0x20000)
    return bytes(out)

def to_image(t, clut_row=0):
    from PIL import Image
    x, y, w, h, data, _ = t['img']; mode = t['flag'] & 7
    def rgb(v): return ((v & 31) << 3, ((v >> 5) & 31) << 3, ((v >> 10) & 31) << 3)
    if mode in (0, 1):
        cx, cy, cw, ch, cd, _ = t['clut']; n = 16 if mode == 0 else 256
        pal = struct.unpack_from('<%dH' % n, cd, clut_row * cw * 2)
        W = w * 4 if mode == 0 else w * 2
        px = bytearray()
        if mode == 0:
            for b in data[:w * 2 * h]: px += bytes((b & 15, b >> 4))
        else: px = data[:W * h]
        im = Image.frombytes('P', (W, h), bytes(px))
        im.putpalette([c for v in pal for c in rgb(v)] + [0] * (768 - 3 * n))
        return im
    W = w
    im = Image.new('RGB', (W, h)); vals = struct.unpack_from('<%dH' % (W * h), data)
    im.putdata([rgb(v) for v in vals]); return im

if __name__ == '__main__':
    # dump every image of every archive to gfx/orig
    root = '.'; n = 0
    for dp, _, fs in os.walk(root + '/extracted'):
        for f in sorted(fs):
            p = os.path.join(dp, f); d = open(p, 'rb').read(); rel = os.path.relpath(p, root + '/extracted')
            ents = arc_unpack(d) if d[:4] == b'ar01' else [d] if f.endswith('.CTM') else []
            for i, e in enumerate(ents):
                if len(e) < 16 or e[0] != 0x90 or e[1] != 0: print('skip', rel, i, e[:8].hex(), len(e)); continue
                try:
                    t = ctm_decode(e); im = to_image(t)
                    os.makedirs(root + '/gfx/orig', exist_ok=True)
                    im.save(f"{root}/gfx/orig/{rel.replace('/', '_')}.{i:02d}.png"); n += 1
                    print(rel, i, 'flag', t['flag'], 'img', t['img'][:4], 'clut', t['clut'][:4] if t['clut'] else None, 'used', t['end'], '/', len(e))
                except Exception as ex: print('FAIL', rel, i, ex)
    print(n, 'images')
