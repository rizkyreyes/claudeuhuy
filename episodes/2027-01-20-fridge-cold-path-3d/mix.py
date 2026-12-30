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
MK=TL['marks']
loop('hum',0,D,.45,.1)
for a_,b_,v_ in ((1.95,B(2),.8),(at('flap'),B(5),1.0),(B(6),B(9),.9),(B(12),B(13),.6),(B(14),B(18),.7)): loop('air',a_,b_,v_,.1)
loop('fan',B(4),B(5),.8,.1)
Wh=lambda k,v=.24:('ui-air-whoosh',B(k)-.1,v)
one=[('open',.1,.5),('ui-air-whoosh',1.85,.4),('ui-soft-impact',at('steal'),.4),Wh(2,.3),('ui-soft-impact',at('wrong')-.05,.45),Wh(3,.35),('ice',B(3)+.2,.35),('ui-air-whoosh',at('flap')-.5,.25),('flap',MK['flap']-.05,1.1),
 Wh(5,.4),('ui-soft-impact',at('spot',B(5)),.4),('ice',at('freeze',B(5))-.5,.4),Wh(6,.3),Wh(8,.25),('ui-clear-ping',at('vents'),.2),('ui-soft-impact',at('door',B(8)),.4),
 ('open',MK['open']-.03,1.0),Wh(10,.25),('open',MK['swing']-.03,.8),('ui-soft-impact',at('warm',B(10)),.4),Wh(12,.3),('ui-soft-impact',at('warmest'),.45),Wh(13,.25),('ui-clear-ping',at('forty'),.26),
 Wh(14,.3),('slide',at('shove')-.1,1.0),('ui-soft-impact',B(15),.5),('ice',B(16)+.35,1.1),('ui-soft-impact',at('slush'),.4),Wh(17,.3),('slide',MK['slide'],.7),('ui-clear-ping',at('breathe'),.24),
 Wh(18,.3),('bottle',at('ketchup')-.04,1.0),('bottle',at('sauces')-.04,.9),('bottle',at('sauces')+.22,.8)]+[('can',at('soda')-.04+.14*k,.8) for k in range(4)]+[('ui-air-whoosh',B(20)-.1,.2),('close',MK['close']+.36,1.0),('open',MK['open2']-.02,1.0),('ui-clear-ping',at('milk',B(22)),.2)]
for n,t,k in one: put(bus,g(n),max(0,t),k)
p=g('pad-bed'); p=p*10**((rms(v)-22-rms(p))/20); i=0.
while i<D: put(pad,p,i,1); i+=len(p)/SR-1
# duck foley under speech
env=np.sqrt(np.convolve(vo[::48]**2,np.ones(120)/120,'same')); bus*=3.7; duck=np.interp(np.arange(N)/48,np.arange(len(env)),1-.38*np.clip(env/.06,0,1)); bus*=duck
m=vo+bus+pad; q=int(.12*SR); m[-q:]*=np.linspace(1,0,q)
print('voice %.1f foley %.1f pad %.1f dB'%(rms(v),rms(bus),rms(pad)))
m=np.tanh(m/max(1,np.abs(m).max())*1.05)*.92; w=wave.open(sys.argv[1],'w'); w.setparams((1,2,SR,0,'NONE','')); w.writeframes((m*32767).astype('<i2').tobytes()); w.close()
