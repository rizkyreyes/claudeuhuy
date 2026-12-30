# cut_vo.py <ffmpeg> <atempo> <sentence numbers to drop>: cuts whole sentences out of the capped take, then speeds it up a little
import json,sys,re,subprocess,shutil,os
V='assets/vo/'; ff,tp=sys.argv[1],float(sys.argv[2]); drop=set(map(int,sys.argv[3:]))
if not os.path.exists(V+'vo.capped.wav'): shutil.copy(V+'vo.wav',V+'vo.capped.wav'); shutil.copy(V+'audio_meta.json',V+'audio_meta.capped.json')
m=json.load(open(V+'audio_meta.capped.json')); W=m['scenes'][0]['words']; D=m['scenes'][0]['duration']; S=[[]]
for w in W:
    S[-1].append(w)
    if w['text'][-1] in '.?!': S.append([])
S=[s for s in S if s]
if not drop and tp==1:
    for i,s in enumerate(S): print(i,s[0]['start'],round((S[i+1][0]['start'] if i+1<len(S) else D)-s[0]['start'],2),' '.join(w['text'] for w in s))
    sys.exit()
st=lambda i: 0 if i==0 else (S[i-1][-1]['end']+S[i][0]['start'])/2 if i<len(S) else D
seg=[(st(i),st(i+1)) for i in range(len(S)) if i not in drop]; f=''.join(f'[0:a]atrim={a:.4f}:{b:.4f},asetpts=PTS-STARTPTS,afade=t=in:d=0.008,afade=t=out:st={b-a-.008:.4f}:d=0.008[a{i}];' for i,(a,b) in enumerate(seg))+''.join(f'[a{i}]' for i in range(len(seg)))+f'concat=n={len(seg)}:v=0:a=1,atempo={tp}[o]'
subprocess.run([ff,'-v','error','-y','-i',V+'vo.capped.wav','-filter_complex',f,'-map','[o]',V+'vo.wav'],check=True)
out=[];t=0
for i,s in enumerate(S):
    if i in drop: continue
    a,b=st(i),st(i+1)
    for w in s: out.append({'id':f'w{len(out)}','text':w['text'],'start':round((w['start']-a+t)/tp,3),'end':round((min(w['end'],b)-a+t)/tp,3)})
    t+=b-a
s=m['scenes'][0]; s['words']=out; s.update(duration=round(t/tp,3),speechStart=out[0]['start'],speechEnd=out[-1]['end']); json.dump(m,open(V+'audio_meta.json','w'),indent=1); json.dump(out,open(V+'vo.words.json','w'),indent=1)
j=json.load(open('script.json',encoding='utf-8')); j['scenes'][0]['text']=' '.join(w['text'] for w in out); json.dump(j,open('script.json','w',encoding='utf-8',newline='\n'),indent=1,ensure_ascii=False); print('duration',s['duration'],'words',len(out),'last end',out[-1]['end'])
