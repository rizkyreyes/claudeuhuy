# kit/remap.py: after a script rewrite, move sentence numbers in the scene and sound files. remap(files, {old: new}); a sentence that is gone maps to None and is written as S_[OLD7] so it gets fixed by hand
import re
def remap(files, m):
    n_ = lambda x: str(m[int(x)]) if m.get(int(x)) is not None else 'OLD' + x
    for f in files:
        s = open(f, encoding='utf-8').read()
        s = re.sub(r'\bS_\[(\d+)\]', lambda q: f'S_[{n_(q[1])}]', s); s = re.sub(r'(\bK\("[^"]+", ?)(\d+)', lambda q: q[1] + n_(q[2]), s); s = re.sub(r'\b(B|Wh)\((\d+)', lambda q: f'{q[1]}({n_(q[2])}', s)
        open(f, 'w', encoding='utf-8', newline='\n').write(s); print(f, sorted(set(re.findall(r'OLD\d+', s))))
def settime(i, a, b=None):
    """correct the start (and end) of word i in the take"""
    import json
    V = 'assets/vo/'; m = json.load(open(V + 'audio_meta.json')); W = m['scenes'][0]['words']; print(W[i]['text'], W[i]['start'], '->', a); W[i]['start'] = a; W[i]['end'] = b or a + .2
    if i: W[i - 1]['end'] = min(W[i - 1]['end'], a)
    json.dump(m, open(V + 'audio_meta.json', 'w'), indent=1); json.dump(W, open(V + 'vo.words.json', 'w'), indent=1)
