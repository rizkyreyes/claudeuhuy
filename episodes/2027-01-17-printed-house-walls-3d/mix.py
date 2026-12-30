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
SQ=at('squeezes')-.05
for a_,b_,v_ in ((0,B(2),.36),(B(2),B(4),.10),(B(4),SQ,.34),(SQ,B(15),.10),(B(15),B(18),.34),(B(18),B(19),.40),(B(19),B(25),.08),(B(25),D,.36)): loop('site-wind',a_,b_,v_,.15)
for a_,b_,v_ in ((0,B(1),.42),(B(1),B(2),.30),(B(4),SQ,.34),(SQ,B(6),.26),(B(7),B(8),.22),(B(12),B(13),.24),(B(20),B(22),.22),(B(23)+2.1,B(24),.20)): loop('gantry',a_,b_,v_,.15)
for a_,b_,v_ in ((0,B(1),.44),(at('one'),B(2),.22),(SQ,B(6),.70),(B(6),B(7),.22),(B(7),B(8),.42),(B(12),B(13),.46),(at('filled',39)-.25,B(14),.55),(B(20),B(21),.24),(B(21),B(22),.52),(at('next',68)-.4,B(24),.46)): loop('squeeze',a_,b_,v_,.15)
one=[('ui-soft-impact',at('hollow'),.5),('ui-air-whoosh',B(1)-.1,.30),('ui-air-whoosh',B(2)-.1,.25),('clock',B(2)+.05,.8),('ui-soft-impact',at('hour'),.5),('ui-air-whoosh',B(3)-.1,.2),('crack',B(3)-.02,.55),('roller',at('glue',9)-.30,.8),
 ('ui-air-whoosh',B(4)-.1,.28),('ui-air-whoosh',B(5)-.1,.25),('ui-soft-impact',at('forty-five'),.5),('ui-clear-ping',at('forty-five')+.3,.22),('ui-air-whoosh',SQ-.05,.3),('splat',SQ+.1,.5),('ui-soft-impact',at('three',17),.45),('ui-air-whoosh',B(7)-.1,.2),('ui-soft-impact',at('sixteen'),.55),('ui-clear-ping',at('sixteen')+.35,.2),
 ('ui-air-whoosh',B(8)-.1,.35),('ui-soft-impact',at('two',23),.4),('ui-clear-ping',at('gap')-.05,.26),('ui-air-whoosh',B(10)-.1,.22),('rebar',at('steel',26)+.30,.8),('rebar',at('bars')+.42,.75),('ties',at('ties')-.30,.75),('splat',at('ties')+.8,.35),
 ('ui-air-whoosh',B(12)-.1,.25),('ui-soft-impact',at('tower',33),.45),('rebar',at('bar',36)+.30,.8),('splat',at('filled',39)-.1,.6),('ui-air-whoosh',B(14)-.1,.2),('foam',B(14)+.1,.9),
 ('ui-air-whoosh',B(15)-.1,.28),('splat',at('hang')-.55,.45),('splat',at('hang')-.25,.4),('splat',at('window')+.35,.75),('timber',at('beam')+.10,.95),('ui-air-whoosh',B(16)-.1,.2),('trusses',B(16)-.05,.8),('timber',at('wood',47)+.05,.4),('ui-air-whoosh',B(17)-.1,.2),('ratchet',at('bolted')-.24,.85),
 ('ui-air-whoosh',B(18)-.1,.38),('ui-soft-impact',at('hundred'),.6),('ui-clear-ping',at('hundred')+.35,.22),('ui-air-whoosh',B(19)-.1,.2),('pulse',B(19)+.1,.7),('pulse',at('wi-fi')-.1,.8),('ui-soft-impact',at('wi-fi'),.4),
 ('ui-air-whoosh',B(20)-.1,.25),('clock',B(20)+.05,.8),('ui-soft-impact',at('stick'),.45),('ui-clear-ping',at('stick')+.1,.24),('ui-air-whoosh',B(22)-.1,.2),('clock',B(22)+.15,.85),('crack',at('too',65)-.05,.45),('ui-soft-impact',at('hard'),.5),
 ('ui-air-whoosh',B(23)-.1,.2),('roller',at('glue',67)-.45,.85),('splat',at('next',68)-.3,.5),('ui-air-whoosh',B(24)-.1,.2),('ui-soft-impact',at('weak'),.5),('crack',at('weak')+.02,1.0),('ui-air-whoosh',B(25)-.1,.3),('ui-soft-impact',B(25),.45),('ui-clear-ping',B(25)+.45,.2)]
for n,t,k in one: put(bus,g(n),max(0,t),k)
p=g('pad-bed'); p=p*10**((rms(v)-22-rms(p))/20); i=0.
while i<D: put(pad,p,i,1); i+=len(p)/SR-1
# duck foley under speech
env=np.sqrt(np.convolve(vo[::48]**2,np.ones(120)/120,'same')); bus*=2.2; duck=np.interp(np.arange(N)/48,np.arange(len(env)),1-.38*np.clip(env/.06,0,1)); bus*=duck
m=vo+bus+pad; q=int(.12*SR); m[-q:]*=np.linspace(1,0,q)
print('voice %.1f foley %.1f pad %.1f dB'%(rms(v),rms(bus),rms(pad)))
m=np.tanh(m/max(1,np.abs(m).max())*1.05)*.92; w=wave.open(sys.argv[1],'w'); w.setparams((1,2,SR,0,'NONE','')); w.writeframes((m*32767).astype('<i2').tobytes()); w.close()
