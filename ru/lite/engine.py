import os
os.environ['OPENBLAS_NUM_THREADS']='1'
import numpy as np,io,lzma
from pathlib import Path
import words
from core import group,features,position
def load(name, browser=False):
    with np.load(io.BytesIO(lzma.decompress(Path(__file__).with_name(name).read_bytes()))) as z:
        a=dict(z)
    words.lex=dict(v.split(' ',1) for v in a['dict'].tobytes().decode().splitlines())
    def get(k):
        return a[k].astype('f')*a[k+'s'] if k+'s' in a else a[k]
    def network(key):
        return [get(key+str(i)) for i in range(24) if key+str(i) in a]
    dec=None
    if 'tail' in a:
        model=bytearray()
        for i in range(1000):
            if 'header'+str(i) not in a:break
            model.extend(a['header'+str(i)].tobytes())
            model.extend(get('decoder'+str(i)).tobytes())
        model.extend(a['tail'].tobytes())
        if browser:return network("t"),network("a"),bytes(model)
        import onnxruntime as ort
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

timing,acoustic,decoder=load("voice.dat",__name__=="web_lite")
def prepare(text,speed=1.,pitch=1.):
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
            n=max(1,round(float(d/speed*pitch/2)))
            for j in range(n):
                t=(j+.5)/n
                frames.append([*row,*position(t,d)])
                freq.append(115*2**(a+(b-a)*t)*pitch)
        y=predict(acoustic,frames)
        y+=.04*(y-acoustic[-2])+.18*acoustic[-1]*rng.standard_normal(y.shape)
        y=np.pad(y,((5,6),(0,0)),mode='edge')
        yield y.T[None].copy(),6500 if punc in ',;:' else 12600
    if not found:raise ValueError('Введите русский текст или цифры')

def stream(text,speed=1.,pitch=1.):
    for features_in,pause in prepare(text,speed,pitch):
        out=decoder.run(None,{'/Mul_7_output_0':features_in})[0].ravel()
        out=out[5*256:-6*256]
        if pitch!=1:out=np.interp(np.arange(0,len(out),pitch),np.arange(len(out)),out)
        ramp=np.linspace(0,1,min(260,len(out)//2))
        out[:len(ramp)]*=ramp
        out[-len(ramp):]*=ramp[::-1]
        out*=min(3.,.94/max(.01,float(abs(out).max())))
        pcm=(out*32760).astype('<i2').tobytes()+bytes(pause)
        for k in range(0,len(pcm),4410):yield pcm[k:k+4410]

if __name__=='__main__':
    import wave
    for name,text in [('demo','Привет, мир! Добро пожаловать в игру. Я говорю по-русски. Сегодня хорошая погода.'),('question','Почему ты сегодня так рано проснулся? Мы отправимся в путешествие на рассвете.')]:
        with wave.open('big-'+name+'.wav','wb') as f:
            f.setparams((1,2,22050,0,'NONE',''))
            f.writeframes(b''.join(stream(text)))
