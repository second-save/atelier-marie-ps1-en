"""explore.py <cue> <state_in> <prefix> [tries]: random-walk a room pressing O until the lower screen changes (talk/examine);
saves each distinct hit as emu/<prefix>N.st + emu/shots/<prefix>N.png"""
import sys, random, zlib; sys.path.insert(0, './tools')
from emu import Emu
D = './emu/'
cue, sin, prefix = sys.argv[1:4]; tries = int(sys.argv[4]) if len(sys.argv) > 4 else 60
e = Emu(cue); e.run(5); e.load(D + sin); e.run(10)
def low():
    w, h, pitch, d = e.frame
    return zlib.crc32(d[150 * pitch:228 * pitch])
random.seed(1); base = low(); seen = set(); n = 0
for t in range(tries):
    for _ in range(random.randint(1, 5)): e.run(random.choice([12, 24, 40]), random.choice(['UP', 'DOWN', 'LEFT', 'RIGHT'])); e.run(12)
    base = low(); e.tap('O', 4, 50)
    if low() != base:
        h = low()
        if h not in seen:
            seen.add(h); e.shot(D + f'shots/{prefix}{n}.png'); e.save(D + f'{prefix}{n}.st'); n += 1
        e.load(D + sin); e.run(5)   # restart from the room; the RNG keeps advancing so walks differ
print('hits', n)
