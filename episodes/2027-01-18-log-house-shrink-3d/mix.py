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
for a_,b_,v_ in ((0,B(5),.36),(B(5),B(11),.12),(B(11),B(18),.22),(B(18),D,.34)): loop('forest',a_,b_,v_,.15)
Wh=lambda k,v=.24:('ui-air-whoosh',B(k)-.1,v)
one=[('creak',at('six')-.2,.8),('ui-soft-impact',at('six'),.5),Wh(1),('creak',at('sink')-.15,.9),('timber',at('roof')+.05,.35),Wh(2,.3),('ui-clear-ping',at('hide'),.22),Wh(3),('creak',B(3)+.3,.8),('glass',at('crack')-.05,1.0),('ui-soft-impact',at('crack'),.45),Wh(4,.2),
 Wh(5,.35),('drops',B(5)+.15,.8),('ui-soft-impact',at('water'),.4),Wh(6),('ui-soft-impact',at('thinner'),.4),('ui-clear-ping',at('same'),.24),Wh(7,.2),('ui-soft-impact',at('little'),.4),('stack',B(8)-.25,.9),('ui-clear-ping',at('adds'),.2),Wh(9),('ui-soft-impact',at('three'),.5),('creak',at('three'),.45),Wh(10),('ui-soft-impact',at('six',26),.55),('creak',at('lose')-.2,.9),
 Wh(11,.32),('ui-soft-impact',at('upright'),.4),Wh(12,.2),('ui-clear-ping',at('barely'),.22),Wh(13),('creak',at('down',35)-.2,.9),('timber',at('stuck'),.6),Wh(14,.3),('ui-soft-impact',at('screw',39),.5),('ui-clear-ping',at('screw',42),.22),Wh(16),('ratchet',at('turns')-.35,.8),('creak',at('comes',44),.6),
 Wh(17),('slide',at('stairs'),.8),('slide',at('pipes'),.8),Wh(18,.35),('ui-soft-impact',at('hidden',50),.45),('pry',at('pull')-.02,.9),('ui-soft-impact',at('empty'),.5),('ui-clear-ping',at('three',54),.24),Wh(21),('ui-soft-impact',at('nailed'),.4),Wh(22),('slide',at('slot')+.1,.8),
 Wh(23,.3),('creak',B(23)+.6,.9),('timber',at('lands')+.1,.55),Wh(24,.2),('glass',at('glass',65)+.08,1.0),('door',at('door')-.02,.9),Wh(25,.3),('ui-soft-impact',B(25),.45),('ui-clear-ping',B(25)+.45,.2)]
for n,t,k in one: put(bus,g(n),max(0,t),k)
p=g('pad-bed'); p=p*10**((rms(v)-22-rms(p))/20); i=0.
while i<D: put(pad,p,i,1); i+=len(p)/SR-1
# duck foley under speech
env=np.sqrt(np.convolve(vo[::48]**2,np.ones(120)/120,'same')); bus*=2.2; duck=np.interp(np.arange(N)/48,np.arange(len(env)),1-.38*np.clip(env/.06,0,1)); bus*=duck
m=vo+bus+pad; q=int(.12*SR); m[-q:]*=np.linspace(1,0,q)
print('voice %.1f foley %.1f pad %.1f dB'%(rms(v),rms(bus),rms(pad)))
m=np.tanh(m/max(1,np.abs(m).max())*1.05)*.92; w=wave.open(sys.argv[1],'w'); w.setparams((1,2,SR,0,'NONE','')); w.writeframes((m*32767).astype('<i2').tobytes()); w.close()
