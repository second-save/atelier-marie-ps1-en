"""Translate END/ENDINGn.EXE: staff-roll texture + its sprite table, and the ending narration image -> build/files/END/"""
import struct, os, sys, math
sys.path.insert(0, os.path.dirname(__file__))
import endimg, gfx
from PIL import Image, ImageFont
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CREDITS = ['CAST', 'Haruna Ikezawa', 'Tsumugi Osawa', 'Run Sasaki', 'Mami Kingetsu', 'Taeko Shiraishi', 'Midori Komatsu', 'Yukari Kanzaki', 'Jurota Kosugi',
           'Takehito Koyasu', 'Fumihiko Tachiki', 'Yasuo Muramatsu', 'STAFF', 'Producer', 'Tadanobu Inoue', 'Director', 'Toshiharu Yamanishi', 'Planning',
           'Shinichi Yoshiike', 'Programming', 'Yuji Higuchi', 'Kenichi Takanashi', 'Yoichi Nakayama', 'Graphics', 'Izuho Tajiri', 'Kenta Kudo', 'Sound',
           'Toshiharu Yamanishi', 'Daisuke Achiwa', 'Publicity', 'Minako Kasuga', 'Character Design', 'Kohime Ohse', 'Production Support', 'Casting', "Radon'86",
           'Voice Director', 'Junko Araki', 'Title Logo', 'Aspect Co., Ltd.', 'Masato Ito', 'Graphics', 'Winds Co., Ltd.', 'Daisuke Fukuda', 'Masanori Sakurai',
           'Kanae Yamada', 'Yukiko Kono', 'Planning & Production', None, None]
NARR = {
 1: ["Schia kept waiting for Marlone, the girl who had set off with only the clothes on her back, just as on the day she first came here from her home village...",
     "Rumors of all kinds drift in on the wind. A tale of a girl who saved a village from a plague; a tale of a brave girl who felled a fearsome demon with a mysterious power...",
     "Every day Schia wonders: where is Marie now, and what is she doing? But no one knows. All Schia can do is wait,",
     "dreaming of the day Marie comes home smiling."],
 2: ["There once was a girl who came from the countryside to become an alchemist.",
     "Her name was Marlone. Tomboyish and scatterbrained, her nature turned her, before anyone knew it, not into an alchemist but into what people call a warrior, an adventurer.",
     "Marlone, who defeated the demon and saved the town. She will go on causing commotion long after this. But that is another story.",
     "This is one ending for Marlone, the girl who kept the whole town in an uproar."],
 3: ["Marlone, the girl who always sat at the very bottom of the Academy. Yet in the short span of five years she worked a miracle, rising to the Academy's highest level.",
     "The Meister rank overflows with students so gifted they surpass their teachers. Marlone's name now stands among them. Having only just joined the laboratory, she is at the bottom of the class once more. But only at first. She will surely climb to the top there too.",
     "After all, she is no longer the Marlone she used to be."],
 4: ["Marlone, the girl who made the Sage's Stone and found herself on an unexpected path: that of a teacher.",
     "She had barely managed to graduate, and never imagined she would end up on the teaching side. Naturally, she is full of worries.",
     "But she has her smile and her grit. She will do her best, with her own mentor, Ingrid, as her goal, hoping one day to be a teacher every bit as wonderful.",
     "Though it looks like standing shoulder to shoulder with Ingrid will take a while yet."],
 5: ["There once was a girl who came from the countryside to become an alchemist.",
     "Her name was Marlone. Tomboyish and scatterbrained, she was ill-suited to the delicate work of alchemy. But with her smile and her grit, she finally passed the graduation exam everyone had called impossible.",
     "With Schia's help, she opens a shop that is truly her own. Whether it will go well, no one can say.",
     "Today, as ever, she keeps doing her best with a smile."],
 6: ["That day, a record-breaking downpour fell on Salburg. Mixed with the pounding of the rain, a woman's screams and angry shouts echoed through the town. It was an uproar beyond all reason.",
     "The Royal Knights were forced to scramble, fearing a surprise attack by the neighboring Kingdom of Domheit under cover of the rain, and homes with women and children bolted their shutters and did not show their faces for three days and nights.",
     "At the Academy, a young man happened to witness the tragedy. He is said to have spoken of it later in few words: \"I saw something more terrifying than any savage monster. That sight will never leave my mind as long as I live...\""],
}
def credits_tex(im, table):
    """repack the 256x256 names texture; returns the new 50-entry table"""
    f = ImageFont.truetype(gfx.F['tahoma'], 10); keep = {i: im.crop((t[2], t[3], t[2] + t[4], t[3] + t[5])) for i, t in enumerate(table) if CREDITS[i] is None}
    gfx.rect(im, 0, 0, 256, 256, 0)
    for i, c in keep.items(): im.paste(c, (table[i][2], table[i][3]))
    segs = [[v, 0, 256] for v in range(0, 216, 12)] + [[216, 0, 60], [216, 176, 256], [228, 0, 112], [240, 0, 112]]  # free strips around the kept logo/(C) sprites
    placed = {}; new = []
    for i, (x, y, u, v, w, h) in enumerate(table):
        s = CREDITS[i]
        if s is None: new.append((x, y, u, v, w, h)); continue
        if s not in placed:
            sw = math.ceil(f.getlength(s)) + 2; seg = next(g for g in segs if g[2] - g[1] >= sw)
            placed[s] = (seg[1], seg[0], sw); gfx.aatext(im, (seg[1], seg[0], seg[1] + sw, seg[0] + 12), s, 'tahoma', 10, align='l', clear=False); seg[1] += sw
        u2, v2, w2 = placed[s]; label = x + w <= 192          # original labels end at x=190, names start at x=230
        new.append((156 - w2 // 2 if i in (0, 12, 33, 47) else (150 - w2) if label else 162, y, u2, v2, w2, 12))
    return new
def narration(im, paras):
    for size, lh, gap in [(11, 12, 12), (11, 12, 6), (10, 11, 8), (10, 11, 4), (9, 10, 4), (9, 10, 0)]:
        f = gfx.font('tahoma', size); lines = []
        for p in paras:
            cur = ''
            for w in p.split(' '):
                if cur and f.getlength(cur + ' ' + w) > im.width - 4: lines.append(cur); cur = w
                else: cur = (cur + ' ' + w) if cur else w
            lines += [cur, None]
        lines.pop()
        if sum(gap if l is None else lh for l in lines) <= im.height - 3: break
    else: raise SystemExit('narration does not fit')
    gfx.rect(im, 0, 0, im.width, im.height, 0); y = 0
    for l in lines:
        if l is None: y += gap; continue
        gfx.text(im, 2, y - 1, l, 'tahoma', size, fill=1); y += lh
def main():
    os.makedirs(ROOT + '/build/files/END', exist_ok=True)
    for n in range(1, 7):
        d = open(f'{ROOT}/extracted/END/ENDING{n}.EXE', 'rb').read(); bs = endimg.blocks(d)
        # staff roll
        to = d.find(struct.pack('<hhBBBB', 142, 26, 0, 0, 48, 12)); table = [struct.unpack_from('<hhBBBB', d, to + i * 8) for i in range(50)]
        _, raw = endimg.dec(d, bs[0]); im, info = endimg.tim(raw)
        new = credits_tex(im, table); im.convert('RGB').save(f'{ROOT}/gfx/end/new_credits.png')
        d = endimg.pack(d, bs[0], endimg.put_pixels(raw, info, im))
        d = d[:to] + b''.join(struct.pack('<hhBBBB', *t) for t in new) + d[to + 400:]
        # narration
        _, raw = endimg.dec(d, bs[-1]); im, info = endimg.tim(raw); assert im.size == (240, 168)
        narration(im, NARR[n]); im.convert('RGB').save(f'{ROOT}/gfx/end/new_narr{n}.png')
        d = endimg.pack(d, bs[-1], endimg.put_pixels(raw, info, im))
        open(f'{ROOT}/build/files/END/ENDING{n}.EXE', 'wb').write(d); print('ENDING', n, 'ok')
if __name__ == '__main__': main()
