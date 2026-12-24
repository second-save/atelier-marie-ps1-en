"""Minimal ISO9660 reader/patcher for MODE2/2352 PS1 images."""
import struct, sys, os
SEC = 2352
class Iso:
    def __init__(self, path, mode='rb'):
        self.f = open(path, mode)
    def sector(self, lba):
        self.f.seek(lba * SEC); return self.f.read(SEC)
    def data(self, lba, size):
        # shortcut: form1 only (2048 user bytes); XA/STR form2 files are read raw via raw()
        out = bytearray()
        while len(out) < size:
            out += self.sector(lba)[24:24 + 2048]; lba += 1
        return bytes(out[:size])
    def walk(self, lba=None, size=None, prefix=''):
        if lba is None:
            pvd = self.data(16, 2048); root = pvd[156:190]
            lba, size = struct.unpack_from('<I', root, 2)[0], struct.unpack_from('<I', root, 10)[0]
        d = self.data(lba, size); i = 0
        while i < size:
            n = d[i]
            if n == 0:
                i = (i // 2048 + 1) * 2048; continue
            r = d[i:i + n]; i += n
            elba, esize = struct.unpack_from('<I', r, 2)[0], struct.unpack_from('<I', r, 10)[0]
            flags, nl = r[25], r[32]; name = r[33:33 + nl]
            if name in (b'\0', b'\1'): continue
            name = name.decode('ascii').split(';')[0]
            # XA attributes in system use area
            su = r[33 + nl + (1 - nl % 2):]
            xa = struct.unpack_from('>H', su, 4)[0] if len(su) >= 14 and su[6:8] == b'XA' else 0
            if flags & 2:
                yield from self.walk(elba, esize, prefix + name + '/')
            else:
                yield prefix + name, elba, esize, xa
if __name__ == '__main__':
    iso = Iso(sys.argv[1]); out = sys.argv[2] if len(sys.argv) > 2 else None
    for name, lba, size, xa in iso.walk():
        print(f'{lba:7d} {size:10d} {xa:04x} {name}')
        if out and not (xa & 0x1000 or xa & 0x4000):  # skip form2/CDDA
            p = os.path.join(out, name); os.makedirs(os.path.dirname(p), exist_ok=True)
            open(p, 'wb').write(iso.data(lba, size))

# --- writing (Mode 2 Form 1, regenerating EDC/ECC) ---
_F = [(i << 1) ^ (0x11d if i & 0x80 else 0) for i in range(256)]
_B = [0] * 256
for _i in range(256): _B[_i ^ _F[_i]] = _i
_E = []
for _i in range(256):
    _e = _i
    for _ in range(8): _e = (_e >> 1) ^ (0xD8018001 if _e & 1 else 0)
    _E.append(_e)
def _edc(b):
    e = 0
    for x in b: e = (e >> 8) ^ _E[(e ^ x) & 0xff]
    return e
def _ecc(src, major, minor, mult, inc):
    size = major * minor; out = bytearray(major * 2)
    for m in range(major):
        idx = (m >> 1) * mult + (m & 1); a = b = 0
        for _ in range(minor):
            t = src[idx]; idx += inc
            if idx >= size: idx -= size
            a ^= t; b ^= t; a = _F[a]
        a = _B[_F[a] ^ b]; out[m] = a; out[m + major] = a ^ b
    return out
def fix_sector(sec):
    """sec: bytearray(2352) mode2 form1 with data filled; recompute EDC+ECC."""
    sec[0x818:0x81c] = struct.pack('<I', _edc(sec[0x10:0x818]))
    tmp = bytearray(sec[0xc:0x81c + 0xac]); tmp[0:4] = b'\0\0\0\0'
    tmp[0x810:0x810 + 172] = _ecc(tmp, 86, 24, 2, 86)
    sec[0x81c:0x8c8] = tmp[0x810:0x810 + 172]
    sec[0x8c8:0x930] = _ecc(tmp, 52, 43, 86, 88)
def write_file(f, lba, data, orig_size):
    """Overwrite a form1 file in place (same LBA, size may only shrink within its sectors or stay)."""
    nsec = (orig_size + 2047) // 2048
    assert len(data) <= nsec * 2048, 'file grew past its sectors'
    data = data + bytes(nsec * 2048 - len(data))
    for i in range(nsec):
        f.seek((lba + i) * SEC); sec = bytearray(f.read(SEC))
        if sec[24:24 + 2048] == data[i * 2048:(i + 1) * 2048]: continue
        sec[24:24 + 2048] = data[i * 2048:(i + 1) * 2048]; fix_sector(sec)
        f.seek((lba + i) * SEC); f.write(sec)
def selftest(path, lba=24):
    s = bytearray(Iso(path).sector(lba)); t = bytearray(s); t[0x818:] = bytes(len(t) - 0x818); fix_sector(t)
    assert s == t, 'EDC/ECC mismatch'
