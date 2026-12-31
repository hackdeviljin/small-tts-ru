const ortPath='https://cdn.jsdelivr.net/npm/onnxruntime-web@1.22.0/dist/'
const speechPath='https://cdn.jsdelivr.net/npm/@echogarden/espeak-ng-emscripten@0.3.5/'
async function session(bytes){
  if(!self.ort){
    importScripts(ortPath+'ort.wasm.min.js')
    ort.env.wasm.numThreads=1
    ort.env.wasm.wasmPaths=ortPath
  }
  return ort.InferenceSession.create(bytes,{executionProviders:['wasm']})
}
async function file(path){
  const res=await fetch(path)
  if(!res.ok)throw Error(path+' '+res.status)
  return res
}
function join(parts){
  const out=new Int16Array(parts.reduce((n,x)=>n+x.length,0))
  let start=0
  for(const a of parts){out.set(a,start);start+=a.length}
  if(!start)throw Error('Empty speech')
  return new Uint8Array(out.buffer)
}
function pcm(x,pause=0){
  const output=new Int16Array(x.length+pause/2)
  let peak=.01
  const ramp=Math.min(260,x.length>>1)
  for(let i=0;i<x.length;i++){
    if(pause)x[i]*=Math.min(1,i/(ramp-1),(x.length-i-1)/(ramp-1))
    peak=Math.max(peak,Math.abs(x[i]))
  }
  const gain=pause?Math.min(3,.94/peak):Math.min(2.4,.95/peak)
  for(let i=0;i<x.length;i++)output[i]=32760*x[i]*gain
  return output
}
let lite,prepare,denis,speaker,ids
async function synthLite(text){
  if(!lite){
    postMessage('Загружаю Lite и нейронный вокодер…')
    await runtime.loadPackage(['lzma','numpy'])
    for(const f of ['core.py','words.py','voice.dat','engine.py']){
      const res=await file('ru/lite/'+f)
      runtime.FS.writeFile(f,new Uint8Array(await res.arrayBuffer()))
    }
    const model=runtime.runPython(`
import runpy
lite=runpy.run_path("engine.py",run_name="web_lite")
def frames(text):
    return [(x.tobytes(),x.shape[1],x.shape[2],pause) for x,pause in lite['prepare'](text)]
lite['decoder']`)
    lite=await session(model.toJs())
    model.destroy()
    prepare=runtime.globals.get('frames')
  }
  postMessage('Синтезирую речь…')
  const result=prepare(text)
  const parts=result.toJs()
  result.destroy()
  const chunks=[]
  for(const [bytes,c,t,pause] of parts){
    const tensor=new ort.Tensor('float32',new Float32Array(bytes.slice().buffer),[1,c,t])
    const out=await lite.run({[lite.inputNames[0]]:tensor})
    chunks.push(pcm(out[lite.outputNames[0]].data.subarray(1280,-1536),pause))
  }
  return join(chunks)
}
async function synthDenis(text){
  if(!denis){
    postMessage('Загружаю Дениса и русский словарь…')
    ids=(await (await file('ru/10m/denis10.onnx.json')).json()).phoneme_id_map
    const [factory,data,model]=await Promise.all([
      import(speechPath+'espeak-ng.js'),
      file(speechPath+'espeak-ng.data').then(r=>r.arrayBuffer()),
      file('ru/10m/denis10.onnx').then(r=>r.arrayBuffer())])
    const mod=await factory.default({getPreloadedPackage:()=>data})
    speaker=new mod.eSpeakNGWorker()
    speaker.set_voice('ru','ru',0,0,0)
    denis=await session(new Uint8Array(model))
  }
  postMessage('Синтезирую речь…')
  const chunks=[]
  for(const phrase of text.match(/[^.!?,;:\n]+[.!?,;:]?/g)||[]){
    if(!/[а-яё0-9]/i.test(phrase))continue
    const phones=speaker.synthesize_ipa(phrase).ipa.replaceAll('_','').trim()+
      (phrase.match(/[.!?,;:]$/)?.[0]||'')

    const seq=[1n,0n]
    for(const ch of phones.replace(/\([^)]+\)/g,'').normalize('NFD')){
      if(ids[ch])seq.push(BigInt(ids[ch][0]),0n)
    }
    if(seq.length<4)continue
    seq.push(2n)
    const out=await denis.run({
      input:new ort.Tensor('int64',BigInt64Array.from(seq),[1,seq.length]),
      input_lengths:new ort.Tensor('int64',BigInt64Array.of(BigInt(seq.length)),[1]),
      scales:new ort.Tensor('float32',Float32Array.of(.5,1,.26),[3])
    })
    chunks.push(pcm(out[denis.outputNames[0]].data))
  }
  return join(chunks)
}
