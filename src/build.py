"""Build index.html at the repo root from src/families.json and src/template.html.
Run from the repo root:  python3 src/build.py
"""
import json, os
root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
src = os.path.join(root, 'src')
data = json.load(open(os.path.join(src, 'families.json')))
additions = json.load(open(os.path.join(src, 'additions.json')))
if any(f.get('section') != 'additions' for f in additions):
    raise ValueError('Every added family must belong to the additions section')
data = data + additions
if len({f['id'] for f in data}) != len(data):
    raise ValueError('Duplicate family id')
family_ids = {f['id'] for f in data}
addition_links = json.load(open(os.path.join(src, 'addition_links.json')))
by_id = {f['id']: f for f in data}
if len({link['word'] for link in addition_links}) != len(addition_links):
    raise ValueError('Duplicate addition link')
for link in addition_links:
    family = by_id.get(link['family_id'])
    if not family or family['section'] == 'additions':
        raise ValueError('Addition links must refer to an existing level family')
    words = {w['w'] for w in family['words']} | {w[0] for w in family.get('branches', [])}
    if link['word'] not in words:
        raise ValueError('Addition link word missing from its family: ' + link['word'])
for family in data:
    for connection in family.get('connections', []):
        if connection['id'] not in family_ids:
            raise ValueError('Unknown connected family: ' + connection['id'])
audio = json.load(open(os.path.join(src, 'audio_manifest.json')))
affixes = json.load(open(os.path.join(src, 'affixes.json')))
page = open(os.path.join(src, 'template.html')).read()
page = page.replace('/*__DATA__*/', json.dumps(data, ensure_ascii=False)).replace('/*__AFFIX__*/', json.dumps(affixes, ensure_ascii=False)).replace('/*__AUDIO__*/', json.dumps(audio, separators=(',', ':')))
page = page.replace('/*__ADDITION_LINKS__*/', json.dumps(addition_links, ensure_ascii=False))
head = open(os.path.join(src, 'head.html')).read()
i = page.index('</style>') + len('</style>')
open(os.path.join(root, 'index.html'), 'w').write(head + page[:i] + '\n</head>\n<body>\n' + page[i:] + '\n</body>\n</html>\n')
print('built index.html')
