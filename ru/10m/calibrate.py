from pathlib import Path
import numpy as np,onnx,onnxruntime as ort,json,time
from onnx import helper as H,numpy_helper as N
m=onnx.load('../64m/denis03.onnx')
params={p.name:N.to_array(p) for p in m.graph.initializer}
def layers():
    for n in m.graph.node:
        if n.op_type not in ('Conv','ConvTranspose'):continue
        w=params[n.input[1]]
        if w.size<4096:continue
        bits=6 if any(s in n.name for s in ['/attn_layers','/dec/','/dp/']) or w.size<16000 else 4
        yield n,w,bits
if __name__=='__main__':
    ids=json.loads(Path('denis10.onnx.json').read_text('utf8'))['phoneme_id_map']
    names=list(dict.fromkeys(n.input[0] for n,w,b in layers() if not n.name.startswith('/dec/')))
    for name in names:
        m.graph.value_info.append(H.make_tensor_value_info(name,onnx.TensorProto.FLOAT,[1,None,None]))
    enc=onnx.utils.Extractor(m).extract_model([x.name for x in m.graph.input],names)
    opt=ort.SessionOptions()
    opt.intra_op_num_threads=3
    ort.set_seed(124)
    sess=ort.InferenceSession(enc.SerializeToString(),opt,providers=['CPUExecutionProvider'])
    lines=Path('calibration.tsv').read_text('utf8').splitlines()[200:584]
    records=[[] for _ in names]
    for i,line in enumerate(lines):
        ipa=line.split('\t')[1]
        seq=[1,0]+[v for c in ipa for v in (ids[c][0],0)]+[2]
        xs=sess.run(None,dict(input=np.array([seq],np.int64),input_lengths=np.array([len(seq)],np.int64),scales=np.array([.50,1,.26],np.float32)))
        for rec,x in zip(records,xs):
            k=(i*17)%max(1,x.shape[-1]-40)
            rec.append(x[0,:,k:k+40].astype('f2'))
        if i%64==0:print(i,flush=True)
    Path('inputs').mkdir(exist_ok=True)
    for i,rec in enumerate(records):
        np.save(f'inputs/{i}.npy',np.concatenate(rec,axis=1))
    Path('inputs/names.json').write_text(json.dumps(names))
    print(len(names),'inputs')
