"""play.py <cue> <state_in|-> <state_out|-> cmd...   cmds: run:N  tap:BTN[:wait]  hold:BTN:N  shot:name  seq:BTN:count[:wait] (tap+shot each)"""
import sys; sys.path.insert(0, './tools')
from emu import Emu
D = './emu/'
cue, sin, sout, cmds = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4:]
e = Emu(cue); e.run(5)
if sin != '-':
    e.load(D + sin)
    if 'marie_en' in cue:   # savestates hold the original EXE in RAM: overlay the patched bytes
        a = open('./extracted/SLPS_008.56', 'rb').read(); b = open('./build/SLPS_008.56', 'rb').read()
        if bytes(e.ram[0x568a0:0x568a4]) == a[0x470a0:0x470a4]:   # only states made from the original EXE (else the live cell mask would be wiped)
            for i in range(0x800, len(a)):
                if a[i] != b[i]: e.ram[(i + 0xf800) & 0x1fffff] = b[i]
n = 0
for c in cmds:
    p = c.split(':')
    if p[0] == 'run': e.run(int(p[1]))
    elif p[0] == 'tap': e.tap(p[1], 4, int(p[2]) if len(p) > 2 else 30)
    elif p[0] == 'hold': e.run(int(p[2]), p[1])
    elif p[0] == 'shot': e.shot(D + f'shots/{p[1]}.png')
    elif p[0] == 'seq':
        for i in range(int(p[2])):
            e.tap(p[1], 4, int(p[3]) if len(p) > 3 else 60); e.shot(D + f'shots/q{n:02d}.png'); n += 1
if sout != '-': e.save(D + sout)
