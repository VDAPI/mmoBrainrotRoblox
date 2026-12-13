import glob, json, re, sys, os
chunks = {}
for f in glob.glob('/tmp/claude-tool-results/*/*'):
    try: s = open(f, encoding='utf-8').read()
    except Exception: continue
    if f.endswith('.json'):
        try:
            d = json.loads(s); s = ''.join(x.get('text','') for x in d if isinstance(x, dict))
        except Exception: pass
    m = re.match(r'@@(mount_\w+):(\d+)@@', s)
    if not m: continue
    body = s[m.end():]
    for cut in ['@@PAD@@', '~~~', '... (truncated)']:
        k = body.find(cut)
        if k >= 0: body = body[:k]
    key = (m.group(1), int(m.group(2)))
    if key in chunks and len(chunks[key]) >= len(body): continue
    chunks[key] = body
names = sorted(set(k[0] for k in chunks))
for n in names:
    idx = sorted(i for (m,i) in chunks if m == n)
    data = ''.join(chunks[(n,i)] for i in idx)
    print(n, idx, len(data), data.endswith('#END\n'), [len(chunks[(n,i)]) for i in idx])
    open(os.path.join(os.environ.get('MG_DUMP', 'art/mounts/dump'), f'{n}.txt'), 'w').write(data)
