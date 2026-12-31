import os
os.environ['OPENBLAS_NUM_THREADS']='1'
import numpy as np,io,lzma,sys
from pathlib import Path
import words
from core import group,features,position
def load(name):
    with np.load(io.BytesIO(lzma.decompress(Path(__file__).with_name(name).read_bytes()))) as z:
        a=dict(z)
    words.lex=dict(v.split(' ',1) for v in a['dict'].tobytes().decode().splitlines())
    def get(k):
        return a[k].astype('f')*a[k+'s'] if k+'s' in a else a[k]
    def network(key):
        return [get(key+str(i)) for i in range(24) if key+str(i) in a]
    dec=None
    if 'tail' in a:
        import onnxruntime as ort
        model=bytearray()
        for i in range(1000):
            if 'header'+str(i) not in a:break
            model.extend(a['header'+str(i)].tobytes())
            model.extend(get('decoder'+str(i)).tobytes())
        model.extend(a['tail'].tobytes())
        opt=ort.SessionOptions()
        opt.intra_op_num_threads=4
        dec=ort.InferenceSession(bytes(model),opt,providers=['CPUExecutionProvider'])
    return network('t'),network('a'),dec

def predict(net,x):
    x=np.asarray(x,'f')
    for i in range(0,len(net)-2,2):
        x=x@net[i]+net[i+1]
        if i<len(net)-4:x=np.tanh(x)
    return x*net[-1]+net[-2]

def dsp(y,f):
    edges=np.r_[100:5100:100,5200:8400:200,8600,9000,9500,10000,10500,11000]
    hz=np.arange(257)*22050/512
    n=len(f)
    rng=np.random.default_rng(42)
    f=np.convolve(np.pad(f,3,mode='edge'),np.array([1,2,3,4,3,2,1])/16,'valid')
    t=np.arange(n*128+512)-256
    freq=np.interp(t,np.arange(n)*128,f)
    phase=np.cumsum(freq/22050)
    js=np.arange(1,int(phase[-1]))
    pulses=np.interp(js,phase,t+256)+rng.normal(0,.42,len(js))
    ix=np.floor(pulses).astype(int)[:,None]+np.arange(-6,7)
    dist=ix-pulses[:,None]
    signal=np.zeros(len(t))
    np.add.at(signal,ix.clip(0,len(t)-1),np.sinc(dist)*np.sinc(dist/7)*np.sqrt(22050/freq[ix[:,6],None]))
    noise=rng.normal(size=len(t))
    win=np.sqrt(np.hanning(512))
    def stft(x):return np.fft.rfft(np.lib.stride_tricks.sliding_window_view(x,512)[::128][:n]*win)
    env=y[:,:72]
    env=env+.13*(env-env.mean(1,keepdims=True))
    mag=np.array([np.interp(hz,np.r_[0,edges],np.r_[e[0]-3,e]) for e in env])
    cep=np.fft.irfft(mag*np.log(2))
    cep[:,1:256]*=2
    cep[:,257:]=0
    response=np.exp(np.fft.rfft(cep))
    prob=np.clip(y[:,-5:-1],0,1)
    v=np.clip(y[:,-1:],0,1)
    prob=np.clip(.8*prob+.2*v,0,1)
    prob=np.array([np.interp(hz,[800,2400,4800,8500],e) for e in prob])
    prob[:,:36]=np.maximum(prob[:,:36],v**1.25*.998)
    mix=stft(signal)*np.sqrt(prob)+stft(noise)*np.sqrt(1-prob)
    frames=np.fft.irfft(response*mix)*win/2
    out=np.zeros(len(t))
    for j,row in enumerate(frames):out[j*128:j*128+512]+=row
    return out[256:-256]

timing,acoustic,decoder=load('small.dat' if '--small' in sys.argv else 'voice.dat')
def stream(text,speed=1.,pitch=1.):
    found=False
    rng=np.random.default_rng(42)
    for ipa,punc in words.phrases(text):
        g=group(ipa)
        if not g:continue
        found=True
        x=np.array([features(g,i,punc) for i in range(len(g))],'f')
        plan=predict(timing,x)
        frames=[];freq=[]
        for row,(dur,a,b) in zip(x,plan):
            d=np.clip(12*2**dur,3,45)
            n=max(1,round(float(d/speed*(pitch/2 if decoder else 1))))
            for j in range(n):
                t=(j+.5)/n
                frames.append([*row,*position(t,d)])
                freq.append(115*2**(a+(b-a)*t)*pitch)
        y=predict(acoustic,frames)
        if decoder:
            # Restore part of the variance lost to regression, pad the boundary context.
            y+=.04*(y-acoustic[-2])+.18*acoustic[-1]*rng.standard_normal(y.shape)
            y=np.pad(y,((5,6),(0,0)),mode='edge')
            out=decoder.run(None,{'/Mul_7_output_0':y.T[None].copy()})[0].ravel()
            out=out[5*256:-6*256]
            if pitch!=1:out=np.interp(np.arange(0,len(out),pitch),np.arange(len(out)),out)
        else:out=dsp(y,np.asarray(freq))
        ramp=np.linspace(0,1,min(260,len(out)//2))
        out[:len(ramp)]*=ramp
        out[-len(ramp):]*=ramp[::-1]
        out*=min(3.,.94/max(.01,float(abs(out).max())))
        pcm=(out*32760).astype('<i2').tobytes()+bytes(6500 if punc in ',;:' else 12600)
        for k in range(0,len(pcm),4410):yield pcm[k:k+4410]
    if not found:raise ValueError('Введите русский текст или цифры')

if __name__=='__main__':
    import wave
    for name,text in [('demo','Привет, мир! Добро пожаловать в игру. Я говорю по-русски. Сегодня хорошая погода.'),('question','Почему ты сегодня так рано проснулся? Мы отправимся в путешествие на рассвете.')]:
        with wave.open(('big-' if decoder else 'small-')+name+'.wav','wb') as f:
            f.setparams((1,2,22050,0,'NONE',''))
            f.writeframes(b''.join(stream(text)))
