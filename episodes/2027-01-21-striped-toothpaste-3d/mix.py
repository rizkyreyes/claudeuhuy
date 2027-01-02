# mix.py <out.wav>: voice + foley + pad, all timed from timeline.json. Voice stays on top, pad >= 20 dB under it.
import json,sys,wave,numpy as np
from scipy.signal import resample_poly
SR=48000; TL=json.load(open('timeline.json')); E=TL['events']; C=TL['cues']; D=TL['duration']; N=int(D*SR)
def rd(p):
    w=wave.open(p); n,c,s,r=w.getnframes(),w.getnchannels(),w.getsampwidth(),w.getframerate(); b=w.readframes(n)
    x=np.frombuffer(b,dtype={2:'<i2',4:'<i4'}[s]).astype(np.float64)/{2:32768,4:2**31}[s] if s!=3 else (np.frombuffer(b,np.uint8).reshape(-1,3).astype(np.int32)@np.array([1,256,65536])+2**23)%2**24/2**23-1
    x=x.reshape(-1,c).mean(1); return resample_poly(x,SR,r) if r!=SR else x
S={}; g=lambda n: S.setdefault(n,rd(f'sfx/{n}.wav')); rms=lambda x:20*np.log10(np.sqrt(np.mean(x**2))+1e-9)
bus=np.zeros(N); bed=np.zeros(N); vo=np.zeros(N); pad=np.zeros(N)
def put(b,x,t,v):
    i=int(t*SR); 
    if i<N: k=min(len(x),N-i); b[i:i+k]+=v*x[:k]
def loop(n,a,b,v,f=.18):
    x=g(n); L=int((b-a)*SR); y=np.zeros(L); xf=int(.25*SR); i=0
    while i<L: k=min(len(x),L-i); y[i:i+k]+=x[:k]; i+=len(x)-xf
    q=min(int(f*SR),L//2); y[:q]*=np.linspace(0,1,q); y[-q:]*=np.linspace(1,0,q); put(bed,y,a,v)
v=rd('assets/vo/vo.wav'); put(vo,v,TL['vo_offset'],1)
B=lambda k:E['b%d'%k]
X=TL['cues']; W=[(w['text'].lower().strip('.,?!:'),w['start']+TL['vo_offset']) for w in json.load(open('assets/vo/audio_meta.json'))['scenes'][0]['words']]; at=lambda q,a=0: next(t for n,t in W if n==q and t>=a)
MK=TL['marks']
loop('room',0,B(12),.5,.1); loop('room',B(17),D,.5,.1); loop('line',B(12),B(17),.8,.08)
for a_,b_,v_ in ((B(6)+.2,B(8),.5),(B(8),B(9),.9),(B(9),B(10),1.0),(at('backs')-.1,B(15)-.2,1.0),(B(19)+.3,B(20),.7),(B(20)+.1,B(20)+1.7,1.1)): loop('ooze',a_,b_,v_,.08)
Wh=lambda k,v=.26:('ui-air-whoosh',B(k)-.1,v)
one=[('slice',MK['cut']-.05,1.2),('open',MK['open'],1.1),('ui-air-whoosh',1.85,.3),Wh(1,.3),('squish2',at('mush')-.1,.8),Wh(3,.3),('ui-clear-ping',at('stripes',B(3)),.22),Wh(4,.3),('ui-soft-impact',at('cheat')-.03,.6),Wh(2,.3),('pad',at('squash')+.25,.7),('ui-air-whoosh',B(5)+.6,.35),
 ('ui-clear-ping',at('pipe',B(5))-.04,.3),Wh(6,.2),Wh(7,.2),('ui-soft-impact',at('color',B(7)),.4),Wh(8,.3),('squish2',at('sneaks')-.1,.9),Wh(9,.3),('ui-clear-ping',at('painted'),.24),Wh(10,.3),('ui-soft-impact',at('gone')-.03,.6),Wh(11,.3)]+[('squish2',at('slices')-.35+.06*k,.45) for k in range(6)]+[('ui-clear-ping',at('pie'),.22),
 Wh(12,.35),('servo',B(14)+.1,1.0),('pad',at('backs')-.4,.6),('servo',at('backs')-.05,.55),('servo',at('backs')+1.0,.5),Wh(15,.3),('clamp',MK['crimp']+.25,1.2),Wh(16,.25),('ui-clear-ping',at('flat')-.05,.3),
 Wh(17,.3),('pad',MK['press']+.25,.9),('squish',MK['press']+.15,1.3),('squish',B(18),1.2),('ui-air-whoosh',B(18)+1.15,.3),('ui-soft-impact',at('mix')-.03,.5),Wh(19,.25),Wh(20,.3),Wh(21,.3),('ui-clear-ping',at('me',B(21)),.18)]
# 2 Jan 2027: running noise sits on its own quiet bed, whooshes are softer, so the voice stays clear
for n,t,k in one: put(bus,g(n),max(0,t),k*(.3 if 'whoosh' in n else .22 if n in('squish','squish2','slice','open','servo') else .6))
p=g('pad-bed'); p=p*10**((rms(v)-22-rms(p))/20); i=0.
while i<D: put(pad,p,i,1); i+=len(p)/SR-1
# duck foley under speech
env=np.sqrt(np.convolve(vo[::48]**2,np.ones(120)/120,'same')); bus=3.7*(bus+.25*bed); duck=np.interp(np.arange(N)/48,np.arange(len(env)),1-.5*np.clip(env/.06,0,1)); bus*=duck
m=vo+bus+pad; q=int(.12*SR); m[-q:]*=np.linspace(1,0,q)
print('voice %.1f foley %.1f pad %.1f dB'%(rms(v),rms(bus),rms(pad)))
m=np.tanh(m/max(1,np.abs(m).max())*1.05)*.92; w=wave.open(sys.argv[1],'w'); w.setparams((1,2,SR,0,'NONE','')); w.writeframes((m*32767).astype('<i2').tobytes()); w.close()
