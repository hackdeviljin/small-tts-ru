import numpy as np,onnx,onnxruntime as ort,sys,time,json
from pathlib import Path
ids=json.loads(Path('denis10.onnx.json').read_text('utf8'))['phoneme_id_map']
opt=ort.SessionOptions()
opt.intra_op_num_threads=4
def session(name,matched=False):
    m=onnx.load(name)
    ce,=[n for n in m.graph.node if n.op_type=='Ceil']
    m.graph.output.append(onnx.helper.make_tensor_value_info(ce.output[0],1,[1,1,None]))
    if matched:
        for n in m.graph.node:
            for j,k in enumerate(n.input):
                if k==ce.output[0]:n.input[j]='dur'
        m.graph.input.append(onnx.helper.make_tensor_value_info('dur',1,[1,1,None]))
    ort.set_seed(42)
    return ort.InferenceSession(m.SerializeToString(),opt,providers=['CPUExecutionProvider'])
def inputs():
    for line in Path('calibration.tsv').read_text('utf8').splitlines()[100:132]:
        ipa=line.split('\t')[1]
        seq=[1,0]+[v for c in ipa for v in (ids[c][0],0)]+[2]
        yield dict(input=np.array([seq],np.int64),input_lengths=np.array([len(seq)],np.int64),scales=np.array([0,1,0],np.float32))
f=np.linspace(0,11025,513)
edges=700*(np.exp(np.linspace(0,np.log(1+10500/700),66))-1)
a,b,c=edges[:-2,None],edges[1:-1,None],edges[2:,None]
bank=np.maximum(0,np.minimum((f-a)/(b-a),(c-f)/(c-b))).T
def spec(a):
    s=np.lib.stride_tricks.sliding_window_view(a.ravel(),1024)[::256]
    return 20*np.log10(.002+np.abs(np.fft.rfft(s*np.hanning(1024)))@bank)
teacher=session('../64m/denis03.onnx')
ref=[teacher.run(None,x) for x in inputs()]
for name in sys.argv[1:]:
    student=session(name,True)
    results=[]
    for x,(a,d) in zip(inputs(),ref):
        out,d2=student.run(None,dict(x,dur=d))
        results.append([np.mean(abs(spec(a)-spec(out))),np.mean(abs(d-d2))*256/22.05,abs(d.sum()-d2.sum())/d.sum()*100])
    print(name,'spectral dB, token ms, length %',np.mean(results,axis=0),flush=True)
