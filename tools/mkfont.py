"""Rasterize a hinted TTF into a 1bpp proportional font: font.json {char: [width, rows[13]]} + preview."""
import sys, json
from PIL import Image, ImageFont, ImageDraw
path, size, yoff = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
f = ImageFont.truetype(path, size, layout_engine=ImageFont.Layout.BASIC)
H = 13; font = {}
for c in range(0x20, 0x7f):
    ch = chr(c)
    im = Image.new('1', (24, 24), 0); dr = ImageDraw.Draw(im); dr.fontmode = '1'
    dr.text((4, yoff), ch, 1, font=f)
    adv = round(f.getlength(ch))
    px = im.load()
    xs = [x for x in range(24) for y in range(24) if px[x, y]]
    left = min(xs) if xs else 4
    left = min(left, 4)                      # keep bearing but never negative
    w = max(adv, (max(xs) - left + 2) if xs else adv)
    rows = [sum((1 << (15 - (x - left))) for x in range(left, left + 16) if px[x, y]) for y in range(H)]
    assert not any(px[x, y] for x in range(24) for y in range(H, 24)), ch
    font[ch] = [w, rows]
json.dump(font, open('build/font.json', 'w'))
def render(text, scale=3):
    w = sum(font[c][0] for c in text); im = Image.new('L', (w + 2, H), 0); x = 0
    for c in text:
        for y, r in enumerate(font[c][1]):
            for b in range(16):
                if r & (0x8000 >> b): im.putpixel((x + b, y), 255)
        x += font[c][0]
    return im
lines = ['Listen well. Your grades are the worst', 'in the history of the Academy, Marlone.', 'ABCDEFGHIJKLMNOPQRSTUVWXYZ 0123456789', 'abcdefghijklmnopqrstuvwxyz !?.,:;\'"()-+/%&*', 'Ingrid: "You have five years and a workshop."']
ims = [render(l) for l in lines]
sheet = Image.new('L', (max(i.width for i in ims), 14 * len(ims)), 0)
for i, im in enumerate(ims): sheet.paste(im, (0, i * 14))
sheet = sheet.resize((sheet.width * 3, sheet.height * 3), Image.NEAREST); sheet.save('build/font_preview.png')
print([ (l, sum(font[c][0] for c in l)) for l in lines[:2]])
