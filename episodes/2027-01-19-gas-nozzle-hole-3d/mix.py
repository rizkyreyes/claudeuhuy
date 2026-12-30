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
loop('hum',0,D,.35,.1)
for a_,b_,v_ in ((2.0,MK['shut'],.8),(B(4),B(7),.55),(B(7),B(9),.6),(B(9),B(13),.45),(B(13),MK['click'],.5),(B(16),MK['splash'],.6),(B(21)+.1,B(22),.7)): loop('fuel',a_,b_,v_,.04)
for a_,b_ in ((B(8),B(11)),(B(11),at('covers',B(12))+.1)): loop('air',a_,b_,.6)
Wh=lambda k,v=.24:('ui-air-whoosh',B(k)-.1,v)
one=[('drop',1.2,.8),('ui-clear-ping',.35,.22),('ui-air-whoosh',1.9,.4),Wh(1),('clack',MK['shut'],1.0),Wh(2,.3),('ui-soft-impact',at('camera')-.05,.4),('ui-soft-impact',at('computer')-.05,.4),
 Wh(4,.35),('ui-soft-impact',at('clue'),.45),Wh(6,.3),('ui-soft-impact',at('car',B(6)),.4),Wh(7,.35),('ui-soft-impact',at('hole',B(7)),.35),Wh(8,.2),('ui-clear-ping',at('tube'),.24),Wh(10,.3),('ui-soft-impact',at('narrow'),.4),('ui-clear-ping',at('pulls'),.2),
 Wh(11,.3),('ui-soft-impact',at('covers',B(12)),.45),Wh(13,.3),('suck',at('yanks')-.92,1.0),('ui-soft-impact',at('loses'),.4),('clack',MK['click'],1.2),Wh(15,.25),('ui-soft-impact',at('hand'),.35),
 Wh(16,.35),Wh(17,.25),('splash',at('splash')-.12,1.0),('clack',MK['splash'],.9),Wh(18,.35),('coal',at('charcoal')-.1,.8),('ui-clear-ping',at('fumes'),.22),Wh(21,.3),('splash',B(21)+.15,.6),('coal',at('soak')-.2,.6),
 Wh(22,.25),('beep',MK['check']-.28,.9),Wh(23,.35),('hang',B(23)+.75,.9),('ui-clear-ping',at('stop'),.2),('drop',B(24)+.2,.7)]
for n,t,k in one: put(bus,g(n),max(0,t),k)
p=g('pad-bed'); p=p*10**((rms(v)-22-rms(p))/20); i=0.
while i<D: put(pad,p,i,1); i+=len(p)/SR-1
# duck foley under speech
env=np.sqrt(np.convolve(vo[::48]**2,np.ones(120)/120,'same')); bus*=3.7; duck=np.interp(np.arange(N)/48,np.arange(len(env)),1-.38*np.clip(env/.06,0,1)); bus*=duck
m=vo+bus+pad; q=int(.12*SR); m[-q:]*=np.linspace(1,0,q)
print('voice %.1f foley %.1f pad %.1f dB'%(rms(v),rms(bus),rms(pad)))
m=np.tanh(m/max(1,np.abs(m).max())*1.05)*.92; w=wave.open(sys.argv[1],'w'); w.setparams((1,2,SR,0,'NONE','')); w.writeframes((m*32767).astype('<i2').tobytes()); w.close()
