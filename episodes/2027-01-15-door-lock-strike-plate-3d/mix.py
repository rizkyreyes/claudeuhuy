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
BUR=E['bur']; loop('night-wind',BUR-.05,B(3),.5,.05); loop('crickets',BUR,B(3),.4,.05); loop('crickets',B(25),D,.3); loop('night-wind',B(25),D,.2)
one=[('ui-short-riser',0,.3),('kick',BUR-.03,1.25),('rip',BUR,.9),('debris',BUR+.25,.8),('knock',BUR+.42,.5),('ui-clear-ping',at('lock',3.5),.2),('ui-air-whoosh',E['hid']-.4,.3),('ui-soft-impact',E['hid'],.4),
 ('ui-air-whoosh',B(4)-.1,.22),('pin',E['drv']+.1,.7),('screw-turn',E['drv']+.2,.45),('ui-air-whoosh',B(5)-.1,.25),('ui-air-whoosh',E['keyh'],.35),('ui-soft-impact',E['plug'],.4),
 ('plug-turn',E['turn'],.8),('bolt',E['unl']-.05,.9),('blocked',E['hold'],.7),('spring',E['spr'],.7),('pin',E['spr']+.05,.7),('pin',E['spr']+.18,.5),('blocked',E['cant'],.8),
 ('key-in',B(10)+.3,.9),('ui-clear-ping',E['line'],.25),('plug-turn',E['spin']-.1,1.0),('key-in',B(12)+.05,.8),('blocked',E['high'],.8),('blocked',E['low'],.8),('blocked',E['noth'],1.0),
 ('ui-air-whoosh',B(13)-.1,.22),('bolt',E['reach']+.25,1.1),('ui-clear-ping',E['inch'],.2),('spring',E['springy'],.8),('pin',E['springy']+.5,.8),('blocked',E['push'],1.0),('ui-air-whoosh',B(15)-.1,.2),('ui-soft-impact',E['bolt2'],.4),
 ('ui-clear-ping',at('plate'),.2),('ui-air-whoosh',B(17)-.1,.22),('crack-2',E['grab'],.35),('ui-soft-impact',E['gap']-.3,.4),('ui-air-whoosh',B(18)-.1,.2),
 ('kick',E['kk'],1.2),('strain',E['rip']-2.0,.6),('crack-2',E['kk']+.8,.5),('crack-1',E['rip']-.6,.6),('rip',E['rip'],1.25),('debris',E['rip']+.45,.7),
 ('screw-drop',B(20)+.05,.35),('ui-air-whoosh',E['three']-.1,.35),('ui-soft-impact',E['three']+.3,.7),('screw-turn',E['thru']-.1,.7),('screw-turn',E['acr']-.05,.6),('screw-turn',E['deep']-.1,.9),
 ('kick',E['kick3'],1.0),('ui-soft-impact',E['whole'],.6),('ui-air-whoosh',B(23)-.1,.22),('screw-turn',E['out'],.8),('screw-drop',E['out']+1.2,.8),('ui-air-whoosh',E['swap']-.05,.35),('ui-soft-impact',E['swap']+.35,.7),
 ('knock',E['last'],.9),('ui-soft-impact',B(25),.35)]
for n,t,k in one: put(bus,g(n),max(0,t),k)
p=g('pad-bed'); p=p*10**((rms(v)-22-rms(p))/20); i=0.
while i<D: put(pad,p,i,1); i+=len(p)/SR-1
# duck foley under speech
env=np.sqrt(np.convolve(vo[::48]**2,np.ones(120)/120,'same')); bus*=1.75; duck=np.interp(np.arange(N)/48,np.arange(len(env)),1-.38*np.clip(env/.06,0,1)); bus*=duck
m=vo+bus+pad; q=int(.8*SR); m[-q:]*=np.linspace(1,0,q)
print('voice %.1f foley %.1f pad %.1f dB'%(rms(v),rms(bus),rms(pad)))
m=np.tanh(m/max(1,np.abs(m).max())*1.05)*.92; w=wave.open(sys.argv[1],'w'); w.setparams((1,2,SR,0,'NONE','')); w.writeframes((m*32767).astype('<i2').tobytes()); w.close()
