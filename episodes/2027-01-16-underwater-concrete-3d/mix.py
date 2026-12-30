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
for a_,b_,v_ in ((0,B(3),.30),(B(6),B(7),.26),(B(16),B(17)-1.6,.22),(B(19),B(20),.22),(B(23),D,.30)): loop('river',a_,b_,v_,.15)
for a_,b_,v_ in ((.9,B(2),.30),(B(3),B(6),.32),(B(7),B(16),.30),(B(17)-1.6,B(17),.28),(B(17),B(19),.22),(B(20),B(23),.40)): loop('under',a_,b_,v_,.2)
for a_,b_,v_ in ((B(3),B(4),.34),(E['fill'],E['lift'],.34),(E['off'],B(12),.36),(B(12),B(13),.55),(B(13),B(14),.34),(B(16),B(17),.30)): loop('slurry',a_,b_,v_,.2)
one=[('splash',.22,1.0),('stones',1.4,.55),('ui-air-whoosh',B(1)-.1,.25),('stones',B(1)-.1,.5),('ui-soft-impact',E['loose'],.6),('ui-air-whoosh',B(2)-.1,.3),('ui-soft-impact',E['poured'],.5),
 ('ui-air-whoosh',B(3)-.1,.28),('ui-clear-ping',E['rule'],.22),('ui-air-whoosh',B(4)-.1,.25),('ui-soft-impact',E['ball'],.55),('squeeze',E['wrong'],.3)]
one+=[('pile',B(6)+.25+(E['spot']+.1-B(6))*(.05+.115*i)+.36,.62) for i in range(9)]
one+=[('pipe-down',B(7)+.05,.8),('clunk',E['plate']-.02,.95),('ui-air-whoosh',B(8)-.1,.2),('clunk',E['lift'],.5),('clunk',E['off']-.05,.9),('ui-soft-impact',E['spread'],.4),('ui-air-whoosh',B(10)-.1,.18),
 ('ui-soft-impact',E['buried'],.7),('ui-clear-ping',E['buried']+.04,.2),('ui-air-whoosh',B(12)-.1,.2),('ui-air-whoosh',B(13)-.1,.18),('pipe-down',E['grows']-.2,.35),('pipe-down',B(14),.45),
 ('ui-soft-impact',E['high'],.6),('rush',E['rush']-.1,1.1),('stones',E['thru']-.2,.7),('stones',E['thru']+1.3,.5),('ui-soft-impact',E['ruin'],.6),('ui-air-whoosh',B(16)-.1,.22),('ui-soft-impact',E['sev'],.5),
 ('ui-air-whoosh',B(17)-1.7,.15),('ui-clear-ping',E['ten'],.22),('ui-air-whoosh',B(17)-.1,.2),('crystals',B(17)+.2,.8),('ui-soft-impact',E['react'],.5),
 ('pump',E['pump']-.15,.8),('clunk',E['build']-.05,.45),('ui-soft-impact',E['floor'],.5),('ui-air-whoosh',B(20)-.1,.25),('ui-soft-impact',B(20)+.27,.4),('pipe-down',E['first']-.2,.7),('ui-soft-impact',E['apart'],.4),
 ('squeeze',E['crush']-1.25,.95),('implode',E['crush']-.03,1.35),('stones',E['crush']+.15,.4),('ui-soft-impact',B(23),.4),('ui-clear-ping',B(23)+.45,.2)]
for n,t,k in one: put(bus,g(n),max(0,t),k)
p=g('pad-bed'); p=p*10**((rms(v)-22-rms(p))/20); i=0.
while i<D: put(pad,p,i,1); i+=len(p)/SR-1
# duck foley under speech
env=np.sqrt(np.convolve(vo[::48]**2,np.ones(120)/120,'same')); bus*=1.75; duck=np.interp(np.arange(N)/48,np.arange(len(env)),1-.38*np.clip(env/.06,0,1)); bus*=duck
m=vo+bus+pad; q=int(.12*SR); m[-q:]*=np.linspace(1,0,q)
print('voice %.1f foley %.1f pad %.1f dB'%(rms(v),rms(bus),rms(pad)))
m=np.tanh(m/max(1,np.abs(m).max())*1.05)*.92; w=wave.open(sys.argv[1],'w'); w.setparams((1,2,SR,0,'NONE','')); w.writeframes((m*32767).astype('<i2').tobytes()); w.close()
