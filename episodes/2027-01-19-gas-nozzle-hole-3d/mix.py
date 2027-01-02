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
loop('hum',0,D,.35,.1)
for a_,b_,v_ in ((B(2),MK['shut'],.7),(B(3),B(5),.55),(B(8),B(10),.6),(B(10),B(14),.45),(B(14),MK['click'],.5),(B(17),MK['splash'],.6),(B(22)+.1,at('hello')-.1,.7)): loop('fuel',a_,b_,v_,.04)
for a_,b_ in ((B(9),B(12)),(B(12),at('covers',B(13))+.1)): loop('air',a_,b_,.6)
Wh=lambda k,v=.24:('ui-air-whoosh',B(k)-.1,v); PR=MK['press']; FC=[p for p in PR if p<B(1)]
one=[('clack',p,(1.0,.85,.6,.6,.5)[min(4,i)]) for i,p in enumerate(FC)]+[('ui-air-whoosh',1.9,.35),('ui-soft-impact',2.05,.55),('ui-air-whoosh',3.65,.25),Wh(1,.3),('ui-soft-impact',B(1)+.1,.6),Wh(2,.3),('ui-clear-ping',at('know',B(2)),.2),('clack',MK['shut'],1.0),
 Wh(3,.35),Wh(4,.25),('ui-soft-impact',at('clue'),.45),Wh(5,.3),('ui-soft-impact',at('camera')-.05,.4),('ui-soft-impact',at('computer')-.05,.4),Wh(7,.35),('ui-clear-ping',at('hole',B(7)),.24),
 Wh(8,.35),('ui-soft-impact',at('hole',B(8)),.35),Wh(9,.2),('ui-clear-ping',at('tube'),.24),Wh(11,.3),('ui-soft-impact',at('narrow'),.4),('ui-clear-ping',at('pulls'),.2),
 Wh(12,.3),('ui-soft-impact',at('covers',B(13)),.45),Wh(14,.3),('suck',at('yanks')-.92,1.0),('ui-soft-impact',at('loses'),.4),('clack',MK['click'],1.2),Wh(16,.25),('ui-soft-impact',at('hand'),.35),
 Wh(17,.35),Wh(18,.25),('splash',at('splash')-.12,1.0),('clack',MK['splash'],.9),('ui-air-whoosh',at('even',B(18))-.15,.28),Wh(19,.35),('ui-soft-impact',at('ruining',B(19)),.45),('coal',at('charcoal')-.1,.8),('ui-clear-ping',at('fumes'),.22),Wh(22,.3),('splash',B(22)+.15,.6),('coal',at('soak')+.2,.6),
 ('ui-air-whoosh',at('hello')-.2,.25),('beep',MK['check']-.28,.9),Wh(23,.35),('ui-clear-ping',at('stop',B(23)),.2),('clack',PR[-1],.9)]
# 2 Jan 2027: wind and flow noise covered the voice, so running noise goes to its own quiet bed and whooshes are softer
for n,t,k in one: put(bus,g(n),max(0,t),k*(.3 if 'whoosh' in n else .6 if n in('suck','splash','coal') else .8))
p=g('pad-bed'); p=p*10**((rms(v)-22-rms(p))/20); i=0.
while i<D: put(pad,p,i,1); i+=len(p)/SR-1
# duck foley under speech
env=np.sqrt(np.convolve(vo[::48]**2,np.ones(120)/120,'same')); bus=3.7*(bus+.16*bed); duck=np.interp(np.arange(N)/48,np.arange(len(env)),1-.5*np.clip(env/.06,0,1)); bus*=duck
m=vo+bus+pad; q=int(.12*SR); m[-q:]*=np.linspace(1,0,q)
print('voice %.1f foley %.1f pad %.1f dB'%(rms(v),rms(bus),rms(pad)))
m=np.tanh(m/max(1,np.abs(m).max())*1.05)*.92; w=wave.open(sys.argv[1],'w'); w.setparams((1,2,SR,0,'NONE','')); w.writeframes((m*32767).astype('<i2').tobytes()); w.close()
