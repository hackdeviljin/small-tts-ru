from calibrate import *
import sys
which=sys.argv[1]
src=np.load(which+'.npz')
quant=list(layers())
replace={n.input[1] for n,w,b in quant}
g=m.graph
keep=[p for p in g.initializer if p.name not in replace]
del g.initializer[:]
g.initializer.extend(keep)
nodes=[]
tensors=[]
def const(x):
    k='c'+str(len(tensors))
    tensors.append(N.from_array(np.asarray(x),k))
    return k
def op(kind,*args,**kw):
    name='w'+str(len(nodes))
    nodes.append(H.make_node(kind,args,[name],**kw))
    return name
def lut(b,shift,offset):
    k=8//b
    return const((((np.arange(256)[:,None]>>np.arange(0,8,b))%2**b)*(1<<shift)-offset).astype('f'))
tables=[lut(4,0,8),lut(2,0,32),lut(2,2,0),lut(2,4,0)]
def codes(q,b,table):
    packed=np.sum(q.reshape(-1,8//b).astype('i')<<np.arange(0,8,b),axis=1).astype('u1')
    return op('Gather',table,op('Cast',const(packed),to=6))
names=[]
outputs=[]
fallback=H.make_graph([], 'fallback', [], [], [])
for i,(n,w,b) in enumerate(quant):
    q=src[f'q{i}'].reshape(-1).astype('i')+2**(b-1)
    s=src[f's{i}'][:,None]
    if b==4:raw=codes(q,4,tables[0])
    else:
        a,c,d=[codes((q>>shift)&3,2,table) for shift,table in zip([0,2,4],tables[1:])]
        raw=op('Add',op('Add',a,c),d)
    x=op('Reshape',raw,const([-1,len(q)//len(s)]))
    x=op('Mul',x,op('Cast',const(s),to=1))
    v=op('Reshape',x,const(list(w.shape)))
    outputs.append(H.make_tensor_value_info(v,1,w.shape))
    names.append(n.input[1])
    key='f'+str(i)
    fallback.initializer.append(N.from_array(np.array(w.shape,'i8'),key))
    fallback.node.append(H.make_node('ConstantOfShape',[key],[key+'v']))
    fallback.output.append(H.make_tensor_value_info(key+'v',1,w.shape))
branch=H.make_graph(nodes,'weights',[],outputs,tensors)
original=list(g.node)
# Preserve indices of RandomNormalLike for seeded A/B tests.
g.initializer.append(N.from_array(np.array(True),'dequant'))
unpack=H.make_node('If',['dequant'],names,then_branch=branch,else_branch=fallback)
first=original.pop(0)
assert first.name=='/Gather'
original.insert(2324,first)
del g.node[:]
g.node.extend([unpack]+original)
# Shorten internal names, preserving the public API.
keys={a.name:a.name for a in list(g.input)+list(g.output)}
def short(x):
    return keys.setdefault(x,'m'+str(len(keys))) if x else x
for v in list(g.initializer)+list(g.value_info):v.name=short(v.name)
for n in g.node:
    n.name=''
    for vs in (n.input,n.output):
        for j,k in enumerate(vs):vs[j]=short(k)
onnx.checker.check_model(m)
target=which+'.onnx'
onnx.save(m,target)
print(target,Path(target).stat().st_size)
