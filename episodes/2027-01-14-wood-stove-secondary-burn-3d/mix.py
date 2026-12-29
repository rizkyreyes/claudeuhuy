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
out=[(E['b2'],E['b3']),(E['out'],E['b17']),(E['b18'],E['eat'])]
for a,b in out: loop('night-wind',a,b,.5)
for a,b,k in [(0,E['b2'],.55),(E['b3'],E['b6'],.4),(E['b6'],E['b7'],.18),(E['b7'],E['b14'],.42),(E['b14'],E['b15'],.18),(E['b15'],E['out'],.5),(E['lever'],E['b18'],.35),(E['eat'],D,.5)]: loop('fire-bed',a,b,k)
for a,b,k in [(0,E['b2'],.4),(E['light'],E['b14'],.5),(E['b15'],E['out'],.35),(E['lever'],E['airdown']+.5,.3),(E['eat'],D,.4)]: loop('roar',a,b,k)
one=[('ui-soft-impact',.02,.35),('ignite',C['burning2'],.35),('ui-air-whoosh',E['b2']-.12,.3),('gas-hiss',C['lets'],.5),('up-draft',C['shoots'],.5),('tar-crackle',E['catch'],.6),('ui-air-whoosh',E['b7']-.12,.25),
 ('plate-slide',E['baffle'],.55),('up-draft',E['roll'],.3),('tubes',E['tubes']-.1,.5),('air-jet',C['runs'],.35),('air-jet',C['shoots2'],.6),('air-jet',E['b12'],.35),('ui-short-riser',E['light']-1.1,.3),('ignite',E['light']-.03,.95),
 ('ui-clear-ping',C['touching'],.18),('ui-soft-impact',E['third'],.35),('ui-air-whoosh',E['out']-.12,.3),('ui-downlifter',C['thick2'],.22),('lever',E['lever']+.3,.6),('ui-downlifter',E['airdown'],.25),('ui-air-whoosh',E['b18']-.1,.22),('ignite',E['eat'],.45),('ui-soft-impact',E['b19'],.4)]
one+=[('brick-clack',E['b9']-.05+.09*i,.32-.02*i) for i in range(9)]+[('log-off',E['third']+.11*i,.42) for i in range(6)]+[('drip',E['b17']+.1+.21*i,.4) for i in range(4)]
for n,t,k in one: put(bus,g(n),max(0,t),k)
p=g('pad-bed'); p=p*10**((rms(v)-22-rms(p))/20); i=0.
while i<D: put(pad,p,i,1); i+=len(p)/SR-1
# duck foley under speech
env=np.sqrt(np.convolve(vo[::48]**2,np.ones(120)/120,'same')); bus*=1.75; duck=np.interp(np.arange(N)/48,np.arange(len(env)),1-.38*np.clip(env/.06,0,1)); bus*=duck
m=vo+bus+pad; q=int(.8*SR); m[-q:]*=np.linspace(1,0,q)
print('voice %.1f foley %.1f pad %.1f dB'%(rms(v),rms(bus),rms(pad)))
m=np.tanh(m/max(1,np.abs(m).max())*1.05)*.92; w=wave.open(sys.argv[1],'w'); w.setparams((1,2,SR,0,'NONE','')); w.writeframes((m*32767).astype('<i2').tobytes()); w.close()
