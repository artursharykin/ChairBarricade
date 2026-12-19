import re, json, sys
src = sys.argv[1]
tiles = {}
cur_file = None; cur = None; name=None
for line in open(src, encoding='utf-8', errors='replace'):
    s = line.strip()
    m = re.match(r'file = (\S+)', s)
    if m: cur_file = m.group(1); continue
    m = re.match(r'// (\S+)$', s)
    if m: name = m.group(1); cur = {}; tiles[name] = cur; continue
    m = re.match(r'(\w+) = ?(.*)$', s)
    if m and cur is not None and name:
        cur[m.group(1)] = m.group(2)
json.dump(tiles, open(sys.argv[2],'w'))
print(len(tiles))
