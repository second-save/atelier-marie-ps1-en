"""record.py <cue> <state_in|-> <out.mp4> cmd...  like play.py but records video+audio; extra cmd rec:0|1 pauses/resumes recording"""
import sys, subprocess, ctypes as C, os; sys.path.insert(0, './tools')
import emu as E
from emu import Emu
cue, sin, out, cmds = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4:]
e = Emu(cue); rec = [True]; pcm = open(out + '.pcm', 'wb'); ff = [None]
AUDB = C.CFUNCTYPE(C.c_size_t, C.POINTER(C.c_int16), C.c_size_t)
def aud(d, n):
    if rec[0]: pcm.write(C.string_at(d, n * 4))
    return n
cb = AUDB(aud); e.lib.retro_set_audio_sample_batch(cb)
def run(n, *b):
    for _ in range(n):
        e.run(1, *b)
        if not rec[0]: continue
        w, h, pitch, d = e.frame
        if ff[0] is None:
            w, h = 350, 240   # core output for the 320-wide mode incl. overscan; shown at 4:3
            ff[0] = (w, h, subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr0', '-s', f'{w}x{h}', '-r', '60000/1001', '-i', '-',
                                             '-c:v', 'libx264', '-qp', '0', '-preset', 'ultrafast', out + '.v.mkv'], stdin=subprocess.PIPE))
        w, h, pitch, d = e.frame   # other video modes (logos) become black frames so audio stays in sync
        ff[0][2].stdin.write(b''.join(d[y * pitch:y * pitch + w * 4] for y in range(h)) if (w, h) == ff[0][:2] else bytes(350 * 240 * 4))
rec[0] = False; run(5)
if sin != '-': e.load('./emu/' + sin)
rec[0] = True
for c in cmds:
    p = c.split(':')
    if p[0] == 'rec': rec[0] = p[1] == '1'
    elif p[0] == 'run': run(int(p[1]))
    elif p[0] == 'tap': run(4, p[1]); run(int(p[2]) if len(p) > 2 else 30)
    elif p[0] == 'hold': run(int(p[2]), p[1])
ff[0][2].stdin.close(); ff[0][2].wait(); pcm.close()
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', out + '.v.mkv', '-f', 's16le', '-ar', '44100', '-ac', '2', '-i', out + '.pcm', '-c:v', 'copy', '-c:a', 'flac', out], check=True)
os.remove(out + '.pcm'); os.remove(out + '.v.mkv')
