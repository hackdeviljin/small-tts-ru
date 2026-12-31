import re,json,unicodedata
from pathlib import Path
import numpy as np
import onnxruntime as ort
from piper_tts import espeakbridge
root=Path(__file__).resolve().parent
ids=json.loads((root/'denis03-compact.onnx.json').read_text('utf8'))['phoneme_id_map']
session=None
def init():
    global session
    if session is None:
        data=root/'espeak-ng-data'
        if not data.exists():data=Path(espeakbridge.__file__).parent/'espeak-ng-data'
        espeakbridge.initialize(str(data))
        espeakbridge.set_voice('ru')
        opt=ort.SessionOptions()
        opt.intra_op_num_threads=4
        session=ort.InferenceSession(str(root/'denis03-compact.onnx'),opt,providers=['CPUExecutionProvider'])
def phrases(text):
    for line in text.splitlines():
        words=line.split()
        for i in range(0,len(words),30):
            s=''
            for ph,end,final in espeakbridge.get_phonemes(' '.join(words[i:i+30])):
                s+=re.sub(r'\([^)]+\)','',ph)+end
                if final:
                    yield s
                    s=''
                else:s+=' '
            if s.strip():yield s.strip()
def stream(text,speed=1.,pitch=1.):
    if not any(c.isalnum() for c in text):raise ValueError('Введите текст')
    init()
    found=False
    for p in phrases(text):
        seq=[1,0]+[v for c in unicodedata.normalize('NFD',p) if c in ids for v in (ids[c][0],0)]+[2]
        if len(seq)<5:continue
        scales=np.array([.50,np.clip(pitch/speed,.53,1.85),.26],np.float32)
        a=session.run(None,dict(input=np.array([seq],np.int64),input_lengths=np.array([len(seq)],np.int64),scales=scales))[0].ravel()
        if pitch!=1:
            a=np.interp(np.arange(0,len(a),pitch),np.arange(len(a)),a)
        a=np.clip(a*min(2.4,.95/max(.01,float(abs(a).max()))),-1,1)
        pcm=(a*32760).astype('<i2').tobytes()
        found=True
        for i in range(0,len(pcm),4410):yield pcm[i:i+4410]
    if not found:raise ValueError('Введите текст')

if __name__=='__main__':
    import wave
    ort.set_seed(42)
    with wave.open('demo.wav','wb') as f:
        f.setparams((1,2,22050,0,'NONE',''))
        for chunk in stream('Привет, мир! Добро пожаловать в игру. Я говорю по-русски. Сегодня хорошая погода.'):
            f.writeframes(chunk)

