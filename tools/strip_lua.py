import re, sys
def lex(src):
    """Yield (kind, text) tokens; kinds: 'comment', 'string', 'ws', 'code'. Handles long brackets."""
    i, n = 0, len(src)
    while i < n:
        c = src[i]
        if src.startswith('--', i):
            m = re.match(r'--\[(=*)\[', src[i:])
            if m:
                close = ']' + m.group(1) + ']'; j = src.find(close, i + len(m.group(0)))
                j = n if j < 0 else j + len(close); yield ('comment', src[i:j]); i = j; continue
            j = src.find('\n', i); j = n if j < 0 else j; yield ('comment', src[i:j]); i = j; continue
        m = re.match(r'\[(=*)\[', src[i:])
        if m:
            close = ']' + m.group(1) + ']'; j = src.find(close, i + len(m.group(0))); j = n if j < 0 else j + len(close)
            yield ('string', src[i:j]); i = j; continue
        if c in '"\'':
            j = i + 1
            while j < n and src[j] != c:
                j += 2 if src[j] == '\\' else 1
            yield ('string', src[i:j+1]); i = j + 1; continue
        if c.isspace():
            j = i
            while j < n and src[j].isspace(): j += 1
            yield ('ws', src[i:j]); i = j; continue
        j = i
        while j < n and not src[j].isspace() and src[j] not in '"\'' and not src.startswith('--', j) and not re.match(r'\[=*\[', src[j:]): j += 1
        if j == i: j = i + 1
        yield ('code', src[i:j]); i = j
def strip(src):
    out = ''.join(t for k, t in lex(src) if k != 'comment')
    lines = [l.rstrip() for l in out.split('\n')]
    res, blank = [], 0
    for l in lines:                                   # drop lines emptied by comment removal, keep single blank separators
        if l.strip() == '': blank += 1; continue
        if blank and res: res.append('')
        blank = 0; res.append(l)
    return '\n'.join(res) + '\n'
def code_tokens(src): return [t for k, t in lex(src) if k in ('code', 'string')]
if __name__ == '__main__':
    for p in sys.argv[1:]:
        a = open(p).read(); b = strip(a)
        assert code_tokens(a) == code_tokens(b), 'token mismatch in ' + p
        assert '--' not in ''.join(t for k, t in lex(b) if k == 'code'), 'comment left in ' + p
        open(p, 'w').write(b); print('stripped', p, len(a.splitlines()), '->', len(b.splitlines()), 'lines')
