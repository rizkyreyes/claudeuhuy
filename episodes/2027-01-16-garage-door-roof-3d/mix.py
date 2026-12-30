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
for a_,b_,v_ in ((0,B(3),.38),(B(5),B(12),.28),(E['whole']-.1,B(14),.42),(B(16),B(18),.28),(B(19),B(20),.32)): loop('wind',a_,b_,v_,.15); loop('rain',a_,b_,v_*.5,.15)
for a_,b_ in ((B(3),B(5)),(E['every'],B(19)),(B(22),B(23))): loop('wind',a_,b_,.12,.2); loop('rain',a_,b_,.16,.2)
one=[('bend',E['door']-1.4,.45),('thunder',E['door']-.02,.6),('doorbang',E['door']+.02,1.1),('roof',E['roof']-.02,1.2),('thunder',E['roof'],.5),
 ('ui-air-whoosh',B(1)-.1,.3),('ui-soft-impact',E['ins']-.05,.5),('ui-clear-ping',E['metal']-.1,.25),('ui-air-whoosh',B(4)-.1,.22),('ui-air-whoosh',B(5)-.1,.25),('thunder',E['same'],.5),
 ('ui-air-whoosh',E['over']-.25,.4),('ui-soft-impact',E['pulls'],.6),('ui-soft-impact',E['pulls']+.16,.5),('ui-clear-ping',E['gar'],.25),('ui-air-whoosh',B(8)-.1,.18),
 ('bend',E['push'],.95),('pop',E['pop'],.9),('pop',E['pop']+.1,.8),('doorbang',E['brk']+.05,1.1),('ui-air-whoosh',B(10)-.1,.4),('ui-soft-impact',E['outw'],.6),('ui-soft-impact',E['up'],.7),('crack-1',E['up']+.1,.5),
 ('ui-clear-ping',E['nailed'],.2),('nail',E['slide']-.2,.8),('roof',E['whole']-.02,1.25),('thunder',E['whole'],.6),('debris',E['whole']+.7,.4)]
one+=[('ui-soft-impact',B(14)+.10+.05*i,.22) for i in range(10)]+[('crack-2' if i%2 else 'crack-1',E['six']-.05+.17*i,.45) for i in range(6)]+[('ui-soft-impact',B(15)-.05+.04*i,.2) for i in range(10)]+[('crack-1',E['one'],.6)]
one+=[('ui-air-whoosh',B(16)-.1,.25),('load',E['brace']-.05,.7),('blocked',E['stays']-.03,.7),('strap',E['strap']+.2,1.0)]+[('strap',E['every']-.05+.085*i,.42) for i in range(11)]
one+=[('ui-soft-impact',E['lift'],.55),('bend',E['lift']+.1,.35),('load',E['walls'],.9),('ui-air-whoosh',B(20)-.1,.2),('ui-clear-ping',E['yours'],.2),('ui-air-whoosh',B(21)-.1,.18),('ui-clear-ping',E['rate'],.25),
 ('ui-air-whoosh',E['flash']-.1,.22),('ui-soft-impact',E['good'],.6),('ui-clear-ping',E['good']+.03,.3),('crack-2',E['nails'],.5),('nail',E['nails']+.05,.25),('strap',E['add']+.2,1.0),('ui-soft-impact',B(27),.4),('ui-clear-ping',B(27)+.45,.2)]
for n,t,k in one: put(bus,g(n),max(0,t),k)
p=g('pad-bed'); p=p*10**((rms(v)-22-rms(p))/20); i=0.
while i<D: put(pad,p,i,1); i+=len(p)/SR-1
# duck foley under speech
env=np.sqrt(np.convolve(vo[::48]**2,np.ones(120)/120,'same')); bus*=1.75; duck=np.interp(np.arange(N)/48,np.arange(len(env)),1-.38*np.clip(env/.06,0,1)); bus*=duck
m=vo+bus+pad; q=int(.12*SR); m[-q:]*=np.linspace(1,0,q)
print('voice %.1f foley %.1f pad %.1f dB'%(rms(v),rms(bus),rms(pad)))
m=np.tanh(m/max(1,np.abs(m).max())*1.05)*.92; w=wave.open(sys.argv[1],'w'); w.setparams((1,2,SR,0,'NONE','')); w.writeframes((m*32767).astype('<i2').tobytes()); w.close()
