import sys
from PIL import Image
out, files = sys.argv[1], sys.argv[2:]
cols = 4; rows = (len(files) + cols - 1) // cols
s = Image.new('RGB', (350 * cols, 240 * rows))
for i, f in enumerate(files): s.paste(Image.open(f).convert('RGB').resize((350, 240)), ((i % cols) * 350, (i // cols) * 240))
s.save(out)
