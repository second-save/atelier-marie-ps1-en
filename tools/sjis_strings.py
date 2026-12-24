import sys, re
d = open(sys.argv[1], 'rb').read()
minlen = int(sys.argv[2]) if len(sys.argv) > 2 else 4
# runs of SJIS double-byte / halfwidth kana / ascii printable, containing at least one double-byte char
pat = re.compile(rb'(?:[\x81-\x9f\xe0-\xea][\x40-\x7e\x80-\xfc]|[\x20-\x7e]|[\xa1-\xdf]|\n)+')
n = 0
for m in pat.finditer(d):
    s = m.group()
    if not re.search(rb'[\x81-\x9f\xe0-\xea][\x40-\x7e\x80-\xfc]', s): continue
    try: t = s.decode('cp932')
    except UnicodeDecodeError: continue
    if len(t) < minlen: continue
    n += 1
    print(f'{m.start():06x} {t!r}')
print(n, 'strings', file=sys.stderr)
