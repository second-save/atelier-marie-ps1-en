"""ENDINGn.EXE assets: '\\x01MIT' blocks {magic, csize, usize, 7 escape bytes, stream} holding a TIM; staff roll = raw 16bpp 640x480."""
import struct, re, sys
from PIL import Image
def dec(d, p):
    magic, size, usize = struct.unpack_from('<4sII', d, p); src = d[p + 0xc:p + size]; esc = src[:7]; i = 7; out = bytearray()
    while i < len(src):
        b = src[i]; i += 1
        if b == esc[0]: out.append(src[i]); i += 1
        elif b == esc[1]: out += bytes([src[i]]) * (src[i + 1] + 4); i += 2
        elif b == esc[2]: out += src[i:i + 2] * (src[i + 2] + 3); i += 3
        elif b == esc[3]: out += src[i:i + 3] * (src[i + 3] + 2); i += 4
        elif b == esc[4]: out += src[i:i + 4] * (src[i + 4] + 2); i += 5
        elif b == esc[5]:
            o, n = src[i] + 4, src[i + 1] + 4; i += 2
            for _ in range(n): out.append(out[-o])
        elif b == esc[6]:
            o = struct.unpack_from('<H', src, i)[0] + 5; n = src[i + 2] + 5; i += 3
            for _ in range(n): out.append(out[-o])
        else: out.append(b)
    assert len(out) == usize, (len(out), usize)
    return size, bytes(out)
def enc(raw):
    """greedy LZ/RLE encoder for the MIT stream; returns escape bytes + stream"""
    import collections
    cnt = collections.Counter(raw); esc = bytes(sorted(range(256), key=lambda v: cnt[v])[:7]); E = set(esc)
    out = bytearray(esc); i = 0; n = len(raw); heads = {}; MAXL = 250
    def add(j):
        if j + 4 <= n: heads.setdefault(raw[j:j + 4], []).append(j)
    while i < n:
        b = raw[i]; run = 1
        while i + run < n and raw[i + run] == b and run < MAXL: run += 1
        best, bo = 0, 0
        for j in reversed(heads.get(raw[i:i + 4], [])[-64:]):
            o = i - j
            if o > 65000: break
            l = 4
            while l < MAXL and i + l < n and raw[j + l] == raw[i + l]: l += 1
            if l > best and (o >= 5 or l >= 4) and o >= 4: best, bo = l, o
            if l == MAXL: break
        if run >= 4 and run >= best - 1: out += bytes([esc[1], b, run - 4]); step = run
        elif best >= 4 and bo <= 259: out += bytes([esc[5], bo - 4, best - 4]); step = best
        elif best >= 6: out += bytes([esc[6], (bo - 5) & 255, (bo - 5) >> 8, best - 5]); step = best
        else: out += bytes([esc[0], b]) if b in E else bytes([b]); step = 1
        for j in range(i, i + step): add(j)
        i += step
    return bytes(out)
def pack(d, p, raw):
    """re-encode raw into the block at p (must fit the original compressed size); returns new file bytes"""
    magic, size, usize = struct.unpack_from('<4sII', d, p); assert len(raw) == usize
    st = enc(raw); new = 12 + len(st); assert new <= size, f'block {p:x}: {new} > {size}'
    blk = magic + struct.pack('<II', new, usize) + st
    assert dec(blk + bytes(8), 0)[1] == raw
    return d[:p] + blk + bytes(size - new) + d[p + size:]
def put_pixels(t, info, im):
    """write a 'P' image back into 4bpp TIM bytes t"""
    px = im.tobytes(); assert info['flag'] & 7 == 0
    b = bytes(px[i] | px[i + 1] << 4 for i in range(0, len(px), 2))
    return t[:info['pixoff']] + b + t[info['pixoff'] + len(b):]
rgb = lambda v: ((v & 31) << 3, ((v >> 5) & 31) << 3, ((v >> 10) & 31) << 3)
def tim(t):
    flag = struct.unpack_from('<I', t, 4)[0]; p = 8; pal = None
    if flag & 8:
        l, x, y, w, h = struct.unpack_from('<IHHHH', t, p); pal = struct.unpack_from('<%dH' % (w * h), t, p + 12); p += l
    l, x, y, w, h = struct.unpack_from('<IHHHH', t, p); pix = t[p + 12:p + l]; bpp = flag & 7
    if bpp == 2: im = Image.new('RGB', (w, h)); im.putdata([rgb(v) for v in struct.unpack('<%dH' % (w * h), pix[:w * h * 2])])
    elif bpp == 1: im = Image.new('P', (w * 2, h)); im.putdata(pix[:w * 2 * h])
    else: im = Image.new('P', (w * 4, h)); im.putdata([n for b in pix[:w * 2 * h] for n in (b & 15, b >> 4)])
    if pal: im.putpalette([c for v in pal[:256] for c in rgb(v)])
    return im, dict(flag=flag, x=x, y=y, w=w, h=h, pixoff=p + 12, pal=pal)
def blocks(d): return [m.start() for m in re.finditer(b'\x01MIT', d) if m.start() % 4 == 0]
if __name__ == '__main__':
    for n in range(1, 7):
        d = open(f'extracted/END/ENDING{n}.EXE', 'rb').read(); bs = blocks(d); end = 0
        for p in bs:
            size, out = dec(d, p); im, info = tim(out); im.save(f'gfx/end/E{n}_{p:06x}.png'); end = p + size
            print(n, hex(p), size, len(out), {k: v for k, v in info.items() if k != 'pal'}, 'enc', len(enc(out)) + 12)
        end = (end + 3) & ~3; rest = len(d) - end; print(n, 'after blocks', hex(end), rest, rest / 1280)
        if rest >= 1280 * 480:
            im = Image.new('RGB', (640, 480)); im.putdata([rgb(v) for v in struct.unpack_from('<%dH' % (640 * 480), d, end)]); im.save(f'gfx/end/E{n}_staff.png')
