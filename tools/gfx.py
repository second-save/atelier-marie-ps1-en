"""Redraw graphic text in English. Each edit function gets PIL 'P' images of an archive and modifies them in place.
Run: gfx.py  -> writes build/files/<path> (repacked archives) and gfx/new/*.png previews."""
import sys, os, struct, json
ROOT = '.'; sys.path.insert(0, ROOT + '/tools')
import ctm
from PIL import Image, ImageFont, ImageDraw, ImageChops
FD = '/System/Library/Fonts/Supplemental/'
F = dict(tahoma=FD + 'Tahoma.ttf', tahomab=FD + 'Tahoma Bold.ttf', narrowb=FD + 'Arial Narrow Bold.ttf', narrow=FD + 'Arial Narrow.ttf',
         narrowbi=FD + 'Arial Narrow Bold Italic.ttf', arialb=FD + 'Arial Bold.ttf', georgia=FD + 'Georgia.ttf', georgiab=FD + 'Georgia Bold.ttf',
         georgiabi=FD + 'Georgia Bold Italic.ttf', verdanab=FD + 'Verdana Bold.ttf', trebb=FD + 'Trebuchet MS Bold.ttf', arial=FD + 'Arial.ttf')
_fc = {}
def font(name, size):
    if (name, size) not in _fc: _fc[name, size] = ImageFont.truetype(F[name], size, layout_engine=ImageFont.Layout.BASIC)
    return _fc[name, size]
def mask(text, fnt, size):
    f = font(fnt, size); w = int(f.getlength(text)) + 8
    im = Image.new('1', (w, size * 2), 0); d = ImageDraw.Draw(im); d.fontmode = '1'; d.text((2, 2), text, 1, font=f)
    bb = im.getbbox()
    return im.crop((bb[0], 0, bb[2], size * 2)) if bb else im.crop((0, 0, 1, 1))
def text(im, x, y, s, fnt='tahoma', size=11, fill=1, outline=None, shadow=None, align='l', w=None, maxw=None):
    """draw s at (x,y) top-left (or centred/right within width w); returns drawn width. Shrinks font if wider than maxw."""
    m = mask(s, fnt, size)
    while maxw and m.width > maxw and size > 7: size -= 1; m = mask(s, fnt, size)
    if maxw and m.width > maxw: print('  !! too wide:', repr(s), m.width, '>', maxw)
    if align == 'c': x += (w - m.width) // 2
    elif align == 'r': x += w - m.width
    px = im.load(); mp = m.load()
    pts = [(i, j) for j in range(m.height) for i in range(m.width) if mp[i, j]]
    def put(i, j, c):
        if 0 <= x + i < im.width and 0 <= y + j < im.height: px[x + i, y + j] = c
    if shadow is not None:
        for i, j in pts: put(i + 1, j + 1, shadow)
    if outline is not None:
        for i, j in pts:
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1): put(i + dx, j + dy, outline)
    for i, j in pts: put(i, j, fill)
    return m.width
def rect(im, x0, y0, x1, y1, c): ImageDraw.Draw(im).rectangle((x0, y0, x1 - 1, y1 - 1), fill=c)

def from_image(t, im):
    """write P image pixels back into decoded CTM dict"""
    x, y, w, h, data, stride = t['img']; mode = t['flag'] & 7; raw = im.tobytes()
    if mode == 0: raw = bytes(raw[i] | (raw[i + 1] << 4) for i in range(0, len(raw), 2))
    assert len(raw) == len(data[:len(raw)]) and len(raw) <= len(data), (len(raw), len(data))
    t['img'] = (x, y, w, h, raw + data[len(raw):], stride)

EDITS = {}   # 'BOOT/MAIN.ARC' -> {index: function(im)}
def edit(path, idx):
    def deco(fn):
        prev = EDITS.setdefault(path, {}).get(idx)  # several edits of one image run in order
        EDITS[path][idx] = (lambda im: (prev(im), fn(im))) if prev else fn; return fn
    return deco

NAMES = [['Marlone', 'Schia', 'Enderk', 'Kirie', 'Prince', 'Ingrid', 'Drnie', 'Kreis', 'Pox', 'Ruven', 'Hallesch', 'Kugel', 'Schwalbe'],
         ['Natalie', 'Myu', 'Elder', 'Owner', 'Lady', 'Adventurer', 'Child', 'Man ???', 'Lady ???', 'Elder ???', 'Glasses Man', 'Bandit', 'Tavern'],
         ['Der Himmel', 'Patet', 'Picke', 'Spectator A', 'Spectator B']]
@edit('BOOT/MAIN.ARC', 2)
def names(im):
    for c, col in enumerate(NAMES):
        for r, n in enumerate(col):
            rect(im, c * 80, r * 16, c * 80 + 64, r * 16 + 16, 0)
            text(im, c * 80 + 1, r * 16 + 2, n, 'tahomab', 11, fill=9, shadow=3, maxw=62)

def reword(im, box, bg, s, fnt, size, fill=None, **kw):
    """replace the text found in box (non-bg pixels) by s, centred on the old text's bbox"""
    import collections
    reg = im.crop(box); px = reg.load()
    pts = [(x, y) for y in range(reg.height) for x in range(reg.width) if px[x, y] != bg]
    if fill is None: fill = collections.Counter(px[p] for p in pts).most_common(1)[0][0]
    cx = box[0] + (min(p[0] for p in pts) + max(p[0] for p in pts) + 1) // 2; top = box[1] + min(p[1] for p in pts); bot = box[1] + max(p[1] for p in pts)
    rect(im, *box, bg)
    m = mask(s, fnt, size); bb = m.getbbox()
    y = (top + bot + 1) // 2 - (bb[1] + bb[3]) // 2
    while m.width > box[2] - box[0] - 1 and size > 7: size -= 1; m = mask(s, fnt, size)
    text(im, cx - m.width // 2, y, s, fnt, size, fill=fill, **kw)

@edit('BOOT/MAIN.ARC', 3)
def menu(im):
    words = ['Status', 'Items', 'Schedule', 'System']
    for (y0, y1), w in zip([(17, 35), (35, 52), (52, 68), (68, 86)], words): reword(im, (124, y0, 213, y1), 10, w, 'georgiab', 14)
    for i, w in enumerate(words): reword(im, (112, 96 + 16 * i, 200, 112 + 16 * i), 0, w, 'georgiab', 14)

@edit('BOOT/MAIN.ARC', 1)
def status(im):
    labs = [['P.Atk', 'P.Def', 'M.Atk', 'M.Def'], ['Speed', 'Fatigue', 'EXP', 'Know.'], ['Fame', 'Friend']]
    for c, col in enumerate(labs):
        for r, w in enumerate(col): reword(im, (104 + 48 * c, 16 * r, 152 + 48 * c, 16 * r + 16), 0, w, 'tahomab', 11, fill=1, shadow=11)
    rect(im, 4, 26, 47, 33, 14); text(im, 3, 24, 'STATUS', 'tahomab', 10, fill=8, align='c', w=46)

OPENING = ["Light and darkness, order and chaos...", "And so,", "there was a world of swords and magic.", "A world where legendary heroes",
           "and apocalyptic monsters", "clashed in furious battle...", "Now the fate of that world was", "about to be placed in the hands",
           "of the chosen few.", "But...", "Such heroic tales", "are best left to them.", "To most people in the world,", "heroes and monsters mean nothing.",
           "Protecting what they can,", "living in peace today...", "That is enough for everyone."]
@edit('BOOT/OPENING.ARC', 5)
def opening(im):
    pal = im.getpalette(); bright = max(range(16), key=lambda i: sum(pal[i * 3:i * 3 + 3])); px = im.load()
    occ = [any(px[x, y] for x in range(im.width)) for y in range(im.height)] + [False]
    runs = [y for y in range(im.height) if occ[y] and not (y and occ[y - 1])]
    assert len(runs) == len(OPENING), runs
    rect(im, 0, 0, im.width, im.height, 0)
    for y, s in zip(runs, OPENING): text(im, 0, y - 3, s, 'tahoma', 11, fill=bright, align='c', w=im.width, maxw=im.width - 2)

@edit('BOOT/OPENING.ARC', 2)
def title(im):
    import collections
    pal = im.getpalette(); px = im.load(); rgb = lambda i: pal[i * 3:i * 3 + 3]
    cream = lambda i: rgb(i)[0] > 180 and rgb(i)[1] > 160 and rgb(i)[2] > 100
    band = [(x, y) for x in range(20, 124) for y in range(149, 171)]
    red = collections.Counter(px[p] for p in band if rgb(px[p])[0] > 100 and rgb(px[p])[1] < 80).most_common(1)[0][0]
    cr = collections.Counter(px[p] for p in band if cream(px[p])).most_common(1)[0][0]
    for p in band:
        if cream(px[p]) or (rgb(px[p])[2] > 90 and rgb(px[p])[0] > 150): px[p] = red
    s = "Marie's Atelier"; x = 72 - sum(mask(c, 'georgiab', 12).width + 1 if c != ' ' else 4 for c in s) // 2
    for c in s:
        if c == ' ': x += 4; continue
        m = mask(c, 'georgiab', 12); dy = round(5 * ((x + m.width / 2 - 72) / 50) ** 2)
        text(im, x, 149 + dy, c, 'georgiab', 12, fill=cr); x += m.width + 1

def page(im, rows, fnt='tahomab', size=11, light=False, x0=0, x1=None, rh=16):
    """line-per-row text textures: rows = {row: text | (text, x_limit)}"""
    import collections
    pal = im.getpalette(); lum = lambda i: sum(pal[i * 3:i * 3 + 3]); px = im.load(); n = len(pal) // 3
    for r, s in rows.items():
        lim = x1 or im.width
        if isinstance(s, tuple): s, lim = s
        y = r * rh; cnt = collections.Counter(px[x, yy] for yy in range(y, y + rh) for x in range(x0, lim))
        bg = cnt.most_common(1)[0][0]
        fill = (max if light else min)((i for i in cnt if i != bg), key=lum, default=1)
        rect(im, x0, y, lim, y + rh, bg)
        lead = len(s) - len(s.lstrip(' ')); text(im, x0 + 1 + lead * 6, y + 1, s.strip(), fnt, size, fill=fill, maxw=lim - x0 - 2 - lead * 6)

PAGES = {
 ('GAME/KAZE.ARC', 5): ["Marie", "found an Apple of Youth", "on a tree!", "But then,", "a strong north wind", "suddenly began to blow!!", "Don't get blown away:",
    "make your way", "to the apple tree!!", "The wind blows from the right.", "Mash the O button to move Marie", "forward.", "Dodge the rolling obstacles",
    "by jumping with the", "Square button."],
 ('GAME/KAZE.ARC', 6): ["You can take one apple at a time,", "but within the 3-minute limit", "you may try up to three times.", "Marie got", "an Apple of Youth.",
    "Marie couldn't get", "a single Apple of Youth.", "Apple of Youth"],
 ('GAME/KUMA.ARC', 4): ["The Golden Salmon", "that Marie worked so hard", "to get", "was stolen by forest bears!!", "While the bears are asleep,", "take the Golden Salmon back",
    "from the treasure chest!!", "Use only the D-pad.", "Move Marie", "to the treasure chests.", "There are six bears.", "One of their chests holds", "the Golden Salmon."],
 ('GAME/NEZUMI.ARC', 4): [("The cheese you", 128), ("made was", 62), ("stolen by mice!", 144), ("Catch them within", 144), "the time limit!!", "Use only the D-pad.",
    "Move Marie around to catch", "the mice.", "You can push the items.", "Use them to block", "the mice's path.", "Marie got back", "all of the cheese.",
    "A little of it got eaten.", "All of it got eaten.", "Shario Cheese"],
 ('GAME/SUIMA.ARC', 4): ["Suddenly,", "Marie was struck by", "terrible drowsiness!", "But if she falls asleep,", "her synthesis is ruined!!", "Don't get caught by the Sandman:",
    "within the time limit,", "collect all the panels", "that spell", "TIME TAB(let)!", "Use only the D-pad.", "Move Marie to collect", "the panels.",
    "Some panels don't belong to the", "name. Take one and it's a foul:", "you must start over."],
 ('GAME/PUNI.ARC', 6): ["A Gold Puni appeared!!", '"I am Gold Puni, king of Punis!!"', '"Defeat me, and I shall', ' grant you treasure!!"', "Move Marie left and right with the",
    "D-pad. Squash the fallen Punis", "with the hammer (O button).", "But!! Getting hit by a falling Puni", "or bomb is a miss!!, and you", "lose one heart.",
    "Marie can only miss three times,", "so be careful.", "The time limit is 3 minutes."],
}
for (path, idx), lines in PAGES.items():
    edit(path, idx)(lambda im, lines=lines: page(im, dict(enumerate(lines))))
@edit('GAME/KUMA.ARC', 5)
def kuma5(im):
    page(im, dict(enumerate(["The time limit is 3 minutes.", "If a bear catches you,", "you start over, so beware!!", "Marie took back", "       the Golden Salmon.",
                             "The Golden Salmon", "       was taken away."])), light=True)

def bub(im, box, s, fnt='tahomab', size=12, **kw):
    """retext a speech bubble/banner: box = interior holding the old text"""
    import collections
    bg = collections.Counter(im.crop(box).tobytes()).most_common(1)[0][0]
    reword(im, box, bg, s, fnt, size, **kw)

HOWTO = 'How to Play'
BUBBLES = {
 ('GAME/KAZE.ARC', 3): [((58, 154, 196, 167), HOWTO), ((2, 196, 126, 220), 'Got an apple!'), ((4, 228, 124, 252), "Time's up!!"), ((132, 228, 252, 252), 'Try again!!')],
 ('GAME/KAZE.ARC', 4): [((74, 14, 146, 44), 'Mash O to\nadvance!!'), ((166, 0, 228, 13), 'Jump!!')],
 ('GAME/KUMA.ARC', 3): [((132, 4, 252, 28), "T-time's up?!"), ((132, 36, 252, 60), 'Not in here...'), ((132, 68, 252, 92), 'Found it!!'), ((132, 100, 252, 124), 'Start over!!'),
                        ((129, 130, 202, 149), 'Eeek!!'), ((106, 161, 246, 176), HOWTO)],
 ('GAME/NEZUMI.ARC', 3): [((4, 148, 124, 172), 'Gotcha!!'), ((4, 180, 124, 204), "T-time's up?!"), ((110, 210, 250, 224), HOWTO)],
 ('GAME/PUNI.ARC', 3): [((8, 123, 152, 137), HOWTO)],
 ('GAME/SUIMA.ARC', 3): [((84, 146, 222, 159), HOWTO), ((4, 180, 124, 204), 'Complete!!'), ((132, 180, 252, 204), 'Foul!!'), ((4, 212, 124, 236), "T-time's up?!"),
                         ((132, 212, 252, 236), 'Start over!!'), ((192, 80, 226, 96), 'Foul!')],
 ('GAME/PUNI.ARC', 5): [((0, 0, 86, 40), 'D-pad:\nmove'), ((86, 0, 170, 32), 'O button:\nhammer!!'), ((168, 40, 200, 56), 'Puni'), ((200, 52, 256, 68), 'Bomb'),
                        ((4, 132, 124, 160), "T-time's up?!"), ((132, 132, 252, 160), 'Yay!!')],
}
for (path, idx), items in BUBBLES.items():
    def f(im, items=items):
        for box, s in items:
            if '\n' in s:
                import collections
                cnt = collections.Counter(im.crop(box).tobytes()).most_common(2); rect(im, *box, cnt[0][0])
                for i, l in enumerate(s.split('\n')): text(im, box[0] + 2, box[1] + 2 + i * 13, l, 'tahomab', 11, fill=cnt[1][0])
            else: bub(im, box, s)
    edit(path, idx)(f)
@edit('GAME/PUNI.ARC', 5)
def puni5(im):
    pal = im.getpalette(); px = im.load(); used = {px[x, y] for y in range(169, 250) for x in range(256)} - {0}
    fill = max(used, key=lambda i: sum(pal[i * 3:i * 3 + 3])); rect(im, 0, 168, 256, 250, 0)
    for i, l in enumerate(['Marie splendidly', '    defeated the Gold Puni!!', 'Marie could not', '    defeat the Gold Puni...', 'Silver won:']):
        text(im, 1 + 6 * (len(l) - len(l.lstrip())), 170 + 16 * i, l.strip(), 'tahomab', 11, fill=fill, maxw=102 if i == 4 else 250)

@edit('GAME/SUIMA.ARC', 3)
def tiles(im):
    import collections
    for i, c in enumerate('TIMETABXQZ?'):
        x, y = (i * 16, 128) if i < 3 else ((i - 3) * 16, 144) if i < 7 else ((i - 7) * 16, 160)
        cnt = collections.Counter(im.crop((x + 2, y + 2, x + 14, y + 14)).tobytes()).most_common(2)
        rect(im, x + 2, y + 2, x + 14, y + 14, cnt[0][0]); text(im, x, y + 1, c, 'tahomab', 11, fill=cnt[1][0], align='c', w=16)

def aatext(im, box, lines, fnt='tahoma', size=9, align='c', valign='c', lh=None, clear=True):
    """antialiased text for textures whose palette is an intensity ramp (index ~ coverage); shrinks to fit the box"""
    from PIL import ImageFont
    if isinstance(lines, str): lines = [lines]
    W, H = box[2] - box[0], box[3] - box[1]
    while True:
        f = ImageFont.truetype(font(fnt, 10).path, size)
        if max(f.getlength(l) for l in lines) <= W or size <= 6: break
        size -= 0.5
    a, d = f.getmetrics(); lh = lh or H // len(lines)
    if clear: rect(im, *box, 0)
    # one canvas for the whole box so a descender may run into the next line's rows
    m = Image.new('L', (W, H), 0); dr = ImageDraw.Draw(m)
    for n, l in enumerate(lines):
        w = min(W, int(f.getlength(l) + 0.99)); x = {'l': 0, 'c': (W - w) // 2, 'r': W - w}[align]
        y = n * lh + (lh - 2 - a if valign == 't' else (lh - (a + d) + 1) // 2)
        dr.text((x, y), l, 255, font=f)
    px = im.load(); mp = m.load()
    for j in range(H):
        for i in range(W):
            v = (mp[i, j] * 15 + 127) // 255
            if v >= 3: px[box[0] + i, box[1] + j] = v

def wrap2(s, f, W):
    """split a name over at most two lines at the most balanced space"""
    if f.getlength(s) <= W or ' ' not in s: return [s]
    ws = s.split(' '); cands = [(' '.join(ws[:i]), ' '.join(ws[i:])) for i in range(1, len(ws))]
    return list(min(cands, key=lambda c: max(f.getlength(c[0]), f.getlength(c[1]))))

ITEMS = [e[1] for e in __import__('json').load(open(ROOT + '/build/items.json'))][:100]
@edit('ITEM/ZUKAN.ARC', 1)
def zukan1(im):
    for i, n in enumerate(ITEMS[:42]): aatext(im, (i // 14 * 84, 80 + i % 14 * 12, i // 14 * 84 + 84, 92 + i % 14 * 12), n, 'georgiab', 10)
    rect(im, 150, 66, 240, 80, 0)
    for box, ls in [((72, 24, 122, 44), ['Required', 'Materials']), ((122, 24, 172, 44), ['Required', 'Tools']), ((72, 45, 122, 54), ['Target']),
                    ((122, 45, 172, 54), ['Cost']), ((172, 44, 212, 66), ['Takes', 'Days'])]:
        aatext(im, box, ls, 'tahomab', 9, align='l')
@edit('ITEM/ZUKAN.ARC', 2)
def zukan2(im):
    for i, n in enumerate(ITEMS[42:], 42): aatext(im, ((i - 42) // 21 * 84, i % 21 * 12, (i - 42) // 21 * 84 + 84, i % 21 * 12 + 12), n, 'georgiab', 10)
def mk(base):
    def f(im):
        from PIL import ImageFont
        for i, n in enumerate(ITEMS[base:base + 64]):
            box = (i // 16 * 56, i % 16 * 16, i // 16 * 56 + 56, i % 16 * 16 + 16)
            ls = wrap2(n, ImageFont.truetype(font('tahoma', 10).path, 9), 55)
            aatext(im, box, ls, 'tahoma', 9 if len(ls) == 1 else 8, align='l', valign='t', lh=8 if len(ls) == 2 else 11)
    return f
edit('ITEM/ITEM_MK.ARC', 2)(mk(0)); edit('ITEM/ITEM_MK.ARC', 3)(mk(64))

def main():
    os.makedirs(ROOT + '/gfx/new', exist_ok=True)
    for path, eds in EDITS.items():
        d = open(ROOT + '/extracted/' + path, 'rb').read(); arc = d[:4] == b'ar01'
        ents = ctm.arc_unpack(d) if arc else [d]
        for i, fn in eds.items():
            t = ctm.ctm_decode(ents[i]); im = ctm.to_image(t); fn(im); from_image(t, im)
            im.save(f"{ROOT}/gfx/new/{path.replace('/', '_')}.{i:02d}.png")
            new = ctm.ctm_encode(t); tail = ents[i][t['end']:]
            ents[i] = new + tail
        out = ctm.arc_pack(ents) if arc else ents[0]
        cap = (len(d) + 2047) // 2048 * 2048
        print(path, len(d), '->', len(out), 'OK' if len(out) <= cap else '!!! TOO BIG')
        p = ROOT + '/build/files/' + path; os.makedirs(os.path.dirname(p), exist_ok=True); open(p, 'wb').write(out)
if __name__ == '__main__': main()
