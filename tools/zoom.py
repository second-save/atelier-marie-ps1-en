"""zoom.py <png> <out> [x0 y0 x1 y1] [scale]: upscale a region with a labelled 16px grid"""
import sys
from PIL import Image, ImageDraw
im = Image.open(sys.argv[1]).convert('RGB'); a = sys.argv[3:]
box = tuple(map(int, a[:4])) if len(a) >= 4 else (0, 0, im.width, im.height); sc = int(a[4]) if len(a) > 4 else 3
c = im.crop(box).resize(((box[2] - box[0]) * sc, (box[3] - box[1]) * sc), Image.NEAREST); d = ImageDraw.Draw(c)
for x in range((box[0] + 15) // 16 * 16, box[2], 16):
    d.line(((x - box[0]) * sc, 0, (x - box[0]) * sc, c.height), fill=(255, 0, 255) if x % 64 == 0 else (90, 0, 90)); d.text(((x - box[0]) * sc + 1, 0), str(x), fill=(0, 255, 255))
for y in range((box[1] + 15) // 16 * 16, box[3], 16):
    d.line((0, (y - box[1]) * sc, c.width, (y - box[1]) * sc), fill=(255, 0, 255) if y % 64 == 0 else (90, 0, 90)); d.text((0, (y - box[1]) * sc + 1), str(y), fill=(0, 255, 255))
c.save(sys.argv[2])
