# cap every pause in the take (silencedetect), shift the word times by the same cuts
import json,re,subprocess,sys,shutil,os
V='assets/vo/'; ff,cap_mid,cap_end=sys.argv[1],float(sys.argv[2]),float(sys.argv[3])
if not os.path.exists(V+'vo.orig.wav'): shutil.copy(V+'vo.wav',V+'vo.orig.wav'); shutil.copy(V+'audio_meta.json',V+'audio_meta.orig.json')
m=json.load(open(V+'audio_meta.orig.json')); W=m['scenes'][0]['words']; D=m['scenes'][0]['duration']
e=subprocess.run([ff,'-hide_banner','-i',V+'vo.orig.wav','-af','silencedetect=noise=-36dB:d=0.09','-f','null','-'],capture_output=True,text=True).stderr
S=list(zip(map(float,re.findall(r'silence_start: ([\d.-]+)',e)),map(float,re.findall(r'silence_end: ([\d.]+)',e))))
cuts=[]
for a,b in S:
    if b>=D-0.05 or a<0.05: 
        if a<0.05: cuts.append((0,max(0,b-0.05)))
        continue
    prev=[w for w in W if w['start']<(a+b)/2-0.1]; end=prev and re.search(r'[.?!]$',prev[-1]['text'])
    k=cap_end if end else cap_mid
    if b-a>k+0.02: mid=(a+b)/2; cuts.append((a+k*0.5,b-k*0.5))
keep=[];p=0
for a,b in cuts:
    if a>p: keep.append((p,a))
    p=b
keep.append((p,D))
f=''.join(f'[0:a]atrim={a:.4f}:{b:.4f},asetpts=PTS-STARTPTS,afade=t=in:d=0.006,afade=t=out:st={b-a-0.006:.4f}:d=0.006[a{i}];' for i,(a,b) in enumerate(keep))+''.join(f'[a{i}]' for i in range(len(keep)))+f'concat=n={len(keep)}:v=0:a=1[o]'
subprocess.run([ff,'-v','error','-y','-i',V+'vo.orig.wav','-filter_complex',f,'-map','[o]',V+'vo.wav'],check=True)
sh=lambda t:t-sum(max(0,min(t,b)-a) for a,b in cuts if t>a)
for w in W: w['start']=round(sh(w['start']),3); w['end']=round(max(w['start']+0.04,sh(w['end'])),3)
nd=round(sum(b-a for a,b in keep),3); s=m['scenes'][0]; s.update(duration=nd,speechStart=W[0]['start'],speechEnd=W[-1]['end'])
json.dump(m,open(V+'audio_meta.json','w'),indent=1); json.dump(W,open(V+'vo.words.json','w'),indent=1)
print(len(cuts),'cuts',D,'->',nd)
