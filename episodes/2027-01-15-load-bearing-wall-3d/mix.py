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
loop('groan',E['b18'],E['worst'],.22,.2)
one=[('ui-soft-impact',.05,.35),('ui-clear-ping',E['hold'],.25),('slide',E['out']-.05,1.0),('crack-1',E['sink']-.1,.7),('groan',E['sink'],.9),
 ('ui-air-whoosh',B(2)-.1,.22),('ui-clear-ping',E['exact']-.1,.18),('ui-clear-ping',E['other']-.45,.18),('ui-air-whoosh',B(4)-.1,.22),('ui-air-whoosh',B(5)-.1,.2),('ui-soft-impact',E['joi'],.5),
 ('slide',E['reach']-.35,.55),('slide',E['meet']-.45,.55),('knock',E['top'],.9),('ui-clear-ping',E['half']-.3,.22),('knock',E['bed']+.12,.7),('blocked',E['tub']-.08,.6),('ui-soft-impact',E['eve']+.15,.5),('ui-soft-impact',E['eve']+.32,.45),('ui-soft-impact',E['eve']+.5,.4),
 ('ui-air-whoosh',B(10)-.1,.2),('load',E['beam'],.7),('load',E['post'],.8),('load',E['conc'],1.0),('ui-air-whoosh',B(11)-.1,.2),('slide',E['out2']-.05,.9),('ui-clear-ping',E['noth'],.2),
 ('slide',E['out3']-.05,1.0),('crack-2',E['out3']+.6,.6),('groan',E['out3']+.7,.7),('crack-1',E['crack']-.05,.9),('crack-2',E['crack']+.35,.6),('debris',E['crack']+.5,.35),
 ('blocked',E['stop'],1.0),('knock',E['stop'],.8),('knock',E['stop']+.5,.9),('crack-2',E['month'],.4),('crack-1',E['worst']+.1,.7),('rip',E['comes']-.1,.9),('crash',E['down']-.02,1.35),
 ('ui-air-whoosh',B(20)-.1,.22),('ui-soft-impact',E['temp'],.7),('ui-soft-impact',E['temp']+.18,.7),('slide',E['thick']-.32,.8),('ui-air-whoosh',E['beam2']-.1,.3),('knock',E['beam2']+.72,1.0),('ui-soft-impact',E['post2']+.1,.7),('ui-soft-impact',E['post2']+.28,.7),
 ('load',E['carr'],.7),('load',E['conc2'],1.0),('ui-air-whoosh',B(24)-.1,.2),('ui-clear-ping',E['acr'],.2),('ui-air-whoosh',B(26)-.1,.18),('load',E['beam3'],.8),
 ('ui-air-whoosh',B(28)-.1,.15),('ui-air-whoosh',E['swing']+.1,.6),('ui-soft-impact',E['call']+.26,.8),('ui-soft-impact',B(29),.4),('ui-clear-ping',B(29)+.45,.2)]
for n,t,k in one: put(bus,g(n),max(0,t),k)
p=g('pad-bed'); p=p*10**((rms(v)-22-rms(p))/20); i=0.
while i<D: put(pad,p,i,1); i+=len(p)/SR-1
# duck foley under speech
env=np.sqrt(np.convolve(vo[::48]**2,np.ones(120)/120,'same')); bus*=1.75; duck=np.interp(np.arange(N)/48,np.arange(len(env)),1-.38*np.clip(env/.06,0,1)); bus*=duck
m=vo+bus+pad; q=int(.8*SR); m[-q:]*=np.linspace(1,0,q)
print('voice %.1f foley %.1f pad %.1f dB'%(rms(v),rms(bus),rms(pad)))
m=np.tanh(m/max(1,np.abs(m).max())*1.05)*.92; w=wave.open(sys.argv[1],'w'); w.setparams((1,2,SR,0,'NONE','')); w.writeframes((m*32767).astype('<i2').tobytes()); w.close()
