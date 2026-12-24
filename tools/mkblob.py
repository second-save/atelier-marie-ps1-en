"""Compile src/text.c into build/blob.bin linked at CAVE; prints symbol addresses as JSON."""
import json, subprocess, sys, re
ROOT = '.'
def build(cave=0x800bc800):
    font = json.load(open(ROOT + '/build/font.json'))
    with open(ROOT + '/build/font.h', 'w') as f:
        f.write('static const u8 font_w[95] = {%s};\n' % ','.join(str(font[chr(c)][0]) for c in range(32, 127)))
        f.write('static const u16 font_rows[95][13] = {%s};\n' % ','.join('{%s}' % ','.join(map(str, font[chr(c)][1])) for c in range(32, 127)))
    zig = [sys.executable, '-m', 'ziglang']
    open(ROOT + '/build/link.ld', 'w').write(open(ROOT + '/src/link.ld').read().replace('CAVE', hex(cave)))
    r = subprocess.run(zig + ['cc', '-target', 'mipsel-freestanding', '-mcpu=mips1', '-Os', '-mno-abicalls', '-fno-pic', '-G0', '-msoft-float',
                        '-ffreestanding', '-fno-builtin', '-ffunction-sections', '-I', ROOT + '/build', '-nostdlib', '-static',
                        '-Wl,-T,' + ROOT + '/build/link.ld', '-Wl,--entry=render',
                        ROOT + '/src/text.c', '-o', ROOT + '/build/blob.elf'], capture_output=True, text=True)
    err = '\n'.join(l for l in r.stderr.split('\n') if 'warning' not in l and l.strip())
    assert r.returncode == 0, r.stderr
    subprocess.run(zig + ['objcopy', '-O', 'binary', ROOT + '/build/blob.elf', ROOT + '/build/blob.bin'], check=True)
    # symbols from ELF symtab
    import struct
    e = open(ROOT + '/build/blob.elf', 'rb').read()
    shoff, shentsize, shnum, shstrndx = struct.unpack_from('<I', e, 0x20)[0], *struct.unpack_from('<HHH', e, 0x2e)
    secs = [struct.unpack_from('<10I', e, shoff + i * shentsize) for i in range(shnum)]
    syms = {}
    for s in secs:
        if s[1] == 2:
            strtab = secs[s[6]]
            for o in range(s[4], s[4] + s[5], 16):
                name, value, size, info, other, shndx = struct.unpack_from('<IIIBBH', e, o)
                n = e[strtab[4] + name:e.index(b'\0', strtab[4] + name)].decode()
                if n: syms[n] = value
    # bss is not in the binary: pad to full size
    end = max(s[3] + s[5] for s in secs if s[3])
    blob = open(ROOT + '/build/blob.bin', 'rb').read(); blob += bytes(end - cave - len(blob))
    open(ROOT + '/build/blob.bin', 'wb').write(blob)
    return blob, syms
if __name__ == '__main__':
    blob, syms = build(); print(len(blob), {k: hex(v) for k, v in syms.items()})
