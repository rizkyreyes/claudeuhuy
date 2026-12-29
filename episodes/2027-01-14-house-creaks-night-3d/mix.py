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
for a,b,k in [(0,B(3),.32),(B(4),B(5),.32),(B(7),B(8),.35),(B(11),D,.3)]: loop('night-wind',a,b,k)
for a,b,k in [(0,B(3),.35),(B(6)+1.4,B(8),.35),(E['quiet']+.6,B(13),.5),(B(16),D,.4)]: loop('crickets',a,b,k)
loop('birds',B(5),E['down'],.45); loop('furnace',B(9),E['off'],.55); loop('fridge',B(11),E['fridge']+.25,.55,.06); loop('street',B(11),E['street']+.25,.5,.1)
one=[('pop-2',.28,.7),('pop-3',B(2)+.02,.4),('pop-1',B(2)+.3,.38),('pop-2',B(2)+.6,.4),('pop-3',B(2)+.85,.35),('ui-short-riser',.0,.25),('ui-soft-impact',E['shr'],.4),
 ('pop-1',C['pop'],.95),('ui-air-whoosh',B(4)-.1,.22),('pop-2',E['one']+.35,.6),('ui-air-whoosh',B(5)-.1,.3),('ui-downlifter',E['down'],.3),('ui-soft-impact',E['shr2'],.3),
 ('strain',E['slip']-3.4,.75),('pop-1',E['slip'],.9),('pop-2',E['pop2'],1.2),('ui-air-whoosh',B(9)-.1,.22),('furnace-off',E['off'],.7),('duct-snap',E['snap'],1.0),('duct-boom',E['boom'],1.2),
 ('ui-air-whoosh',B(10)-.1,.2),('ui-clear-ping',E['third'],.2),('ui-air-whoosh',B(11)-.1,.25),('switch',E['quiet'],.8),('pop-2',E['quiet']+.95,1.0),('pop-3',B(12)+.5,.4),('pop-1',B(12)+1.15,.35),
 ('crack-loud',E['loud'],1.3),('plaster-crack',E['crack']-.1,.7),('door-stop',E['door']-.03,.8),('rub',E['stick'],.9),('door-stop',E['stick']-.6,.5),('ui-air-whoosh',B(15)-.1,.25),('strain',E['snow']-1.5,.5),('crack-loud',E['snow']+.45,.5),
 ('pop-3',B(16)+1.2,.35),('ui-soft-impact',B(17),.4)]
one+=[('pop-2',C[k],.75) for k in ('keeps','coming','same','spot')]+[('tick',q,.75) for q in E['ticks']]+[('rub',q,.7) for q in E['ticks'][4:]]
for n,t,k in one: put(bus,g(n),max(0,t),k)
p=g('pad-bed'); p=p*10**((rms(v)-22-rms(p))/20); i=0.
while i<D: put(pad,p,i,1); i+=len(p)/SR-1
# duck foley under speech
env=np.sqrt(np.convolve(vo[::48]**2,np.ones(120)/120,'same')); bus*=1.75; duck=np.interp(np.arange(N)/48,np.arange(len(env)),1-.38*np.clip(env/.06,0,1)); bus*=duck
m=vo+bus+pad; q=int(.8*SR); m[-q:]*=np.linspace(1,0,q)
print('voice %.1f foley %.1f pad %.1f dB'%(rms(v),rms(bus),rms(pad)))
m=np.tanh(m/max(1,np.abs(m).max())*1.05)*.92; w=wave.open(sys.argv[1],'w'); w.setparams((1,2,SR,0,'NONE','')); w.writeframes((m*32767).astype('<i2').tobytes()); w.close()
