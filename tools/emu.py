"""Headless libretro frontend (Beetle PSX) for scripted testing: frames, input, screenshots, states, RAM."""
import ctypes as C, os, struct, zlib
ROOT = '.'
BTN = dict(X=0, SQUARE=1, SELECT=2, START=3, UP=4, DOWN=5, LEFT=6, RIGHT=7, O=8, TRI=9, L1=10, R1=11, L2=12, R2=13)

class GameInfo(C.Structure):
    _fields_ = [('path', C.c_char_p), ('data', C.c_void_p), ('size', C.c_size_t), ('meta', C.c_char_p)]

class Emu:
    def __init__(self, cue, core=ROOT + '/emu/dl/mednafen_psx_libretro.dylib'):
        self.lib = L = C.CDLL(core)
        self.frame = None; self.pressed = set(); self.frames = 0
        self._sys = C.create_string_buffer((ROOT + '/emu/system').encode())
        ENV = C.CFUNCTYPE(C.c_bool, C.c_uint, C.c_void_p)
        VID = C.CFUNCTYPE(None, C.c_void_p, C.c_uint, C.c_uint, C.c_size_t)
        AUD = C.CFUNCTYPE(None, C.c_int16, C.c_int16)
        AUDB = C.CFUNCTYPE(C.c_size_t, C.c_void_p, C.c_size_t)
        POLL = C.CFUNCTYPE(None)
        INP = C.CFUNCTYPE(C.c_int16, C.c_uint, C.c_uint, C.c_uint, C.c_uint)
        def env(cmd, data):
            cmd &= 0xffff
            if cmd in (9, 31):   # system / save directory
                C.cast(data, C.POINTER(C.c_char_p))[0] = C.cast(self._sys, C.c_char_p); return True
            if cmd == 10: return True   # pixel format (XRGB8888 expected)
            if cmd == 3: C.cast(data, C.POINTER(C.c_bool))[0] = True; return True
            return False
        def vid(data, w, h, pitch):
            if data: self.frame = (w, h, pitch, C.string_at(data, pitch * h))
        def inp(port, dev, idx, bid):
            if port == 0 and dev == 1: return 1 if bid in self.pressed else 0
            return 0
        self._cbs = (ENV(env), VID(vid), AUD(lambda l, r: None), AUDB(lambda d, n: n), POLL(lambda: None), INP(inp))
        L.retro_set_environment(self._cbs[0]); L.retro_init()
        L.retro_set_video_refresh(self._cbs[1]); L.retro_set_audio_sample(self._cbs[2])
        L.retro_set_audio_sample_batch(self._cbs[3]); L.retro_set_input_poll(self._cbs[4]); L.retro_set_input_state(self._cbs[5])
        gi = GameInfo(cue.encode(), None, 0, None)
        L.retro_load_game.argtypes = [C.POINTER(GameInfo)]; L.retro_load_game.restype = C.c_bool
        assert L.retro_load_game(C.byref(gi)), 'load failed'
        L.retro_get_memory_data.restype = C.c_void_p; L.retro_get_memory_size.restype = C.c_size_t
        self.ram = (C.c_ubyte * 0x200000).from_address(L.retro_get_memory_data(2))
    def run(self, n=1, *buttons):
        self.pressed = {BTN[b] for b in buttons}
        for _ in range(n): self.lib.retro_run(); self.frames += 1
        self.pressed = set()
    def tap(self, button, hold=4, wait=20):
        self.run(hold, button); self.run(wait)
    def shot(self, path):
        w, h, pitch, d = self.frame
        raw = b''.join(b'\0' + bytes(b for x in range(w) for b in (d[y*pitch+x*4+2], d[y*pitch+x*4+1], d[y*pitch+x*4])) for y in range(h))
        ch = lambda t, b: struct.pack('>I', len(b)) + t + b + struct.pack('>I', zlib.crc32(t + b))
        open(path, 'wb').write(b'\x89PNG\r\n\x1a\n' + ch(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, 2, 0, 0, 0)) + ch(b'IDAT', zlib.compress(raw)) + ch(b'IEND', b''))
    def save(self, path):
        self.lib.retro_serialize_size.restype = C.c_size_t
        n = self.lib.retro_serialize_size(); buf = C.create_string_buffer(n)
        self.lib.retro_serialize.argtypes = [C.c_void_p, C.c_size_t]; self.lib.retro_serialize.restype = C.c_bool
        assert self.lib.retro_serialize(buf, n); open(path, 'wb').write(buf.raw)
    def load(self, path):
        d = open(path, 'rb').read(); self.lib.retro_unserialize.argtypes = [C.c_void_p, C.c_size_t]; self.lib.retro_unserialize.restype = C.c_bool
        assert self.lib.retro_unserialize(d, len(d))
    def r32(self, a): return struct.unpack_from('<I', bytes(self.ram[(a & 0x1fffff):(a & 0x1fffff) + 4]))[0]
    def mem(self, a, n): return bytes(self.ram[(a & 0x1fffff):(a & 0x1fffff) + n])
    def poke(self, a, b):
        a &= 0x1fffff
        for i, v in enumerate(b): self.ram[a + i] = v
