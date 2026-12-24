"""Build the English disc image: build/marie_en.bin/.cue from the original + patches."""
import sys, os, json, struct, shutil, glob
ROOT = '.'; sys.path.insert(0, ROOT + '/tools')
import iso, mkblob
SRC = ROOT + '/Marie no Atelier - Salburg no Renkinjutsushi (Japan)/Marie no Atelier - Salburg no Renkinjutsushi (Japan)'
OUT = ROOT + '/build/marie_en'
BASE = 0x8000f800
CAVE_STR = (0x800abcb4, 0x800bc800)   # former kanji glyphs: relocated strings
CAVE_CODE = 0x800bc800                # renderer blob (must end before 0x800be9d6)

def enc(s):
    out = bytearray()
    for ch in s:
        out += ch.encode('ascii') if ch == '\n' or ' ' <= ch <= '\x7f' else ch.encode('cp932')
    return bytes(out)

def trunc(b, n):
    """cut encoded text to at most n bytes on a character boundary"""
    i = 0
    while i < len(b):
        step = 2 if b[i] >= 0x80 else 1
        if i + step > n: break
        i += step
    return b[:i]

def patch_exe(exe, report):
    exe = bytearray(exe)
    blob, _ = mkblob.build(CAVE_CODE)
    assert CAVE_CODE + len(blob) <= 0x800be9d6, 'blob too big'
    exe[CAVE_STR[0] - BASE:CAVE_STR[1] - BASE] = bytes(CAVE_STR[1] - CAVE_STR[0])
    exe[CAVE_CODE - BASE:CAVE_CODE - BASE + len(blob)] = blob
    j = lambda a: struct.pack('<II', 0x08000000 | ((a >> 2) & 0x3ffffff), 0)
    exe[0x800568a0 - BASE:0x800568a0 - BASE + 8] = j(CAVE_CODE)        # render
    exe[0x80056f18 - BASE:0x80056f18 - BASE + 8] = j(CAVE_CODE + 8)    # reveal
    tl = {}
    for f in sorted(glob.glob(ROOT + '/tl/*.json')):
        tl.update({int(k, 16): v for k, v in json.load(open(f)).items()})
    db = json.load(open(ROOT + '/strings.json'))
    for s in db: s['refs'] = [r for r in s['refs'] if not (r[0] == 'data' and 0x800a88bc <= r[1] < 0x800be9d6)]
    for s in json.load(open(ROOT + '/sdata.json')):   # short strings in .sdata
        if s['jp'] == 'ъ幅': continue
        db.append(dict(addr=s['addr'], jp=s['jp'], off=s['addr'] - BASE, slot=s['max'] + 1, pin=s['gp'] > 0,
                       refs=[['data', a] for a in s['data']] + [['code', a, a + 4] for a in s['code']]))
    pinned = {int(k, 16) for k, v in json.load(open(ROOT + '/tl/zz_manual.json')).items() if any(c in v for c in '\x7f０×')}
    inline = {int(k, 16) for k in json.load(open(ROOT + '/tools/inline_copy.json'))}
    ptr = CAVE_STR[0]; missing = 0; moved = 0
    for s in db:
        en = tl.get(s['addr'])
        if en is None: missing += 1; continue
        b = enc(en); off = s['off']
        # compiler-inlined struct copies move a fixed byte count: the NUL must stay inside the original length
        assert s['addr'] not in inline or len(b) <= len(s['jp'].encode('cp932')), f"inline-copied string too long: {s['addr']:x} {en!r}"
        if len(b) + 1 <= s['slot']:
            exe[off:off + s['slot']] = b + bytes(s['slot'] - len(b))
            continue
        assert not s.get('pin') and s['addr'] not in pinned and s['refs'], f"pinned string too long: {s['addr']:x} {en!r}"
        # relocate; old slot keeps a truncated copy in case of an unknown reference
        t = trunc(b, s['slot'] - 1); exe[off:off + s['slot']] = t + bytes(s['slot'] - len(t))
        assert ptr + len(b) + 1 <= CAVE_STR[1], 'string cave full'
        exe[ptr - BASE:ptr - BASE + len(b)] = b
        for r in s['refs']:
            if r[0] == 'data': struct.pack_into('<I', exe, r[1] - BASE, ptr)
            else:
                struct.pack_into('<H', exe, r[1] - BASE, ((ptr + 0x8000) >> 16) & 0xffff)
                struct.pack_into('<H', exe, r[2] - BASE, ptr & 0xffff)
        ptr = (ptr + len(b) + 4) & ~3; moved += 1
    report.append(f'strings: {len(db) - missing}/{len(db)} translated, {moved} relocated, cave used {ptr - CAVE_STR[0]}/{CAVE_STR[1] - CAVE_STR[0]}')
    return bytes(exe)

def main():
    report = []
    if not os.path.exists(OUT + '.bin'): shutil.copyfile(SRC + ' (Track 1).bin', OUT + '.bin')
    t2 = ROOT + '/build/marie_en (Track 2).bin'
    if not os.path.exists(t2): os.symlink(SRC + ' (Track 2).bin', t2)
    open(OUT + '.cue', 'w').write('FILE "marie_en.bin" BINARY\n  TRACK 01 MODE2/2352\n    INDEX 01 00:00:00\n'
                                  'FILE "marie_en (Track 2).bin" BINARY\n  TRACK 02 AUDIO\n    INDEX 00 00:00:00\n    INDEX 01 00:02:00\n')
    src = iso.Iso(SRC + ' (Track 1).bin'); files = {n: (lba, size) for n, lba, size, xa in src.walk()}
    patched = {}
    lba, size = files['SLPS_008.56']
    patched['SLPS_008.56'] = patch_exe(src.data(lba, size), report)
    open(ROOT + '/build/SLPS_008.56', 'wb').write(patched['SLPS_008.56'])
    # graphics / other files replaced wholesale from build/files/<path>
    for p in glob.glob(ROOT + '/build/files/**/*', recursive=True):
        if os.path.isfile(p): patched[os.path.relpath(p, ROOT + '/build/files')] = open(p, 'rb').read()
    with open(OUT + '.bin', 'r+b') as f:
        for name, (lba, size) in files.items():
            if name in patched or True:
                data = patched.get(name)
                if data is None:
                    continue
                iso.write_file(f, lba, data, size)
    print('\n'.join(report)); print('built', OUT + '.cue', 'files patched:', sorted(patched))
if __name__ == '__main__': main()
