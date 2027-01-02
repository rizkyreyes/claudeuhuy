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
loop('room',0,D,.4,.1)
for a_,b_,v_ in ((0,MK['stop'],.75),(MK['stop'],1.95,.45),(B(11),B(12),.5),(B(14),MK['bottom'],.7),(B(24)-.95,B(24)-.15,.6),(B(27),B(28),.8),(B(28),B(29),.65),(B(30),D,.4)): loop('motor',a_,b_,v_,.03)
for a_,b_,v_ in ((1.95,B(2),.45),(B(10),B(11),.8),(B(12),B(14),.5),(B(15),B(19),.6),(at('low',B(21))+.2,B(22),.5),(at('high',B(22))+.4,B(23),.6),(B(26),B(27),.8)): loop('motorslow',a_,b_,v_,.05)
for a_,b_,v_ in ((MK['stop'],1.95,.9),(1.95,B(2),.55)): loop('rattle',a_,b_,v_,.01)
for a_,b_,v_ in ((0,MK['stop'],.7),(B(11)+1.9,B(12),.7),(B(14),MK['bottom'],.8),(B(27),B(28),1.0),(B(28),B(28)+1.0,.7),(B(30),D,.5)): loop('bite',a_,b_,v_,.03)
Wh=lambda k,v=.24:('ui-air-whoosh',B(k)-.1,v)
tk=[('tick',t,.8) for t in MK['ticks']]
rng_=lambda t0,d,n,k=.7:[('tick',t0+d*q/n,k) for q in range(n)]
one=[('ui-air-whoosh',1.85,.3),('ui-air-whoosh',at('stops')+.25,.3),('ui-soft-impact',at('told'),.4),('ui-soft-impact',at('limit',B(4)),.5),Wh(5,.3),('ui-soft-impact',at('off',B(5)),.35),('chew',at('wrecks')-.05,.3),Wh(6,.3),Wh(7,.25),('ui-clear-ping',at('spot',B(7)),.2),Wh(8,.3),('off',MK['open'],1.0),
 Wh(10,.3),('ui-clear-ping',at('ring',B(10)),.2),Wh(11,.25),('ui-soft-impact',at('still'),.35),('ui-clear-ping',at('balls',B(13)),.26),('squeeze',at('spring',B(13))-.2,.7),Wh(14,.25),('ui-soft-impact',MK['bottom']-.03,.7),Wh(15,.25),('squeeze',B(15)+.6,.6),
 ('squeeze',at('ride')-.4,.7),('click',at('bumps',B(16)),1.0)]+[('click',t-.03,1.3) for t in [t for n,t in W if n=='click' and t>=B(17)][:3]]+[('click',B(18)+k/3.2,.6) for k in range(1,5)]+[('ui-clear-ping',at('safe'),.26),
 Wh(19,.3)]+rng_(B(19)+.55,.8,3)+[('ui-soft-impact',at('spring',B(20)),.45),Wh(21,.2)]+[('click',at('low',B(21))+.95+k/3.6,.8) for k in range(int((B(22)-at('low',B(21))-.95)*3.6))]+rng_(B(22)+.05,.7,9,.8)+[('squeeze',at('high',B(22))+.8,1.1),('click',at('high',B(22))+2.02,1.4)]+rng_(B(23)+.02,.55,7)+[('ui-air-whoosh',at('only',B(23))-.2,.25),('bite',B(24)-.95,.5)]+rng_(B(24)+.08,.5,5)+[('ui-clear-ping',MK['icon']-.04,.32),
 ('ui-soft-impact',B(26)+.1,.6),Wh(27,.3),Wh(28,.25),('chew',MK['chew'],1.1),Wh(29,.25)]+rng_(B(29)+.2,.8,10)+tk+[Wh(30,.25),('ui-clear-ping',at('me',B(30)),.18)]
# 2 Jan 2027: running noise sits on its own quiet bed so it never covers the voice
for n,t,k in one: put(bus,g(n),max(0,t),k*(.3 if 'whoosh' in n else .22 if n=='click' else .14 if n=='squeeze' else .27 if n in('chew','bite','off','tick') else .4))
p=g('pad-bed'); p=p*10**((rms(v)-22-rms(p))/20); i=0.
while i<D: put(pad,p,i,1); i+=len(p)/SR-1
# duck foley under speech
env=np.sqrt(np.convolve(vo[::48]**2,np.ones(120)/120,'same')); bus=3.7*(bus+.2*bed); duck=np.interp(np.arange(N)/48,np.arange(len(env)),1-.5*np.clip(env/.06,0,1)); bus*=duck
m=vo+bus+pad; q=int(.12*SR); m[-q:]*=np.linspace(1,0,q)
print('voice %.1f foley %.1f pad %.1f dB'%(rms(v),rms(bus),rms(pad)))
m=np.tanh(m/max(1,np.abs(m).max())*1.05)*.92; w=wave.open(sys.argv[1],'w'); w.setparams((1,2,SR,0,'NONE','')); w.writeframes((m*32767).astype('<i2').tobytes()); w.close()
