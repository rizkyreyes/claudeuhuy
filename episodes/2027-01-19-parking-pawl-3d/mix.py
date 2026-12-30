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
loop('street',0,D,.4,.1)
for a_,b_,v_ in ((0.0,MK['catch1'],.8),(at('rolls')-.15,MK['catch2'],.9)): loop('roll',a_,b_,v_,.05)
for a_,b_ in ((B(6),B(9)),(at('drops',B(9))-.6,MK['drop'])): loop('gears',a_,b_,.55)
Wh=lambda k,v=.24:('ui-air-whoosh',B(k)-.1,v)
one=[('catch',MK['catch1'],.7),('ui-air-whoosh',1.85,.35),('catch',MK['catch2'],1.0),Wh(2,.3),('ui-soft-impact',at('brakes',B(2)),.4),Wh(3,.35),('ui-clear-ping',at('arm',B(4)),.22),('strain',at('holding')-.3,.45),
 Wh(5,.25),('strain',B(5)+1.5,.55),('ui-soft-impact',at('order',B(5)),.35),Wh(6,.35),Wh(7,.3),('ui-soft-impact',at('notched')-.05,.4),('ui-clear-ping',at('locked'),.2),Wh(9,.25),('lever',B(9)+.14,.9),('drop',MK['drop'],1.2),('ui-clear-ping',at('pawl'),.24),
 Wh(11,.3),('ui-soft-impact',at('turn',B(11)),.4),Wh(12,.3),('strain',at('leans')-.9,1.0),Wh(13,.3),('lever',at('yanked')+.12,1.1),('clunk',MK['clunk'],1.3),Wh(15,.25),('strain',B(15)-.1,.5),('clunk',MK['clunk2'],.8),
 Wh(16,.35),('ui-soft-impact',at('order',B(16)),.35),Wh(17,.25),('pedal',B(17)+.25,1.0),Wh(18,.25),('pedal',B(18)+.45,.9),Wh(19,.25),('lever',at('shift',B(19))+.1,.9),('drop',MK['drop2'],1.0),
 Wh(20,.3),('ui-clear-ping',at('hold'),.24),('ui-soft-impact',at('backup'),.35),Wh(21,.3),('strain',MK['sit']-.3,1.0),Wh(22,.3),('ui-clear-ping',at('me',B(23)),.18)]
for n,t,k in one: put(bus,g(n),max(0,t),k)
p=g('pad-bed'); p=p*10**((rms(v)-22-rms(p))/20); i=0.
while i<D: put(pad,p,i,1); i+=len(p)/SR-1
# duck foley under speech
env=np.sqrt(np.convolve(vo[::48]**2,np.ones(120)/120,'same')); bus*=3.7; duck=np.interp(np.arange(N)/48,np.arange(len(env)),1-.38*np.clip(env/.06,0,1)); bus*=duck
m=vo+bus+pad; q=int(.12*SR); m[-q:]*=np.linspace(1,0,q)
print('voice %.1f foley %.1f pad %.1f dB'%(rms(v),rms(bus),rms(pad)))
m=np.tanh(m/max(1,np.abs(m).max())*1.05)*.92; w=wave.open(sys.argv[1],'w'); w.setparams((1,2,SR,0,'NONE','')); w.writeframes((m*32767).astype('<i2').tobytes()); w.close()
