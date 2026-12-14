import json,re,difflib,sys
from faster_whisper import WhisperModel
E=sys.argv[1]+'/assets/vo/'
m=WhisperModel('small.en',device='cpu',compute_type='int8')
segs,_=m.transcribe(E+'vo.wav',word_timestamps=True)
wh=[[w.word.strip(),w.start,w.end] for s in segs for w in s.words]
el=json.load(open(E+'vo.words.json')); json.dump(el,open(E+'vo.words.11labs.json','w'),indent=1)
meta=json.load(open(E+'audio_meta.json')); dur=meta['scenes'][0]['duration']
n=lambda s:re.sub(r"[^a-z0-9]","",s.lower())
sm=difflib.SequenceMatcher(None,[n(w['text']) for w in el],[n(w[0]) for w in wh],autojunk=False)
mp={}
for b in sm.get_matching_blocks():
    for k in range(b.size): mp[b.a+k]=b.b+k
new=[dict(w,start=(wh[mp[i]][1]+0.12 if i in mp else None),end=(wh[mp[i]][2]+0.12 if i in mp else None)) for i,w in enumerate(el)]
for i,w in enumerate(new):
    if w['start'] is None:
        p=max(j for j in range(i) if new[j]['start'] is not None)
        q=next((j for j in range(i+1,len(new)) if new[j]['start'] is not None),None)
        t0=new[p]['end']; t1=new[q]['start'] if q else t0+0.3*(i-p)
        span=(q-p) if q else (i-p+1)
        w['start']=t0+(t1-t0)*(i-p-0.5)/span if q else t0; w['end']=w['start']+0.15
for i in range(len(new)-1):
    if new[i]['end']>new[i+1]['start']: new[i]['end']=new[i+1]['start']
for w in new: w['start']=round(max(0,w['start']),3); w['end']=round(min(dur,w['end']),3)
json.dump(new,open(E+'vo.words.json','w'),indent=1)
meta['scenes'][0]['words']=new; meta['scenes'][0]['retimed']='whisper small.en +0.12 s (11labs raw in vo.words.11labs.json)'
json.dump(meta,open(E+'audio_meta.json','w'),indent=1)
print('matched',len(mp),'of',len(el))
