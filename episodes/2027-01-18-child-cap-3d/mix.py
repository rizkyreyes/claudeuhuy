# mix.py <out.wav>: voice + foley + pad, all timed from timeline.json. Voice stays on top, pad >= 20 dB under it.
import json,sys,wave,numpy as np
from scipy.signal import resample_poly
SR=48000; TL=json.load(open('timeline.json')); E=TL['events']; C=TL['cues']; D=TL['duration']; N=int(D*SR)
def rd(p):
    w=wave.open(p); n,c,s,r=w.getnframes(),w.getnchannels(),w.getsampwidth(),w.getframerate(); b=w.readframes(n)
    x=np.frombuffer(b,dtype={2:'<i2',4:'<i4'}[s]).astype(np.float64)/{2:32768,4:2**31}[s] if s!=3 else (np.frombuffer(b,np.uint8).reshape(-1,3).astype(np.int32)@np.array([1,256,65536])+2**23)%2**24/2**23-1
    x=x.reshape(-1,c).mean(1); return resample_poly(x,SR,r) if r!=SR else x
S={}; g=lambda n: S.setdefault(n,rd(f'sfx/{n}.wav')); rms=lambda x:20*np.log10(np.sqrt(np.mean(x**2))+1e-9)
bus=np.zeros(N); vo=np.zeros(N); pad=np.zeros(N)
def put(b,x,t,v):
    i=int(t*SR); 
    if i<N: k=min(len(x),N-i); b[i:i+k]+=v*x[:k]
def loop(n,a,b,v,f=.18):
    x=g(n); L=int((b-a)*SR); y=np.zeros(L); xf=int(.25*SR); i=0
    while i<L: k=min(len(x),L-i); y[i:i+k]+=x[:k]; i+=len(x)-xf
    q=min(int(f*SR),L//2); y[:q]*=np.linspace(0,1,q); y[-q:]*=np.linspace(1,0,q); put(bus,y,a,v)
v=rd('assets/vo/vo.wav'); put(vo,v,TL['vo_offset'],1)
B=lambda k:E['b%d'%k]
X=TL['cues']; W=[(w['text'].lower().strip('.,?!:'),w['start']+TL['vo_offset']) for w in json.load(open('assets/vo/audio_meta.json'))['scenes'][0]['words']]; at=lambda q,a=0: next(t for n,t in W if n==q and t>=a)
for a_,b_ in ((at('five',B(24))+.05,B(25)),(B(27)+.45,B(28))): loop('sand',a_,b_,.5)
Wh=lambda k,v=.24:('ui-air-whoosh',B(k)-.1,v); CL=TL['clicks']; hero=[q for q in CL if q>=B(14)]
one=[('click',q,1.0 if q>=B(11) else .75) for q in CL]+[('ramp',q-.88,.5) for q in hero[2:3]]+[('ramp',hero[0]-.88,.5),('rattle',.15,.35),Wh(1),
 ('ui-air-whoosh',1.65,.35),Wh(2),('ui-clear-ping',at('lock',B(3)),.24),Wh(7,.35),('unscrew',B(7)+.3,.6),('ui-soft-impact',at('two'),.5),Wh(9),('lock',at('grips')+.2,.6),('ui-air-whoosh',at('loose')-.6,.3),('rattle',at('loose')-.1,.35),('lock',B(11)+.6,.6),Wh(4,.35),('ui-soft-impact',at('kids'),.4),Wh(5,.25),('ui-soft-impact',B(6)+.1,.5),
 Wh(11,.32),Wh(12),('ui-clear-ping',at('teeth'),.24),('ui-air-whoosh',at('little')-.2,.22),('ui-soft-impact',at('springy'),.4),Wh(14),
 Wh(18,.3),('ui-soft-impact',at('push',B(18)),.45),('lock',at('lock',B(19))-.02,1.0),('unscrew',B(19)+1.9,.5),Wh(20,.3),('unscrew',B(20)-.05,.8),('pop',at('off',B(20))-.05,.9),
 Wh(21),('ui-clear-ping',at('why'),.2),Wh(22),('lock',at('catch'),.9),('unscrew',at('catch')+.2,.5),
 Wh(23,.35),('ui-soft-impact',at('kids',B(23)),.45),('ui-soft-impact',at('five',B(24)),.4),Wh(25),('lock',B(25)+.1,.7),('unscrew',at('how',B(25))+.2,.7),('pop',at('how',B(25))+.55,.8),Wh(26,.3),('bite',at('teeth',B(26))-.12,1.0),Wh(27,.25),
 Wh(29,.35),('ui-soft-impact',at('eighty'),.5),('pop',B(30)+.05,.7),('pop',B(30)+.17,.6),Wh(28,.3),Wh(30,.25),('ui-clear-ping',at('some',B(30)),.24),Wh(31,.35),('setdown',at('put',B(31))+.45,.9),Wh(32,.25),('ui-clear-ping',B(32)+.3,.18)]
for n,t,k in one: put(bus,g(n),max(0,t),k)
p=g('pad-bed'); p=p*10**((rms(v)-22-rms(p))/20); i=0.
while i<D: put(pad,p,i,1); i+=len(p)/SR-1
# duck foley under speech
env=np.sqrt(np.convolve(vo[::48]**2,np.ones(120)/120,'same')); bus*=5.0; duck=np.interp(np.arange(N)/48,np.arange(len(env)),1-.38*np.clip(env/.06,0,1)); bus*=duck
m=vo+bus+pad; q=int(.12*SR); m[-q:]*=np.linspace(1,0,q)
print('voice %.1f foley %.1f pad %.1f dB'%(rms(v),rms(bus),rms(pad)))
m=np.tanh(m/max(1,np.abs(m).max())*1.05)*.92; w=wave.open(sys.argv[1],'w'); w.setparams((1,2,SR,0,'NONE','')); w.writeframes((m*32767).astype('<i2').tobytes()); w.close()
