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
CL=(B(25),B(26))
for a_,b_,v_ in ((0,B(6),.34),(B(6),B(9),.40),(B(9),B(10),.16),(B(10),B(13),.36),(B(13),B(18),.32),(B(18),B(21),.28),(B(21),B(25),.24),(CL[0],CL[1],.08),(B(26),D,.32)): loop('hot-wind',a_,b_,v_,.15)
for a_,b_,v_ in ((0,B(1),.40),(B(2),B(6),.42),(B(13),B(15),.34),(B(21),B(22),.36),(B(23),B(25),.40),(B(27),D,.44)): loop('far-fire',a_,b_,v_,.2)
for a_,b_,v_ in ((E['burn']-.1,B(1),.75),(E['leaves'],B(7),.22),(E['along']-.1,B(8),.40),(E['card'],B(12),.42),(B(12),B(13),.85),(B(18)+.3,B(20),.55),(B(20),B(21),.42),(B(24),B(25),.30),(B(27),D,.18)): loop('fire',a_,b_,v_,.15)
one=[('whoomp',E['burn']-.2,1.0),('ui-soft-impact',E['touch'],.4),('flyby',B(1)-.3,.9),('flyby',E['rides']-.2,.7),('ui-soft-impact',E['ember'],.5),('ui-air-whoosh',B(2)-.1,.3),('ui-soft-impact',E['three'],.6),('ui-clear-ping',E['single'],.22),
 ('ui-air-whoosh',B(4)-.1,.28),('ui-soft-impact',E['two'],.45),('ui-soft-impact',E['mile'],.4),('flyby',E['here']-.35,.8),('ui-air-whoosh',B(6)-.1,.2),('ticks',B(6)+.1,.8),('whoomp',E['leaves']-.1,.35),
 ('ticks',B(7)+.05,.7),('whoomp',E['along']-.15,.55),('flyby',B(8)-.1,.6),('mesh',B(8)+.4,.7),('ui-soft-impact',E['vent'],.7),('ui-air-whoosh',B(9)-.1,.2),('draft',B(9)+.05,.9),
 ('ui-air-whoosh',B(10)-.1,.2),('ui-clear-ping',E['quart'],.22),('mesh',B(10)+1.4,.45),('flyby',E['straight']-.45,.8),('flyby',E['straight'],.7),('ticks',E['land']-.1,.6),('ui-soft-impact',E['card'],.4),('whoomp',E['news']-.1,.6),('whoomp',B(12)-.1,1.05),
 ('ui-air-whoosh',B(13)-.1,.32),('ui-soft-impact',E['next'],.5),('flyby',E['swind']-.2,.55),('ui-air-whoosh',B(15)-.1,.2),('mesh',B(15)+.02,1.0),('ui-clear-ping',E['half'],.24),('ui-air-whoosh',B(16)-.1,.2),('ui-soft-impact',E['clean'],.4),
 ('ui-soft-impact',E['five'],.55),('hiss',E['gravel'],.6),('hiss',E['noth']-.2,.9),('ui-air-whoosh',B(18)-.1,.25),('ui-soft-impact',E['fence'],.4),('whoomp',E['wick']-.3,.5),('whoomp',E['wall']-.2,.8),('ui-air-whoosh',B(20)-.1,.2),('ui-soft-impact',E['metal'],.7),('hiss',E['metal'],.6),
 ('ui-soft-impact',E['work'],.6),('ui-air-whoosh',B(22)-.1,.22),('ui-soft-impact',E['closed'],.45),('ui-air-whoosh',E['yards']-.3,.35),('ui-air-whoosh',B(23)-.1,.2),('ui-soft-impact',E['four'],.55),('ui-clear-ping',E['notone'],.25),
 ('whoomp',E['lost']-.1,.75),('ui-air-whoosh',B(25)-.1,.25),('ui-clear-ping',E['look']+.25,.18),('ui-air-whoosh',B(26)-.1,.2),('mesh',B(26)+.2,.7),('ui-soft-impact',E['eighth'],.4),('flyby',E['getin']-.4,.7),('ui-soft-impact',B(27),.45),('ui-clear-ping',B(27)+.45,.2)]
for n,t,k in one: put(bus,g(n),max(0,t),k)
p=g('pad-bed'); p=p*10**((rms(v)-22-rms(p))/20); i=0.
while i<D: put(pad,p,i,1); i+=len(p)/SR-1
# duck foley under speech
env=np.sqrt(np.convolve(vo[::48]**2,np.ones(120)/120,'same')); bus*=2.2; duck=np.interp(np.arange(N)/48,np.arange(len(env)),1-.38*np.clip(env/.06,0,1)); bus*=duck
m=vo+bus+pad; q=int(.12*SR); m[-q:]*=np.linspace(1,0,q)
print('voice %.1f foley %.1f pad %.1f dB'%(rms(v),rms(bus),rms(pad)))
m=np.tanh(m/max(1,np.abs(m).max())*1.05)*.92; w=wave.open(sys.argv[1],'w'); w.setparams((1,2,SR,0,'NONE','')); w.writeframes((m*32767).astype('<i2').tobytes()); w.close()
